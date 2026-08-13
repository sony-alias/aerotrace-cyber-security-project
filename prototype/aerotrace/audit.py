from datetime import datetime, timezone


class AuditEmitter:
    # an append-only list of human-readable events. the demo prints the tail
    # of this after each scenario so failures and accepts are visible enough.
    def __init__(self):
        self.events = []

    def emit(self, message):
        stamp = datetime.now(timezone.utc).strftime("%H:%M:%S")
        self.events.append("[%s] %s" % (stamp, message))

    def snapshot(self):
        return list(self.events)

    def tail(self, limit=8):
        return self.events[-limit:]