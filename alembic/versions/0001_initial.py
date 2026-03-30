"""initial

Revision ID: 0001
Revises:
Create Date: 2026-01-01 00:00:00.000000

"""

from collections.abc import Sequence

import sqlalchemy as sa

from alembic import op

revision: str = "0001"
down_revision: str | None = None
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "stations",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("code", sa.String(20), nullable=False, unique=True),
        sa.Column("name", sa.String(200), nullable=False),
        sa.Column("region", sa.String(100), nullable=True),
    )
    op.create_index("ix_stations_code", "stations", ["code"])

    op.create_table(
        "rolling_stock",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column(
            "type",
            sa.Enum("wagon", "locomotive", name="rollingstocktype"),
            nullable=False,
        ),
        sa.Column("inventory_number", sa.String(50), nullable=False, unique=True),
        sa.Column(
            "status",
            sa.Enum("active", "idle", "maintenance", name="rollingstockstatus"),
            nullable=False,
            server_default="active",
        ),
    )
    op.create_index("ix_rolling_stock_inventory_number", "rolling_stock", ["inventory_number"])

    op.create_table(
        "trips",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column(
            "rolling_stock_inventory_number",
            sa.String(50),
            sa.ForeignKey("rolling_stock.inventory_number"),
            nullable=False,
        ),
        sa.Column(
            "from_station_code", sa.String(20), sa.ForeignKey("stations.code"), nullable=False
        ),
        sa.Column(
            "to_station_code", sa.String(20), sa.ForeignKey("stations.code"), nullable=False
        ),
        sa.Column("planned_departure", sa.DateTime(timezone=True), nullable=False),
        sa.Column("planned_arrival", sa.DateTime(timezone=True), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now()),
    )
    op.create_index(
        "ix_trips_rolling_stock_inventory_number", "trips", ["rolling_stock_inventory_number"]
    )

    op.create_table(
        "events",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("event_id", sa.String(36), nullable=False, unique=True),
        sa.Column(
            "event_type",
            sa.Enum("ARRIVAL", "DEPARTURE", "IDLE_START", "IDLE_END", name="eventtype"),
            nullable=False,
        ),
        sa.Column("timestamp", sa.DateTime(timezone=True), nullable=False),
        sa.Column("station_code", sa.String(20), sa.ForeignKey("stations.code"), nullable=False),
        sa.Column("trip_id", sa.Integer(), sa.ForeignKey("trips.id"), nullable=False),
        sa.Column(
            "rolling_stock_inventory_number",
            sa.String(50),
            sa.ForeignKey("rolling_stock.inventory_number"),
            nullable=False,
        ),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now()),
    )
    op.create_index("ix_events_event_id", "events", ["event_id"])
    op.create_index(
        "ix_events_rolling_stock_inventory_number",
        "events",
        ["rolling_stock_inventory_number"],
    )


def downgrade() -> None:
    op.drop_table("events")
    op.drop_table("trips")
    op.drop_table("rolling_stock")
    op.drop_table("stations")
    op.execute("DROP TYPE IF EXISTS eventtype")
    op.execute("DROP TYPE IF EXISTS rollingstocktype")
    op.execute("DROP TYPE IF EXISTS rollingstockstatus")
