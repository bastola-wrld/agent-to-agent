"""
Escalation handlers — approve/override human review decisions.
"""

from datetime import datetime, timezone

from database import AsyncSessionLocal, Escalation, Order


async def approve_escalation(escalation_id: int, user_id: int) -> dict:
    """Approve the AI agent's decision (close escalation)."""
    async with AsyncSessionLocal() as db:
        try:
            escalation = await db.get(Escalation, escalation_id)
            if not escalation:
                return {
                    "success": False,
                    "error": f"Escalation {escalation_id} not found",
                }

            escalation.status = "approved"
            escalation.resolved_by = user_id
            escalation.updated_at = datetime.now(timezone.utc).replace(tzinfo=None)

            # Clear escalation flag on order
            order = await db.get(Order, escalation.order_id)
            if order:
                order.escalation_flag = False

            await db.commit()
            await db.refresh(escalation)

            return {
                "success": True,
                "escalation_id": escalation.id,
                "status": escalation.status,
                "message": "Escalation approved. AI decision was correct.",
            }
        except Exception as e:
            await db.rollback()
            return {"success": False, "error": str(e)}


async def override_escalation(
    escalation_id: int, user_id: int, resolution_notes: str
) -> dict:
    """Override the AI agent's decision with human judgment."""
    async with AsyncSessionLocal() as db:
        try:
            escalation = await db.get(Escalation, escalation_id)
            if not escalation:
                return {
                    "success": False,
                    "error": f"Escalation {escalation_id} not found",
                }

            escalation.status = "rejected"
            escalation.resolved_by = user_id
            escalation.resolution_notes = resolution_notes
            escalation.updated_at = datetime.now(timezone.utc).replace(tzinfo=None)

            # Clear escalation flag on order
            order = await db.get(Order, escalation.order_id)
            if order:
                order.escalation_flag = False
                order.escalation_reason = f"Human override: {resolution_notes}"

            await db.commit()
            await db.refresh(escalation)

            return {
                "success": True,
                "escalation_id": escalation.id,
                "status": escalation.status,
                "message": "Escalation overridden with human decision.",
            }
        except Exception as e:
            await db.rollback()
            return {"success": False, "error": str(e)}


async def get_pending_escalations(limit: int = 20, offset: int = 0) -> dict:
    """Get all pending escalations for operator review."""
    async with AsyncSessionLocal() as db:
        try:
            from sqlalchemy import select

            query = (
                select(Escalation)
                .where(Escalation.status == "pending")
                .order_by(Escalation.created_at.desc())
                .limit(limit)
                .offset(offset)
            )
            result = await db.execute(query)
            escalations = result.scalars().all()

            return {
                "success": True,
                "escalations": [
                    {
                        "id": e.id,
                        "order_id": e.order_id,
                        "reason": e.reason,
                        "agent_reasoning": e.agent_reasoning,
                        "confidence": e.confidence,
                        "created_at": e.created_at.isoformat(),
                    }
                    for e in escalations
                ],
                "count": len(escalations),
            }
        except Exception as e:
            return {"success": False, "error": str(e)}
