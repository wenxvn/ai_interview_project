import secrets
import threading
import time
from typing import Any, Dict, Optional


class InMemorySessionStore:
    def __init__(self, ttl_seconds: int = 60 * 60 * 6):
        self.ttl_seconds = ttl_seconds
        self._data: Dict[str, Dict[str, Any]] = {}
        self._expires: Dict[str, float] = {}
        self._lock = threading.Lock()

    def _purge_expired(self) -> None:
        now = time.time()
        expired_ids = [sid for sid, expires_at in self._expires.items() if expires_at <= now]
        for sid in expired_ids:
            self._data.pop(sid, None)
            self._expires.pop(sid, None)

    def create_session_id(self) -> str:
        return secrets.token_urlsafe(32)

    def get(self, session_id: str) -> Dict[str, Any]:
        with self._lock:
            self._purge_expired()
            payload = self._data.get(session_id)
            if not isinstance(payload, dict):
                return {}
            self._expires[session_id] = time.time() + self.ttl_seconds
            return dict(payload)

    def save(self, session_id: str, payload: Dict[str, Any]) -> None:
        with self._lock:
            self._purge_expired()
            self._data[session_id] = dict(payload)
            self._expires[session_id] = time.time() + self.ttl_seconds

    def delete(self, session_id: Optional[str]) -> None:
        if not session_id:
            return
        with self._lock:
            self._data.pop(session_id, None)
            self._expires.pop(session_id, None)


session_store = InMemorySessionStore()
