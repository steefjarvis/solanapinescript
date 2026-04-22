"""initial schema — core tables + TimescaleDB hypertables

Revision ID: 0001_initial
Revises:
Create Date: 2026-04-21

"""
from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision: str = "0001_initial"
down_revision: Union[str, None] = None
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # TimescaleDB and pgvector are deferred to Phase 2 — see plan. For Phase 0 we only
    # need plain Postgres + pg_trgm (contrib, ships with Postgres).
    op.execute("CREATE EXTENSION IF NOT EXISTS pg_trgm;")

    op.create_table(
        "candles",
        sa.Column("symbol", sa.String(32), nullable=False),
        sa.Column("timeframe", sa.String(8), nullable=False),
        sa.Column("open_time", sa.DateTime(timezone=True), nullable=False),
        sa.Column("open", sa.Numeric(20, 8), nullable=False),
        sa.Column("high", sa.Numeric(20, 8), nullable=False),
        sa.Column("low", sa.Numeric(20, 8), nullable=False),
        sa.Column("close", sa.Numeric(20, 8), nullable=False),
        sa.Column("volume", sa.Numeric(24, 8), nullable=False),
        sa.PrimaryKeyConstraint("symbol", "timeframe", "open_time", name="pk_candles"),
    )
    op.create_index(
        "ix_candles_symbol_tf_time_desc",
        "candles",
        ["symbol", "timeframe", "open_time"],
    )

    op.create_table(
        "funding_rates",
        sa.Column("symbol", sa.String(32), nullable=False),
        sa.Column("ts", sa.DateTime(timezone=True), nullable=False),
        sa.Column("rate", sa.Numeric(12, 8), nullable=False),
        sa.Column("next_funding_ts", sa.DateTime(timezone=True)),
        sa.PrimaryKeyConstraint("symbol", "ts", name="pk_funding_rates"),
    )

    op.create_table(
        "open_interest",
        sa.Column("symbol", sa.String(32), nullable=False),
        sa.Column("ts", sa.DateTime(timezone=True), nullable=False),
        sa.Column("oi_base", sa.Numeric(24, 8), nullable=False),
        sa.Column("oi_usd", sa.Numeric(24, 2), nullable=False),
        sa.PrimaryKeyConstraint("symbol", "ts", name="pk_open_interest"),
    )

    op.create_table(
        "macro_series",
        sa.Column("series_id", sa.String(32), nullable=False),
        sa.Column("ts", sa.DateTime(timezone=True), nullable=False),
        sa.Column("value", sa.Numeric(20, 6), nullable=False),
        sa.PrimaryKeyConstraint("series_id", "ts", name="pk_macro_series"),
    )

    # Hypertable creation deferred to Phase 2 migration (together with TimescaleDB enable).

    op.create_table(
        "news_items",
        sa.Column("id", sa.BigInteger(), primary_key=True, autoincrement=True),
        sa.Column("source", sa.String(64), nullable=False),
        sa.Column("external_id", sa.String(128), unique=True),
        sa.Column("url", sa.Text(), nullable=False),
        sa.Column("title", sa.Text(), nullable=False),
        sa.Column("body", sa.Text()),
        sa.Column("published_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("tickers", postgresql.ARRAY(sa.String(16))),
        sa.Column("sentiment_score", sa.Float()),
        sa.Column("impact", sa.String(16)),
        sa.Column("narrative_tags", postgresql.ARRAY(sa.String(64))),
        sa.Column("sol_relevance", sa.Float()),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
    )
    op.create_index("ix_news_published_at", "news_items", ["published_at"])

    op.create_table(
        "strategies",
        sa.Column("id", sa.BigInteger(), primary_key=True, autoincrement=True),
        sa.Column("name", sa.String(128), nullable=False),
        sa.Column("version", sa.Integer(), nullable=False, server_default="1"),
        sa.Column("config_json", postgresql.JSONB(), nullable=False),
        sa.Column("status", sa.String(32), nullable=False, server_default="draft"),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
    )

    op.create_table(
        "backtest_runs",
        sa.Column("id", sa.BigInteger(), primary_key=True, autoincrement=True),
        sa.Column("strategy_id", sa.BigInteger(), sa.ForeignKey("strategies.id", ondelete="CASCADE"), nullable=False, index=True),
        sa.Column("start_date", sa.DateTime(timezone=True), nullable=False),
        sa.Column("end_date", sa.DateTime(timezone=True), nullable=False),
        sa.Column("period_type", sa.String(16), nullable=False, server_default="IS"),
        sa.Column("stats_json", postgresql.JSONB(), nullable=False),
        sa.Column("trades_json", postgresql.JSONB()),
        sa.Column("source", sa.String(32), nullable=False, server_default="manual_paste"),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
    )

    op.create_table(
        "signals",
        sa.Column("id", sa.BigInteger(), primary_key=True, autoincrement=True),
        sa.Column("strategy_id", sa.BigInteger(), sa.ForeignKey("strategies.id", ondelete="CASCADE"), nullable=False, index=True),
        sa.Column("ts", sa.DateTime(timezone=True), nullable=False, index=True),
        sa.Column("side", sa.String(8), nullable=False),
        sa.Column("entry", sa.Numeric(20, 8), nullable=False),
        sa.Column("sl", sa.Numeric(20, 8), nullable=False),
        sa.Column("tp", postgresql.JSONB()),
        sa.Column("size", sa.Numeric(24, 8)),
        sa.Column("veto_result", sa.String(32)),
        sa.Column("veto_reason", sa.Text()),
        sa.Column("context_json", postgresql.JSONB()),
    )

    op.create_table(
        "orders",
        sa.Column("id", sa.BigInteger(), primary_key=True, autoincrement=True),
        sa.Column("signal_id", sa.BigInteger(), sa.ForeignKey("signals.id", ondelete="SET NULL"), index=True),
        sa.Column("exchange_order_id", sa.String(64), index=True),
        sa.Column("mode", sa.String(16), nullable=False),
        sa.Column("status", sa.String(32), nullable=False),
        sa.Column("side", sa.String(8), nullable=False),
        sa.Column("symbol", sa.String(32), nullable=False),
        sa.Column("order_type", sa.String(32), nullable=False),
        sa.Column("qty", sa.Numeric(24, 8), nullable=False),
        sa.Column("filled_qty", sa.Numeric(24, 8), nullable=False, server_default="0"),
        sa.Column("avg_price", sa.Numeric(20, 8)),
        sa.Column("pnl", sa.Numeric(20, 8)),
        sa.Column("raw_response", postgresql.JSONB()),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
    )

    op.create_table(
        "risk_events",
        sa.Column("id", sa.BigInteger(), primary_key=True, autoincrement=True),
        sa.Column("ts", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False, index=True),
        sa.Column("type", sa.String(64), nullable=False),
        sa.Column("action_taken", sa.String(64), nullable=False),
        sa.Column("details", postgresql.JSONB()),
    )


def downgrade() -> None:
    op.drop_table("risk_events")
    op.drop_table("orders")
    op.drop_table("signals")
    op.drop_table("backtest_runs")
    op.drop_table("strategies")
    op.drop_index("ix_news_published_at", table_name="news_items")
    op.drop_table("news_items")
    op.drop_table("macro_series")
    op.drop_table("open_interest")
    op.drop_table("funding_rates")
    op.drop_index("ix_candles_symbol_tf_time_desc", table_name="candles")
    op.drop_table("candles")
