import hashlib
import hmac
import json
import secrets


def sha256(data):
    return hashlib.sha256(data.encode("utf-8")).hexdigest()


class Keyring:
    # one hmac key per identity, standing in for the HSM. a real platform would
    # hold these non-exportable and sign inside the key device; here a dict is
    # enough to prove who could have produced a given signature.
    def __init__(self):
        self._keys = {}

    def issue(self, identity):
        key = secrets.token_hex(32)
        self._keys[identity] = key
        return key

    def has(self, identity):
        return identity in self._keys

    def sign(self, identity, payload):
        if identity not in self._keys:
            raise ValueError("no signing key for %s" % identity)
        message = json.dumps(payload, sort_keys=True, separators=(",", ":"))
        return hmac.new(self._keys[identity].encode(), message.encode(), hashlib.sha256).hexdigest()

    def verify(self, identity, payload, signature):
        if signature is None or identity not in self._keys:
            return False
        expected = self.sign(identity, payload)
        return hmac.compare_digest(expected, signature)

    def revoke(self, identity):
        self._keys.pop(identity, None)


class HashChain:
    # each row links to the previous row's hash, so editing one breaks every
    # row after it. the seed anchors the head of the chain.
    def __init__(self, seed="aerotrace-genesis"):
        self._prev = None
        self._items = []
        self.seed = seed

    def append(self, payload):
        entry = {"payload": payload, "prev": self._prev or self.seed}
        entry["hash"] = sha256(json.dumps(entry, sort_keys=True, separators=(",", ":")))
        self._items.append(entry)
        self._prev = entry["hash"]
        return entry

    def _canonical(self, entry):
        digest = {k: v for k, v in entry.items() if k != "hash"}
        return json.dumps(digest, sort_keys=True, separators=(",", ":"))

    def verify(self):
        prev = self.seed
        for entry in self._items:
            expected = sha256(self._canonical(entry))
            if entry["hash"] != expected or entry["prev"] != prev:
                return False
            prev = entry["hash"]
        return True

    def as_rows(self):
        return list(self._items)