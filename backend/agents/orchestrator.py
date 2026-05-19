"""
Orchestrator Agent — reads a raw user problem, uses RAG + Llama3 to
decide which specialist agents to call, dispatches them, and synthesizes
a final plain-English summary from all results.
"""

import asyncio
import json
import re

from llama_index.llms.ollama import Ollama
from openai import AsyncOpenAI

from worker import (
    run_inventory_agent,
    run_payment_agent,
    run_logistics_agent,
    run_customer_service_agent,
    run_analytics_agent,
    run_notification_agent,
)
from config import LLM_MODEL, LLM_TIMEOUT, OLLAMA_BASE_URL, settings
from rag.retriever import retrieve_context
from websocket.manager import manager
from memory import get_session_memory, save_agent_result

moonshot_client = AsyncOpenAI(
    api_key=settings.MOONSHOT_API_KEY, base_url="https://api.moonshot.cn/v1"
)

AGENT_MAP = {
    "inventory_agent": run_inventory_agent,
    "payment_agent": run_payment_agent,
    "logistics_agent": run_logistics_agent,
    "customer_service_agent": run_customer_service_agent,
    "analytics_agent": run_analytics_agent,
    "notification_agent": run_notification_agent,
}

DISPATCH_PROMPT = """You are the Orchestrator in an e-commerce A2A system.
Your job: read the problem below and decide which specialist agents to call.

Available agents:
- inventory_agent: checks stock levels, flags low/out-of-stock products
- payment_agent: handles payment failures, refunds, retry logic
- logistics_agent: tracks shipments, flags delays, lost packages
- customer_service_agent: handles complaints, generates customer responses

[KNOWLEDGE CONTEXT]
{rag_context}

[PROBLEM]
{problem}

[RULES]
- Think step-by-step about which agents are relevant to this problem.
- Explain your reasoning briefly before deciding.
- Only include agents that are RELEVANT to this specific problem.
- Return a JSON object with reasoning and tasks. No text before or after.
- If you can infer an order_id from the problem, include it.

[RESPONSE FORMAT]
Return ONLY a JSON object like this:
{{
  "reasoning": "Step 1: Problem involves shipment delay. Step 2: Need to check tracking (logistics_agent). Step 3: Customer may need notification (customer_service_agent).",
  "tasks": [
    {{"agent": "logistics_agent", "task": "Check shipment status for order 1. Tracking shows in transit for 5 days.", "order_id": 1}},
    {{"agent": "customer_service_agent", "task": "Customer Alice's order hasn't arrived. Generate a response and check escalation.", "order_id": 1}}
  ]
}}"""

SYNTHESIS_PROMPT = """You are the Orchestrator in an e-commerce A2A system.
You have received results from your specialist agents. Synthesize them into one clear, professional plain-English summary for the business user.

[ORIGINAL PROBLEM]
{problem}

[AGENT RESULTS]
{results_text}

[RULES]
- Summarise what each agent found and what action was taken or recommended.
- Be concise but complete. Write 3-6 sentences.
- Do NOT return JSON. Write a natural paragraph.
- Address the problem directly."""


class Orchestrator:
    def __init__(self):
        self._llm = Ollama(
            model=LLM_MODEL,
            base_url=OLLAMA_BASE_URL,
            request_timeout=LLM_TIMEOUT,
        )

    async def orchestrate(self, problem: str, session_id: str = "") -> dict:
        """
        Full orchestration flow:
        1. Retrieve RAG context for the problem
        2. Call Llama3 to decide which agents + tasks (with CoT reasoning)
        3. Dispatch agents concurrently
        4. Synthesize final answer
        5. Save results to session memory
        """
        await manager.broadcast_agent(
            "orchestrator", f"Received problem: {problem[:150]}", "start"
        )

        # Step 1 — RAG context
        rag_context = await retrieve_context(problem)
        await manager.broadcast_agent("orchestrator", "RAG context retrieved", "log")

        # Step 1b — Session Memory
        session_memory = await get_session_memory(session_id)
        if session_memory:
            rag_context = f"{rag_context}\n\n[SESSION MEMORY]\n{session_memory}"

        # Step 2 — Dispatch planning with CoT reasoning
        dispatch_prompt = DISPATCH_PROMPT.format(
            rag_context=rag_context or "No context.", problem=problem
        )
        await manager.broadcast_agent(
            "orchestrator", "Planning agent dispatch with Llama3...", "log"
        )
        raw_plan = await self._call_llm(dispatch_prompt)
        plan_data = self._parse_dispatch_plan(raw_plan)
        reasoning = plan_data.get("reasoning", "")
        tasks = plan_data.get("tasks", [])

        if reasoning:
            await manager.broadcast_agent(
                "orchestrator", f"Reasoning: {reasoning[:200]}...", "log"
            )

        if not tasks:
            await manager.broadcast_agent(
                "orchestrator",
                "⚠️ Could not parse agent task list. Using fallback.",
                "error",
            )
            tasks = [
                {"agent": "customer_service_agent", "task": problem, "order_id": None}
            ]
            reasoning = "Fallback: routing to customer service agent."

        agents_used = [t["agent"] for t in tasks]
        await manager.broadcast_agent(
            "orchestrator",
            f"Dispatching {len(tasks)} agent(s): {', '.join(agents_used)}",
            "log",
        )

        # Step 3 — Concurrent agent dispatch
        agent_results = await self._dispatch_agents(tasks)

        # Step 4 — Synthesize
        await manager.broadcast_agent(
            "orchestrator", "Synthesizing final answer...", "log"
        )
        results_text = self._format_results(agent_results)
        synth_prompt = SYNTHESIS_PROMPT.format(
            problem=problem, results_text=results_text
        )
        final_answer = await self._call_llm(synth_prompt)

        log_ids = [r.get("_log_id") for r in agent_results if r.get("_log_id")]

        if session_id:
            for res in agent_results:
                await save_agent_result(session_id, res.get("_agent", "unknown"), res)

        await manager.broadcast_agent(
            "orchestrator", "✅ Orchestration complete.", "done"
        )

        return {
            "result": final_answer.strip(),
            "reasoning": reasoning,
            "agents_used": agents_used,
            "log_ids": log_ids,
            "agent_results": agent_results,
        }

    async def _dispatch_agents(self, tasks: list[dict]) -> list[dict]:
        """Run all agent tasks concurrently via Celery."""
        async_results = []
        for task in tasks:
            agent_name = str(task.get("agent", ""))
            agent_task = task.get("task", "")
            order_id = task.get("order_id")

            celery_task = AGENT_MAP.get(agent_name)
            if celery_task is None:
                await manager.broadcast_agent(
                    "orchestrator", f"Unknown agent: {agent_name} — skipping", "error"
                )
                continue

            # Dispatch to Celery
            async_result = celery_task.delay(agent_task, order_id)
            async_results.append(async_result)

        if not async_results:
            return []

        # Wait for all Celery tasks to complete in a threadpool so we don't block the async loop
        loop = asyncio.get_event_loop()

        def wait_for_results(results):
            final = []
            for r in results:
                try:
                    final.append(r.get(timeout=60))  # wait up to 60s per agent
                except Exception as e:
                    final.append(
                        {
                            "status": "error",
                            "action": "agent_exception",
                            "details": str(e),
                            "confidence": 0.0,
                        }
                    )
            return final

        results = await loop.run_in_executor(None, wait_for_results, async_results)
        return results

    async def _call_llm(self, prompt: str) -> str:
        loop = asyncio.get_event_loop()
        try:
            response = await loop.run_in_executor(
                None, lambda: self._llm.complete(prompt)
            )
            return str(response)
        except Exception as e:
            await manager.broadcast_agent(
                "orchestrator",
                f"Ollama failed ({e}), falling back to Kimi AI...",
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
                return f"LLM error: Ollama and Kimi AI both failed. ({e2})"

    def _parse_dispatch_plan(self, raw: str) -> dict:
        """Extract JSON object with reasoning and tasks from LLM output."""
        # Direct parse
        try:
            result = json.loads(raw.strip())
            if isinstance(result, dict) and "tasks" in result:
                return result
        except json.JSONDecodeError:
            pass

        # Extract from markdown code block
        match = re.search(r"```(?:json)?\s*(\{.*?\})\s*```", raw, re.DOTALL)
        if match:
            try:
                result = json.loads(match.group(1))
                if isinstance(result, dict) and "tasks" in result:
                    return result
            except json.JSONDecodeError:
                pass

        # Extract first {...} block
        match = re.search(r"\{.*\}", raw, re.DOTALL)
        if match:
            try:
                result = json.loads(match.group(0))
                if isinstance(result, dict) and "tasks" in result:
                    return result
            except json.JSONDecodeError:
                pass

        return {"reasoning": "", "tasks": []}

    def _parse_task_list(self, raw: str) -> list[dict]:
        """Extract JSON array from LLM output (legacy support)."""
        plan = self._parse_dispatch_plan(raw)
        return plan.get("tasks", [])

    def _format_results(self, results: list[dict]) -> str:
        """Format agent results into a readable block for the synthesis prompt."""
        lines = []
        for r in results:
            agent = r.get("_agent", "unknown_agent")
            status = r.get("status", "N/A")
            action = r.get("action", "N/A")
            details = r.get("details", "N/A")
            lines.append(
                f"Agent: {agent}\nStatus: {status}\nAction: {action}\nDetails: {details}\n"
            )
        return "\n".join(lines)
