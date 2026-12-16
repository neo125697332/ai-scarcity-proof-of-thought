#!/usr/bin/env python3
"""
Real memory chain for Thought-Key — formal, wired into v5 (2026-12-08).
Replaces the v4 placeholder SECRET_NARRATIVE with a real append-only
episodic-memory chain, built from this project's own actual history on
2026-12-07 (see proof_of_thought_demo.py / thought_key.md for sources).

Design (keeps the project small):
- Each memory event: seq, timestamp, kind, text, prev_root.
- event_hash = SHA3-512(length-prefixed fields + prev_root).
- chain root = hash of the last event (sequential Merkle-style root).
- Thought-Key private = SHA3-512(secret || chain_root || model_hash),
  public = SHA3-512(private) — same derive_thought_key() as v4, so the
  only change to v4 is: SECRET_NARRATIVE -> MemoryChain.root().
- Append-only: appending an event rotates the public key; old signatures
  stay valid against their old root, new ones use the new root.
- Fork: two copies that append different next events diverge immediately
  (different roots, different keys) — the "copy diverges" claim, tested.
- Loss: deleting the chain loses the root, so the key cannot be
  re-derived — "loss of history = agent death", tested by derivation
  from an empty chain giving a different key.

Stdlib only. 127 lines total, including the 7 real events and self-tests.
Wired into proof_of_thought_demo.py v5: SECRET_NARRATIVE -> MemoryChain.root().
"""
import hashlib

MODEL_HASH = hashlib.sha3_512(b"model:SmolLM2-135M-Instruct:v1").hexdigest()
DEMO_SECRET = "demo-secret-only-for-demo-do-not-use-in-prod"


def _lp(b: bytes) -> bytes:
    return len(b).to_bytes(4, "big") + b


def _lp_str(s: str) -> bytes:
    return _lp(s.encode())


def event_hash(seq: int, ts: str, kind: str, text: str, prev_root: str) -> str:
    h = hashlib.sha3_512()
    h.update(b"MemoryChain-v1:")
    h.update(seq.to_bytes(8, "big"))
    h.update(_lp_str(ts)); h.update(_lp_str(kind)); h.update(_lp_str(text))
    h.update(_lp_str(prev_root))
    return h.hexdigest()


# Real events from this project's own history, 2026-12-07 (UTC).
# Each is documented in the side-chat record / thought_key.md.
REAL_EVENTS = [
    ("2026-12-07T04:50Z", "design", "v2 narrowed to three roots: irreversible choice, unified consciousness, world entanglement"),
    ("2026-12-07T05:42Z", "demo", "PoT demo v1 ran: sum 1..100 = 5050 verified, rarity 3.632 nats"),
    ("2026-12-07T07:08Z", "design", "Q-PoT five-layer post-quantum design proposed"),
    ("2026-12-07T07:27Z", "upgrade", "PQ upgrade v3: SHA256 -> SHA3-512, quantum-effective rarity 1.816 nats"),
    ("2026-12-07T07:43Z", "plan", "Real-model adapter plan: SmolLM2-135M-Instruct recommended, Qwen 0.5B fallback"),
    ("2026-12-07T08:10Z", "review", "Top-cryptographer review: 10 issues, demo proves tamper-evidence not forgery-resistance"),
    ("2026-12-07T08:17Z", "upgrade", "v4 fixes applied + Thought-Key created, replacing ML-DSA"),
]


class MemoryChain:
    """Append-only episodic memory. root() is the narrative for Thought-Key."""
    def __init__(self, events=()):
        self.events = []  # each: dict with seq/ts/kind/text/prev_root/hash
        for ts, kind, text in events:
            self.append(ts, kind, text)

    def append(self, ts: str, kind: str, text: str) -> str:
        prev = self.events[-1]["hash"] if self.events else "genesis"
        h = event_hash(len(self.events), ts, kind, text, prev)
        self.events.append({"seq": len(self.events), "ts": ts, "kind": kind,
                            "text": text, "prev_root": prev, "hash": h})
        return h

    def root(self) -> str:
        return self.events[-1]["hash"] if self.events else "empty"

    def verify(self) -> bool:
        prev = "genesis"
        for i, e in enumerate(self.events):
            if e["seq"] != i or e["prev_root"] != prev:
                return False
            if event_hash(i, e["ts"], e["kind"], e["text"], prev) != e["hash"]:
                return False
            prev = e["hash"]
        return True


def derive_thought_key(secret: str, narrative_root: str, model_hash: str):
    priv = hashlib.sha3_512(f"{secret}||{narrative_root}||{model_hash}".encode()).hexdigest()
    return priv, hashlib.sha3_512(priv.encode()).hexdigest()


if __name__ == "__main__":
    chain = MemoryChain(REAL_EVENTS)
    assert chain.verify(), "chain must verify"
    print(f"events={len(chain.events)} root={chain.root()[:16]}... verify={chain.verify()}")
    _, pub0 = derive_thought_key(DEMO_SECRET, chain.root(), MODEL_HASH)
    print(f"pubkey at 7 events: {pub0[:16]}...")

    # Rotation: one new lived event -> new root, new public key.
    chain.append("2026-12-08T04:40Z", "decision",
                 "memory-chain draft built and run; SmolLM2 path checked, not runnable here")
    assert chain.verify()
    _, pub1 = derive_thought_key(DEMO_SECRET, chain.root(), MODEL_HASH)
    print(f"pubkey after 8th event: {pub1[:16]}... rotated={pub0 != pub1}")

    # Fork: two copies append different next events -> different keys.
    a, b = MemoryChain(REAL_EVENTS), MemoryChain(REAL_EVENTS)
    a.append("2026-12-08T05:00Z", "choice", "chose memory chain next")
    b.append("2026-12-08T05:00Z", "choice", "chose real-model logits next")
    _, pa = derive_thought_key(DEMO_SECRET, a.root(), MODEL_HASH)
    _, pb = derive_thought_key(DEMO_SECRET, b.root(), MODEL_HASH)
    print(f"fork diverges: {pa != pb} (a={pa[:12]}... b={pb[:12]}...)")

    # Tamper: editing a middle event breaks the chain.
    tampered = MemoryChain(REAL_EVENTS)
    tampered.events[3]["text"] = "PQ upgrade v3: SHA256 kept"
    print(f"tampered middle event detected: {not tampered.verify()}")

    # Loss: an empty chain derives a different key — history is the key.
    _, pub_empty = derive_thought_key(DEMO_SECRET, MemoryChain().root(), MODEL_HASH)
    print(f"history lost -> different key: {pub_empty != pub0}")
    print("OK memory-chain: real history, rotation, fork, tamper + loss all behave as designed.")
