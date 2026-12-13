"""Long-term memory: user preferences in a LangGraph Store, shared across threads/runs.

Namespace ("preferences", <user_id>), key "defaults". The checkpointer remembers one run
(thread); the Store remembers the user. With the SQLite store it survives restarts.
"""

from __future__ import annotations

import logging
import sqlite3
from pathlib import Path

from langgraph.store.base import BaseStore
from langgraph.store.memory import InMemoryStore

log = logging.getLogger(__name__)
PREF_KEY = "defaults"
REMEMBERED_FIELDS = ("currency", "country_code", "work_mode")


def _ns(user_id: str) -> tuple[str, str]:
    return ("preferences", user_id or "default")


def load_prefs(store: BaseStore | None, user_id: str) -> dict:
    if store is None:
        return {}
    try:
        item = store.get(_ns(user_id), PREF_KEY)
    except Exception as e:  # noqa: BLE001 - memory must never break a run
        log.warning("Could not read preferences: %s", e)
        return {}
    return dict(item.value) if item else {}


def save_prefs(store: BaseStore | None, user_id: str, updates: dict) -> dict:
    if store is None:
        return {}
    current = load_prefs(store, user_id)
    current.update({k: v for k, v in updates.items() if k in REMEMBERED_FIELDS and v})
    try:
        store.put(_ns(user_id), PREF_KEY, current)
    except Exception as e:  # noqa: BLE001
        log.warning("Could not save preferences: %s", e)
    return current


def make_store(path: str | None) -> BaseStore:
    """SQLite-backed store if possible (persists across restarts), else in-memory."""
    if path:
        try:
            from langgraph.store.sqlite import SqliteStore

            Path(path).parent.mkdir(parents=True, exist_ok=True)
            conn = sqlite3.connect(path, check_same_thread=False, isolation_level=None)
            store = SqliteStore(conn)
            store.setup()
            return store
        except Exception as e:  # noqa: BLE001
            log.warning("SQLite store unavailable (%s); using in-memory store.", e)
    return InMemoryStore()
