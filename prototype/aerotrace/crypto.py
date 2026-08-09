from __future__ import annotations

import hashlib
import hmac
import json
import secrets


def sha256(data: str) -> str:
    return hashlib.sha256(data.encode("utf-8")).hexdigest()


class Keyring:
    def __init__(self) -> None:
        self._keys: dict[str, str] = {}

    def issue(self, identity: str) -> str:
        key = secrets.token_hex(32)
        self._keys[identity] = key
        return key

    def has(self, identity: str) -> bool:
        return identity in self._keys

    def sign(self, identity: str, payload: dict) -> str:
        if identity not in self._keys:
            raise ValueError(f"no signing key for {identity}")
        message = json.dumps(payload, sort_keys=True, separators=(",", ":"))
        return hmac.new(self._keys[identity].encode(), message.encode(), hashlib.sha256).hexdigest()

    def verify(self, identity: str, payload: dict, signature: str | None) -> bool:
        if signature is None:
            return False
        if identity not in self._keys:
            return False
        expected = self.sign(identity, payload)
        return hmac.compare_digest(expected, signature)

    def revoke(self, identity: str) -> None:
        self._keys.pop(identity, None)


class HashChain:
    def __init__(self, seed: str = "aerotrace-genesis") -> None:
        self._prev: str | None = None
        self._items: list[dict] = []
        self.seed = seed

    def append(self, payload: dict) -> dict:
        entry = {"payload": payload, "prev": self._prev or self.seed}
        entry["hash"] = sha256(json.dumps(entry, sort_keys=True, separators=(",", ":")))
        self._items.append(entry)
        self._prev = entry["hash"]
        return entry

    def _canonical(self, entry: dict) -> str:
        digest = {k: v for k, v in entry.items() if k != "hash"}
        return json.dumps(digest, sort_keys=True, separators=(",", ":"))

    def verify(self) -> bool:
        prev = self.seed
        for entry in self._items:
            expected = sha256(self._canonical(entry))
            if entry["hash"] != expected or entry["prev"] != prev:
                return False
            prev = entry["hash"]
        return True

    def as_rows(self) -> list[dict]:
        return list(self._items)
