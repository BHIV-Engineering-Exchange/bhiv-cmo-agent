"""JSON file store for CMO planning, content briefs, channel calendar, tasks, and CXO exchanges.

Reuses the local filesystem storage area (no new DB engine, vector store, or model gateway).
"""
import json
from pathlib import Path
import threading
from typing import Any, Dict, List, Optional

from evidence_rag.config import REPO_ROOT


class CMOOpsStore:
    """Thread-safe local JSON collection store for CMO operational entities."""

    COLLECTIONS = (
        "campaign_plans",
        "content_briefs",
        "calendar_entries",
        "internal_tasks",
        "cxo_exchanges",
    )

    def __init__(self, data_dir: Optional[Path] = None) -> None:
        self.data_dir = Path(data_dir) if data_dir is not None else (REPO_ROOT / "data/workflow_records/ops")
        self.data_dir.mkdir(parents=True, exist_ok=True)
        self._lock = threading.Lock()

    def _path(self, collection: str) -> Path:
        if collection not in self.COLLECTIONS:
            raise ValueError(f"Unsupported ops collection '{collection}'.")
        return self.data_dir / f"{collection}.json"

    def _read_all(self, collection: str) -> List[Dict[str, Any]]:
        path = self._path(collection)
        if not path.exists():
            return []
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
            return data if isinstance(data, list) else []
        except Exception:
            return []

    def _write_all(self, collection: str, items: List[Dict[str, Any]]) -> None:
        self._path(collection).write_text(json.dumps(items, indent=2), encoding="utf-8")

    def list_items(self, collection: str) -> List[Dict[str, Any]]:
        with self._lock:
            return list(self._read_all(collection))

    def get_item(self, collection: str, key_field: str, key_val: str) -> Optional[Dict[str, Any]]:
        with self._lock:
            for item in self._read_all(collection):
                if item.get(key_field) == key_val:
                    return dict(item)
            return None

    def save_item(self, collection: str, key_field: str, item: Dict[str, Any]) -> Dict[str, Any]:
        with self._lock:
            items = self._read_all(collection)
            key_val = item.get(key_field)
            replaced = False
            for idx, existing in enumerate(items):
                if existing.get(key_field) == key_val:
                    items[idx] = item
                    replaced = True
                    break
            if not replaced:
                items.append(item)
            self._write_all(collection, items)
            return dict(item)

    def find_by_idempotency_key(self, collection: str, idempotency_key: str) -> Optional[Dict[str, Any]]:
        if not idempotency_key:
            return None
        with self._lock:
            for item in self._read_all(collection):
                if item.get("idempotency_key") == idempotency_key:
                    return dict(item)
            return None
