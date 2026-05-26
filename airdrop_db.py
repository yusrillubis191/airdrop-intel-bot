"""
airdrop_db.py — SQLite database for tracking airdrops, eligibility, and alerts.
"""
from __future__ import annotations

import sqlite3
import time
from dataclasses import dataclass
from pathlib import Path
from typing import Optional

import config


@dataclass
class Airdrop:
    id: Optional[int] = None
    name: str = ""
    chain: str = "ethereum"
    description: str = ""
    url: str = ""
    requirements: str = ""
    deadline: str = ""
    status: str = "active"  # active, ended, scam, claimed
    priority: int = 5  # 1-10 (10 = highest)
    estimated_value: str = ""
    created_at: float = 0.0
    updated_at: float = 0.0


@dataclass
class Alert:
    id: Optional[int] = None
    wallet_label: str = ""
    airdrop_id: int = 0
    alert_type: str = ""  # new, deadline, claim_ready
    message: str = ""
    acknowledged: bool = False
    created_at: float = 0.0


class AirdropDB:
    def __init__(self, db_path: Path | None = None):
        self.db_path = db_path or config.DB_PATH
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self._init_db()

    def _init_db(self):
        with self._conn() as conn:
            conn.executescript("""
                CREATE TABLE IF NOT EXISTS airdrops (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    name TEXT NOT NULL UNIQUE,
                    chain TEXT DEFAULT 'ethereum',
                    description TEXT DEFAULT '',
                    url TEXT DEFAULT '',
                    requirements TEXT DEFAULT '',
                    deadline TEXT DEFAULT '',
                    status TEXT DEFAULT 'active',
                    priority INTEGER DEFAULT 5,
                    estimated_value TEXT DEFAULT '',
                    created_at REAL,
                    updated_at REAL
                );

                CREATE TABLE IF NOT EXISTS alerts (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    wallet_label TEXT,
                    airdrop_id INTEGER,
                    alert_type TEXT,
                    message TEXT,
                    acknowledged INTEGER DEFAULT 0,
                    created_at REAL,
                    FOREIGN KEY (airdrop_id) REFERENCES airdrops(id)
                );

                CREATE TABLE IF NOT EXISTS scan_history (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    wallet_label TEXT,
                    chain TEXT,
                    eth_balance REAL,
                    token_count INTEGER,
                    tx_count INTEGER,
                    eligibility_score INTEGER,
                    scanned_at REAL
                );

                CREATE TABLE IF NOT EXISTS settings (
                    key TEXT PRIMARY KEY,
                    value TEXT
                );
            """)

    def _conn(self) -> sqlite3.Connection:
        return sqlite3.connect(str(self.db_path))

    # ─── Airdrops CRUD ───

    def add_airdrop(self, airdrop: Airdrop) -> int:
        now = time.time()
        with self._conn() as conn:
            cur = conn.execute(
                """INSERT OR REPLACE INTO airdrops 
                   (name, chain, description, url, requirements, deadline, status, priority, estimated_value, created_at, updated_at)
                   VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
                (airdrop.name, airdrop.chain, airdrop.description, airdrop.url,
                 airdrop.requirements, airdrop.deadline, airdrop.status,
                 airdrop.priority, airdrop.estimated_value,
                 airdrop.created_at or now, now),
            )
            return cur.lastrowid

    def get_airdrop(self, name: str) -> Optional[Airdrop]:
        with self._conn() as conn:
            row = conn.execute(
                "SELECT * FROM airdrops WHERE name = ?", (name,)
            ).fetchone()
            if row:
                return self._row_to_airdrop(row)
            return None

    def list_airdrops(self, status: str = "active") -> list[Airdrop]:
        with self._conn() as conn:
            rows = conn.execute(
                "SELECT * FROM airdrops WHERE status = ? ORDER BY priority DESC, created_at DESC",
                (status,),
            ).fetchall()
            return [self._row_to_airdrop(r) for r in rows]

    def update_airdrop(self, name: str, **kwargs):
        allowed = {"chain", "description", "url", "requirements", "deadline",
                    "status", "priority", "estimated_value"}
        updates = {k: v for k, v in kwargs.items() if k in allowed}
        if not updates:
            return
        updates["updated_at"] = time.time()
        set_clause = ", ".join(f"{k} = ?" for k in updates)
        values = list(updates.values()) + [name]
        with self._conn() as conn:
            conn.execute(f"UPDATE airdrops SET {set_clause} WHERE name = ?", values)

    def delete_airdrop(self, name: str):
        with self._conn() as conn:
            conn.execute("DELETE FROM airdrops WHERE name = ?", (name,))

    def _row_to_airdrop(self, row) -> Airdrop:
        return Airdrop(
            id=row[0], name=row[1], chain=row[2], description=row[3],
            url=row[4], requirements=row[5], deadline=row[6], status=row[7],
            priority=row[8], estimated_value=row[9],
            created_at=row[10], updated_at=row[11],
        )

    # ─── Alerts ───

    def add_alert(self, alert: Alert) -> int:
        now = time.time()
        with self._conn() as conn:
            cur = conn.execute(
                """INSERT INTO alerts (wallet_label, airdrop_id, alert_type, message, acknowledged, created_at)
                   VALUES (?, ?, ?, ?, ?, ?)""",
                (alert.wallet_label, alert.airdrop_id, alert.alert_type,
                 alert.message, int(alert.acknowledged), alert.created_at or now),
            )
            return cur.lastrowid

    def get_pending_alerts(self, limit: int = 20) -> list[Alert]:
        with self._conn() as conn:
            rows = conn.execute(
                """SELECT * FROM alerts WHERE acknowledged = 0 
                   ORDER BY created_at DESC LIMIT ?""",
                (limit,),
            ).fetchall()
            return [self._row_to_alert(r) for r in rows]

    def acknowledge_alert(self, alert_id: int):
        with self._conn() as conn:
            conn.execute("UPDATE alerts SET acknowledged = 1 WHERE id = ?", (alert_id,))

    def _row_to_alert(self, row) -> Alert:
        return Alert(
            id=row[0], wallet_label=row[1], airdrop_id=row[2],
            alert_type=row[3], message=row[4],
            acknowledged=bool(row[5]), created_at=row[6],
        )

    # ─── Scan History ───

    def save_scan(self, wallet_label: str, chain: str, eth_balance: float,
                  token_count: int, tx_count: int, eligibility_score: int):
        with self._conn() as conn:
            conn.execute(
                """INSERT INTO scan_history 
                   (wallet_label, chain, eth_balance, token_count, tx_count, eligibility_score, scanned_at)
                   VALUES (?, ?, ?, ?, ?, ?, ?)""",
                (wallet_label, chain, eth_balance, token_count, tx_count,
                 eligibility_score, time.time()),
            )

    def get_last_scan(self, wallet_label: str) -> Optional[dict]:
        with self._conn() as conn:
            row = conn.execute(
                """SELECT * FROM scan_history WHERE wallet_label = ? 
                   ORDER BY scanned_at DESC LIMIT 1""",
                (wallet_label,),
            ).fetchone()
            if row:
                return {
                    "wallet": row[1], "chain": row[2], "eth_balance": row[3],
                    "token_count": row[4], "tx_count": row[5],
                    "score": row[6], "scanned_at": row[7],
                }
            return None

    # ─── Settings ───

    def get_setting(self, key: str, default: str = "") -> str:
        with self._conn() as conn:
            row = conn.execute("SELECT value FROM settings WHERE key = ?", (key,)).fetchone()
            return row[0] if row else default

    def set_setting(self, key: str, value: str):
        with self._conn() as conn:
            conn.execute(
                "INSERT OR REPLACE INTO settings (key, value) VALUES (?, ?)",
                (key, value),
            )

    # ─── Stats ───

    def get_stats(self) -> dict:
        with self._conn() as conn:
            active = conn.execute("SELECT COUNT(*) FROM airdrops WHERE status = 'active'").fetchone()[0]
            total = conn.execute("SELECT COUNT(*) FROM airdrops").fetchone()[0]
            pending = conn.execute("SELECT COUNT(*) FROM alerts WHERE acknowledged = 0").fetchone()[0]
            scans = conn.execute("SELECT COUNT(*) FROM scan_history").fetchone()[0]
            return {
                "active_airdrops": active,
                "total_airdrops": total,
                "pending_alerts": pending,
                "total_scans": scans,
            }


# ─── Default airdrops to seed ───
DEFAULT_AIRDROPS = [
    Airdrop(
        name="Hyperliquid Season 2",
        chain="ethereum",
        description="Hyperliquid perpetual DEX airdrop. Trade perps to earn points.",
        url="https://app.hyperliquid.xyz",
        requirements="Active trading on Hyperliquid perps",
        deadline="TBA",
        priority=9,
        estimated_value="High ($500-$5000+)",
    ),
    Airdrop(
        name="Monad Testnet",
        chain="ethereum",
        description="Monad L1 testnet participation for future mainnet airdrop.",
        url="https://www.monad.xyz",
        requirements="Testnet transactions, NFT minting, community engagement",
        deadline="TBA",
        priority=8,
        estimated_value="Medium-High",
    ),
    Airdrop(
        name="MegaETH",
        chain="ethereum",
        description="MegaETH L2 testnet. Build and interact for future airdrop.",
        url="https://megaeth.com",
        requirements="Testnet interactions, deploy contracts",
        deadline="TBA",
        priority=7,
        estimated_value="Medium",
    ),
    Airdrop(
        name="Base Ecosystem",
        chain="base",
        description="Coinbase Base L2 ecosystem airdrops from various protocols.",
        url="https://base.org",
        requirements="Multiple DeFi interactions on Base",
        deadline="Ongoing",
        priority=6,
        estimated_value="Medium (cumulative)",
    ),
    Airdrop(
        name="Linea Voyage",
        chain="ethereum",
        description="Consensys Linea L2 ecosystem points program.",
        url="https://linea.build",
        requirements="Testnet/mainnet interactions, bridge, swap",
        deadline="TBA",
        priority=7,
        estimated_value="Medium-High",
    ),
]


def seed_defaults(db: AirdropDB):
    """Seed database with default airdrops if empty."""
    existing = db.list_airdrops(status="active") + db.list_airdrops(status="ended")
    existing_names = {a.name for a in existing}
    for airdrop in DEFAULT_AIRDROPS:
        if airdrop.name not in existing_names:
            db.add_airdrop(airdrop)


if __name__ == "__main__":
    db = AirdropDB()
    seed_defaults(db)
    print(f"Database initialized at {config.DB_PATH}")
    for a in db.list_airdrops():
        print(f"  [{a.priority}/10] {a.name} ({a.chain}) — {a.status}")
