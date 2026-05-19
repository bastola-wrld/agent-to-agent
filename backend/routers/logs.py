"""
Logs Router — GET /agent-logs
Filterable by order_id, agent name, and limit.
"""

from fastapi import APIRouter, Depends
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from database import AgentLog, get_db

router = APIRouter(prefix="/agent-logs", tags=["logs"])


@router.get("")
async def get_logs(
    order_id: int | None = None,
    agent: str | None = None,
    limit: int = 50,
    db: AsyncSession = Depends(get_db),
):
    query = select(AgentLog).order_by(AgentLog.created_at.desc())
    if order_id is not None:
        query = query.filter(AgentLog.order_id == order_id)
    if agent:
        query = query.filter(AgentLog.agent_name == agent)

    query = query.limit(limit)
    result = await db.execute(query)
    logs = result.scalars().all()

    return [
        {
            "id": log.id,
            "agent_name": log.agent_name,
            "order_id": log.order_id,
            "task_input": log.task_input,
            "action_taken": log.action_taken,
            "result_json": log.result_json,
            "created_at": log.created_at.isoformat() if log.created_at else None,
        }
        for log in logs
    ]
