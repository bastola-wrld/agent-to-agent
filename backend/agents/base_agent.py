"""
Base Agent — shared logic for all A2A specialist agents.
Every agent extends this class and overrides agent_name and system_prompt.
"""

import asyncio
import json
import re
from datetime import datetime, timezone

from llama_index.llms.ollama import Ollama
from openai import AsyncOpenAI
from pydantic import BaseModel, ValidationError

from config import LLM_MODEL, LLM_TIMEOUT, OLLAMA_BASE_URL, settings
from database import AgentLog, AsyncSessionLocal, Escalation, Order
from rag.retriever import retrieve_context
from websocket.manager import manager
from agents.tools import tool_registry

moonshot_client = AsyncOpenAI(
    api_key=settings.MOONSHOT_API_KEY, base_url="https://api.moonshot.cn/v1"
)


class BaseAgentResponse(BaseModel):
    status: str
    action: str
    details: str
    confidence: float
    tools_used: list = []  # New: list of tool invocations


class BaseAgent:
    agent_name: str = "base_agent"
    system_prompt: str = "You are an e-commerce AI agent."
    response_model = BaseAgentResponse
    confidence_threshold: float = 0.5  # Agents below this confidence escalate

    def __init__(self):
        self._llm = Ollama(
            model=LLM_MODEL,
            base_url=OLLAMA_BASE_URL,
            request_timeout=LLM_TIMEOUT,
        )

    # ─── Public Entry Point ────────────────────────────────

    async def run(self, task: str, order_id: int | None = None) -> dict:
        """
        Standard 8-step agent flow:
        1. Broadcast start
        2. Retrieve RAG context
        3. Get DB context
        4. Build prompt
        5. Call LLM
        6. Parse result & handle tool calls
        7. Log to DB
        8. Broadcast done
        """
        await manager.broadcast_agent(
            self.agent_name, f"Starting task: {task[:100]}", "start"
        )

        # Step 2 — RAG retrieval
        rag_context = await retrieve_context(task)
        if not rag_context:
            await manager.broadcast_agent(
                self.agent_name, "RAG returned empty — using DB fallback", "log"
            )

        # Step 3 — DB context
        db_context = await self._get_db_context(task, order_id)

        # Step 4 — Build prompt with tools
        prompt = self._build_prompt(task, rag_context, db_context)

        # Step 5 — Call LLM & Parse
        await manager.broadcast_agent(self.agent_name, "Querying LLM...", "log")
        raw = await self._call_llm(prompt)
        result = self._parse_result(raw)

        # Retry logic if parsing failed
        if result.get("action") == "parse_failed":
            await manager.broadcast_agent(
                self.agent_name, "Failed to parse JSON, retrying...", "warning"
            )
            retry_prompt = f"{prompt}\n\n[CRITICAL INSTRUCTION]\nYour last response was invalid. You MUST return ONLY valid JSON matching this schema: {self.response_model.model_json_schema()}"
            raw = await self._call_llm(retry_prompt)
            result = self._parse_result(raw)

        # Handle tool calls iteratively
        tools_used = []
        max_iterations = 3
        iteration = 0
        while iteration < max_iterations and result.get("tool_call"):
            iteration += 1
            tool_name = result.get("tool_call", {}).get("name")
            tool_params = result.get("tool_call", {}).get("params", {})

            await manager.broadcast_agent(
                self.agent_name,
                f"Invoking tool: {tool_name} with params {tool_params}",
                "log",
            )

            # Invoke the tool
            tool_result = await tool_registry.invoke(tool_name, tool_params)
            tools_used.append(
                {
                    "name": tool_name,
                    "params": tool_params,
                    "result": tool_result,
                }
            )

            # Re-prompt with tool result
            enhanced_prompt = f"""{prompt}

[TOOL RESULT]
Tool '{tool_name}' returned:
{json.dumps(tool_result, indent=2)}

Please use this information to refine your response. If you need another tool, call it again. Otherwise, provide your final answer in the required JSON format."""

            raw = await self._call_llm(enhanced_prompt)
            result = self._parse_result(raw)

        # Add tools to result
        result["tools_used"] = tools_used

        # Step 6 — Check confidence and handle escalation
        confidence = result.get("confidence", 0.5)
        escalation_created = False
        if confidence < self.confidence_threshold:
            escalation_id = await self._escalate_to_human(
                task=task,
                confidence=confidence,
                reasoning=result.get("reasoning", ""),
                result=result,
                order_id=order_id,
            )
            result["escalated_to_human"] = True
            result["escalation_id"] = escalation_id
            escalation_created = True
            await manager.broadcast_agent(
                self.agent_name,
                f"Low confidence ({confidence}) — escalated to human review",
                "warning",
            )

        # Step 7 — Log to DB
        log_id = await self._log_action(
            task, result.get("action", ""), result, order_id, confidence, tools_used
        )
        result["_log_id"] = log_id
        result["_agent"] = self.agent_name
        result["_escalated"] = escalation_created

        # Step 8 — Broadcast done
        summary = (
            result.get("details")
            or result.get("resolution")
            or result.get("action", "Done.")
        )
        await manager.broadcast_agent(
            self.agent_name, f"Done: {str(summary)[:200]}", "done", {"result": result}
        )
        return result

    # ─── Prompt Building ───────────────────────────────────

    def _build_prompt(self, task: str, rag_context: str, db_context: str) -> str:
        tools_section = tool_registry.tool_specs()

        return f"""[ROLE]
You are the {self.agent_name} in an e-commerce A2A system. {self.system_prompt}

[RULES]
- Use ONLY the context provided below to make decisions.
- Do NOT guess. If context is missing, use the available tools to look it up.
- Always return valid JSON. No explanation outside the JSON.
- Be concise and action-oriented.
- You may invoke tools if you need additional information.

[AVAILABLE TOOLS]
{tools_section}

[TOOL USAGE FORMAT]
If you need to call a tool, include this in your JSON response:
{{
  "tool_call": {{
    "name": "tool_name",
    "params": {{"param1": "value1", "param2": "value2"}}
  }},
  ...other fields...
}}

[KNOWLEDGE BASE CONTEXT]
{rag_context or "No RAG context available."}

[DATABASE CONTEXT]
{db_context or "No direct DB context available."}

[TASK]
{task}

[RESPONSE FORMAT]
Return ONLY this JSON object with no extra text before or after:
{{
  "status": "success|warning|error",
  "action": "brief description of action taken",
  "details": "full explanation of findings and recommendation",
  "confidence": 0.0,
  "reasoning": "optional: explain your reasoning"
}}"""

    # ─── LLM Call ─────────────────────────────────────────

    async def _call_llm(self, prompt: str) -> str:
        try:
            loop = asyncio.get_event_loop()
            response = await loop.run_in_executor(
                None, lambda: self._llm.complete(prompt)
            )
            return str(response)
        except Exception as e:
            await manager.broadcast_agent(
                self.agent_name,
                f"Ollama error: {e}. Falling back to Kimi AI...",
                "warning",
            )
            try:
                completion = await moonshot_client.chat.completions.create(
                    model="moonshot-v1-8k",
                    messages=[{"role": "user", "content": prompt}],
                    temperature=0.3,
                )
                return completion.choices[0].message.content or ""
            except Exception as e2:
                await manager.broadcast_agent(
                    self.agent_name, f"LLM fallback error: {e2}", "error"
                )
                return json.dumps(
                    {
                        "status": "error",
                        "action": "llm_failed",
                        "details": str(e2),
                        "confidence": 0.0,
                    }
                )

    # ─── Result Parsing ────────────────────────────────────

    def _parse_result(self, raw: str) -> dict:
        """Extract valid JSON and validate against Pydantic model."""
        extracted_json = raw

        match = re.search(r"```(?:json)?\s*(\{.*?\})\s*```", raw, re.DOTALL)
        if match:
            extracted_json = match.group(1)
        else:
            match = re.search(r"\{.*\}", raw, re.DOTALL)
            if match:
                extracted_json = match.group(0)

        try:
            parsed = json.loads(extracted_json)
            # Don't validate with Pydantic since we may have tool_call field
            return parsed
        except (json.JSONDecodeError, ValidationError) as e:
            return {
                "status": "warning",
                "action": "parse_failed",
                "details": str(e),
                "confidence": 0.0,
                "raw": raw,
            }

    # ─── Escalation Handling ───────────────────────────────

    async def _escalate_to_human(
        self,
        task: str,
        confidence: float,
        reasoning: str,
        result: dict,
        order_id: int | None,
    ) -> int | None:
        """Create an escalation record for low-confidence decisions."""
        async with AsyncSessionLocal() as db:
            try:
                # First create the agent log
                log = AgentLog(
                    agent_name=self.agent_name,
                    order_id=order_id,
                    task_input=task[:1000],
                    action_taken=result.get("action", "")[:500]
                    if result.get("action")
                    else None,
                    result_json=json.dumps(result),
                    confidence_score=confidence,
                    reasoning=reasoning,
                    tools_used=json.dumps(result.get("tools_used", [])),
                    escalated_to_human=True,
                    created_at=datetime.now(timezone.utc).replace(tzinfo=None),
                )
                db.add(log)
                await db.flush()

                # Create escalation record
                escalation = Escalation(
                    agent_log_id=log.id,
                    order_id=order_id,
                    reason=result.get("details", "Low confidence decision")[:500],
                    agent_reasoning=reasoning,
                    confidence=confidence,
                    status="pending",
                    created_at=datetime.now(timezone.utc).replace(tzinfo=None),
                )
                db.add(escalation)

                # Flag the order if it exists
                if order_id:
                    order = await db.get(Order, order_id)
                    if order:
                        order.escalation_flag = True
                        order.escalation_reason = result.get(
                            "details", "Agent escalation"
                        )[:500]

                await db.commit()
                await db.refresh(escalation)
                return escalation.id
            except Exception as e:
                print(f"⚠️  Failed to create escalation: {e}")
                await db.rollback()
                return None

    # ─── DB Logging ────────────────────────────────────────

    async def _log_action(
        self,
        task: str,
        action: str,
        result: dict,
        order_id: int | None,
        confidence: float = 0.5,
        tools_used: list = None,
    ) -> int | None:
        async with AsyncSessionLocal() as db:
            try:
                log = AgentLog(
                    agent_name=self.agent_name,
                    order_id=order_id,
                    task_input=task[:1000],
                    action_taken=action[:500] if action else None,
                    result_json=json.dumps(result),
                    confidence_score=confidence,
                    tools_used=json.dumps(tools_used or []),
                    created_at=datetime.now(timezone.utc).replace(tzinfo=None),
                )
                db.add(log)
                await db.commit()
                await db.refresh(log)
                return log.id
            except Exception as e:
                print(f"⚠️  Failed to log agent action: {e}")
                await db.rollback()
                return None

    # ─── DB Context Hook ──────────────────────────────────
    # Subclasses override this to add direct DB data to the prompt

    async def _get_db_context(self, task: str, order_id: int | None) -> str:
        """Override in subclasses to add direct DB query results."""
        return ""
