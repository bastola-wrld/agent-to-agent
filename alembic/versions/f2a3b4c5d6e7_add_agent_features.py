"""Add agent features: tools, confidence gating, CoT, escalations

Revision ID: f2a3b4c5d6e7
Revises: e1fcb73dbd73
Create Date: 2026-05-19 14:00:00.000000

"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = "f2a3b4c5d6e7"
down_revision: Union[str, Sequence[str], None] = "e1fcb73dbd73"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema."""
    # Add columns to agent_logs table
    op.add_column(
        "agent_logs", sa.Column("confidence_score", sa.Float(), nullable=True)
    )
    op.add_column("agent_logs", sa.Column("reasoning", sa.Text(), nullable=True))
    op.add_column(
        "agent_logs", sa.Column("tools_used", sa.Text(), nullable=True)
    )  # JSON
    op.add_column(
        "agent_logs",
        sa.Column(
            "escalated_to_human", sa.Boolean(), nullable=False, server_default="false"
        ),
    )

    # Add columns to orders table for escalation
    op.add_column(
        "orders",
        sa.Column(
            "escalation_flag", sa.Boolean(), nullable=False, server_default="false"
        ),
    )
    op.add_column("orders", sa.Column("escalation_reason", sa.Text(), nullable=True))

    # Create escalations table
    op.create_table(
        "escalations",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("agent_log_id", sa.Integer(), nullable=False),
        sa.Column("order_id", sa.Integer(), nullable=False),
        sa.Column("reason", sa.Text(), nullable=False),
        sa.Column("agent_reasoning", sa.Text(), nullable=True),
        sa.Column("confidence", sa.Float(), nullable=True),
        sa.Column(
            "status", sa.String(), nullable=False, server_default="pending"
        ),  # pending/approved/rejected
        sa.Column("resolved_by", sa.Integer(), nullable=True),  # user_id
        sa.Column("resolution_notes", sa.Text(), nullable=True),
        sa.Column(
            "created_at", sa.DateTime(), nullable=False, server_default=sa.func.now()
        ),
        sa.Column(
            "updated_at", sa.DateTime(), nullable=False, server_default=sa.func.now()
        ),
        sa.ForeignKeyConstraint(
            ["agent_log_id"],
            ["agent_logs.id"],
        ),
        sa.ForeignKeyConstraint(
            ["order_id"],
            ["orders.id"],
        ),
        sa.ForeignKeyConstraint(
            ["resolved_by"],
            ["users.id"],
        ),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(op.f("ix_escalations_id"), "escalations", ["id"], unique=False)
    op.create_index(
        op.f("ix_escalations_order_id"), "escalations", ["order_id"], unique=False
    )
    op.create_index(
        op.f("ix_escalations_status"), "escalations", ["status"], unique=False
    )

    # Create notifications table
    op.create_table(
        "notifications",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("customer_id", sa.Integer(), nullable=False),
        sa.Column("type", sa.String(), nullable=False),  # email/push/in_app
        sa.Column("subject", sa.String(), nullable=False),
        sa.Column("body", sa.Text(), nullable=False),
        sa.Column(
            "status", sa.String(), nullable=False, server_default="pending"
        ),  # pending/sent/failed
        sa.Column("sent_at", sa.DateTime(), nullable=True),
        sa.Column(
            "created_at", sa.DateTime(), nullable=False, server_default=sa.func.now()
        ),
        sa.ForeignKeyConstraint(
            ["customer_id"],
            ["customers.id"],
        ),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(op.f("ix_notifications_id"), "notifications", ["id"], unique=False)
    op.create_index(
        op.f("ix_notifications_customer_id"),
        "notifications",
        ["customer_id"],
        unique=False,
    )
    op.create_index(
        op.f("ix_notifications_status"), "notifications", ["status"], unique=False
    )

    # Create webhooks table
    op.create_table(
        "webhooks",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column(
            "event_type", sa.String(), nullable=False
        ),  # order.updated, agent.escalated, etc.
        sa.Column("url", sa.String(), nullable=False),
        sa.Column("secret_key", sa.String(), nullable=False),
        sa.Column("active", sa.Boolean(), nullable=False, server_default="true"),
        sa.Column(
            "created_at", sa.DateTime(), nullable=False, server_default=sa.func.now()
        ),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(op.f("ix_webhooks_id"), "webhooks", ["id"], unique=False)
    op.create_index(
        op.f("ix_webhooks_event_type"), "webhooks", ["event_type"], unique=False
    )


def downgrade() -> None:
    """Downgrade schema."""
    # Drop webhooks table
    op.drop_index(op.f("ix_webhooks_event_type"), table_name="webhooks")
    op.drop_index(op.f("ix_webhooks_id"), table_name="webhooks")
    op.drop_table("webhooks")

    # Drop notifications table
    op.drop_index(op.f("ix_notifications_status"), table_name="notifications")
    op.drop_index(op.f("ix_notifications_customer_id"), table_name="notifications")
    op.drop_index(op.f("ix_notifications_id"), table_name="notifications")
    op.drop_table("notifications")

    # Drop escalations table
    op.drop_index(op.f("ix_escalations_status"), table_name="escalations")
    op.drop_index(op.f("ix_escalations_order_id"), table_name="escalations")
    op.drop_index(op.f("ix_escalations_id"), table_name="escalations")
    op.drop_table("escalations")

    # Remove columns from orders
    op.drop_column("orders", "escalation_reason")
    op.drop_column("orders", "escalation_flag")

    # Remove columns from agent_logs
    op.drop_column("agent_logs", "escalated_to_human")
    op.drop_column("agent_logs", "tools_used")
    op.drop_column("agent_logs", "reasoning")
    op.drop_column("agent_logs", "confidence_score")
