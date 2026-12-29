"""Atomic, concurrency-safe SQLite decision-level replay prevention store (NF4).

Separate from JWT jti replay protection: rejects repeated decision or execution
submissions even when a fresh, valid JWT is supplied.
"""
from datetime import datetime, timezone
from pathlib import Path
import sqlite3
import threading


class DecisionReplayError(ValueError):
    """Raised when a decision/execution ID has already been executed (NF4 replay attempt)."""


class DecisionReplayStoreUnavailableError(RuntimeError):
    """Raised when the decision replay store is unavailable (fail closed)."""


class DecisionReplayStore:
    """Atomic, concurrency-safe SQLite decision-level replay prevention store."""

    def __init__(self, db_path: str) -> None:
        self.db_path = db_path
        self._lock = threading.Lock()
        self._init_schema()

    def _connect(self) -> sqlite3.Connection:
        if self.db_path != ":memory:":
            Path(self.db_path).parent.mkdir(parents=True, exist_ok=True)
        conn = sqlite3.connect(self.db_path, timeout=5.0, isolation_level=None)
        conn.execute("PRAGMA busy_timeout = 5000")
        return conn

    def _init_schema(self) -> None:
        try:
            with self._lock:
                conn = self._connect()
                try:
                    if self.db_path != ":memory:":
                        conn.execute("PRAGMA journal_mode=WAL")
                    conn.execute(
                        "CREATE TABLE IF NOT EXISTS decision_replay ("
                        "decision_key TEXT PRIMARY KEY, "
                        "scope TEXT NOT NULL, "
                        "decision_id TEXT NOT NULL, "
                        "action TEXT NOT NULL, "
                        "actor TEXT NOT NULL, "
                        "recorded_at TEXT NOT NULL)"
                    )
                finally:
                    conn.close()
        except sqlite3.Error as exc:
            raise DecisionReplayStoreUnavailableError(f"Failed to initialize decision replay store: {exc}") from exc

    def consume_decision(self, scope: str, decision_id: str, action: str, actor: str) -> None:
        """Atomically record decision execution; raises DecisionReplayError on duplicate."""
        clean_scope = (scope or "").strip()
        clean_id = (decision_id or "").strip()
        if not clean_scope or not clean_id:
            raise ValueError("Decision scope and decision_id are required.")
        key = f"{clean_scope}:{clean_id}"
        now_iso = datetime.now(timezone.utc).isoformat()
        try:
            with self._lock:
                conn = self._connect()
                try:
                    conn.execute("BEGIN IMMEDIATE")
                    conn.execute(
                        "INSERT INTO decision_replay (decision_key, scope, decision_id, action, actor, recorded_at) "
                        "VALUES (?, ?, ?, ?, ?, ?)",
                        (key, clean_scope, clean_id, action, actor, now_iso),
                    )
                    conn.execute("COMMIT")
                except sqlite3.IntegrityError as exc:
                    conn.execute("ROLLBACK")
                    raise DecisionReplayError(
                        f"Decision '{clean_id}' in scope '{clean_scope}' has already been executed (replay rejected)."
                    ) from exc
                except sqlite3.Error as exc:
                    try:
                        conn.execute("ROLLBACK")
                    except sqlite3.Error:
                        pass
                    raise DecisionReplayStoreUnavailableError(f"Decision replay store failure: {exc}") from exc
                finally:
                    conn.close()
        except (DecisionReplayError, DecisionReplayStoreUnavailableError):
            raise
        except sqlite3.Error as exc:
            raise DecisionReplayStoreUnavailableError(f"Decision replay store unavailable: {exc}") from exc

    def clear_scope(self, scope: str) -> None:
        """Clear recorded decisions for a scope (used by test reset fixtures)."""
        with self._lock:
            conn = self._connect()
            try:
                conn.execute("BEGIN IMMEDIATE")
                conn.execute("DELETE FROM decision_replay WHERE scope = ?", (scope,))
                conn.execute("COMMIT")
            finally:
                conn.close()

    def release_decision(self, scope: str, decision_id: str) -> None:
        """Release a decision reservation when no external execution occurred (e.g. unconfigured)."""
        key = f"{(scope or '').strip()}:{(decision_id or '').strip()}"
        with self._lock:
            conn = self._connect()
            try:
                conn.execute("BEGIN IMMEDIATE")
                conn.execute("DELETE FROM decision_replay WHERE decision_key = ?", (key,))
                conn.execute("COMMIT")
            finally:
                conn.close()
