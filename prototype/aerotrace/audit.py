from __future__ import annotations

from datetime import datetime, timezone


class AuditEmitter:
    def __init__(self) -> None:
        self.events: list[str] = []

    def emit(self, message: str) -> None:
        stamp = datetime.now(timezone.utc).strftime("%H:%M:%S")
        self.events.append(f"[{stamp}] {message}")

    def snapshot(self) -> list[str]:
        return list(self.events)

    def tail(self, limit: int = 8) -> list[str]:
        return self.events[-limit:]
