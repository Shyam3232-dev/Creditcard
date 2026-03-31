from sqlalchemy import text
from sqlalchemy.engine import Engine


def _column_exists(conn, table: str, column: str) -> bool:
    rows = conn.execute(text(f"PRAGMA table_info({table})")).fetchall()
    return any(r[1] == column for r in rows)


def ensure_schema(engine: Engine) -> None:
    """
    Lightweight schema evolution for SQLite (demo-friendly).
    Adds new columns if missing, without Alembic.
    """
    with engine.begin() as conn:
        # users table additions
        if _table_exists(conn, "users"):
            if not _column_exists(conn, "users", "password_hash"):
                conn.execute(text("ALTER TABLE users ADD COLUMN password_hash VARCHAR"))
            if not _column_exists(conn, "users", "home_country"):
                conn.execute(text("ALTER TABLE users ADD COLUMN home_country VARCHAR"))
            if not _column_exists(conn, "users", "role"):
                conn.execute(text("ALTER TABLE users ADD COLUMN role VARCHAR DEFAULT 'customer'"))

        # transactions table additions
        if _table_exists(conn, "transactions"):
            if not _column_exists(conn, "transactions", "user_id"):
                conn.execute(text("ALTER TABLE transactions ADD COLUMN user_id INTEGER"))
            for col, sql in [
                ("user_tx_count_24h", "ALTER TABLE transactions ADD COLUMN user_tx_count_24h INTEGER"),
                ("user_avg_amount_30d", "ALTER TABLE transactions ADD COLUMN user_avg_amount_30d FLOAT"),
                ("user_std_amount_30d", "ALTER TABLE transactions ADD COLUMN user_std_amount_30d FLOAT"),
                (
                    "user_international_ratio_30d",
                    "ALTER TABLE transactions ADD COLUMN user_international_ratio_30d FLOAT",
                ),
                ("user_night_ratio_30d", "ALTER TABLE transactions ADD COLUMN user_night_ratio_30d FLOAT"),
                (
                    "user_merchant_diversity_30d",
                    "ALTER TABLE transactions ADD COLUMN user_merchant_diversity_30d FLOAT",
                ),
            ]:
                if not _column_exists(conn, "transactions", col):
                    conn.execute(text(sql))


def _table_exists(conn, table: str) -> bool:
    row = conn.execute(
        text("SELECT name FROM sqlite_master WHERE type='table' AND name=:t"),
        {"t": table},
    ).fetchone()
    return row is not None

