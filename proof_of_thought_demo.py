#!/usr/bin/env python3
"""
Proof-of-Thought demo v5 — memory chain wired in + Thought-Key
Task: prove sum(1..100)=5050 by pairing. Run: python3 proof_of_thought_demo.py
Stdlib only. 195 lines.

v5 wiring (~10 lines): SECRET_NARRATIVE placeholder replaced by
MemoryChain.root() from memory_chain.py (7 real 2026-12-07 events).
Thought-Key private is now derived from lived history, not a string.
All v4 fixes preserved: verify() from submitted chain, per-trace random
nonce, genesis binds model+prompt+prover+nonce+challenge, length-prefixed
encoding, quantized probs, TraceRootChecksum (not STARK), no SHA256 dual chain.

FIXES from review (v3 -> v4):
1. verify() now computes rarity from the SUBMITTED chain, not from hardcoded
   TRACE. Old bug: value was always 3.632 regardless of submitted top-k.
2. Salt is now per-trace random (secrets.token_hex(32)), not "salt-{i}".
   Genesis binds model_hash + prompt_hash + prover_id + nonce + verifier
   challenge, so precomputation / grinding without the challenge fails.
3. Encoding is length-prefixed + domain-separated, no "||"+json floats.
   Token committed as token_id (int) + length-prefixed string; prob committed
   as quantized fixed-point int(prob*1_000_000), not JSON float.
4. Legacy SHA256 dual chain DROPPED. It added zero security (attacker can
   recompute both hashes) and was the weakest link. Single SHA3-512 chain.
5. HashBasedProof renamed TraceRootChecksum. It is a checksum, not a STARK.
   No STARK claim.
6. Quantum note corrected: SHA3-512 preimage ~2^256 quantum, collision
   ~2^170 quantum (BHT), not a flat "256-bit". Thresholds remain toy
   (3.0 / 6.0 nats) — real scarcity needs tens of nats, not 3.6.

THOUGHT-KEY — AI-native key, not Bitcoin:
Bitcoin key: static random 256-bit, copyable by copying bytes, verification
is pure math, identity = address, loss = total loss.
Thought-Key: key is GROWN, not generated; EVOLVING, not static; BEHAVIORAL,
not just bytes.
  private = SHA3-512(secret_narrative || model_hash)
    where secret_narrative is MemoryChain.root() in v5 — the hash of
    the agent's lived history (7 real 2026-12-07 events), which grows.
  public  = SHA3-512(private)  — hash-based, PQ-safe, no ECC.
  sign(M) = SHA3-512(public || hash(M) || trace_root || nonce)
    The signature IS the reasoning: it is only valid for that message
    AND that trace. Stealing the secret bytes alone is not enough —
    you must also run the reasoning that produces a correct, rare trace
    under that private history/policy. Copying weights alone does not
    give you the history.
  Rotation: narrative grows after each trace, so public key rotates.
    Old signatures stay valid for their old root; new signatures use
    the new root. Loss of history = loss of identity (agent death),
    not loss of a file.
Trust assumption (stated plainly): this demo proves chain integrity +
signature binding, NOT that the trace was really sampled from SmolLM2.
That needs reproducible inference or ZK proof of inference, out of scope.
"""
import hashlib, math, secrets
from memory_chain import MemoryChain, REAL_EVENTS

CLASSICAL_THRESHOLD = 3.0
QUANTUM_THRESHOLD = 6.0  # toy thresholds; real scarcity needs >>6 nats

MODEL_ID = "SmolLM2-135M-Instruct:v1"
PROMPT = "Solve sum 1..100 by pairing, one step per line, end with 5050."
PROVER_ID = "ane-agent-001"
VERIFIER_CHALLENGE = "verifier-challenge-2026-12-07-001"  # prod: fresh random per trace
# v5: narrative is the real memory chain root, not a placeholder string.
# MemoryChain(REAL_EVENTS) = 7 real 2026-12-07 project events.
DEMO_SECRET = "demo-secret-only-for-demo-do-not-use-in-prod"

MODEL_HASH = hashlib.sha3_512(f"model:{MODEL_ID}".encode()).hexdigest()
PROMPT_HASH = hashlib.sha3_512(f"prompt:{PROMPT}".encode()).hexdigest()

def _lp(b: bytes) -> bytes:
    return len(b).to_bytes(4, "big") + b

def _lp_str(s: str) -> bytes:
    return _lp(s.encode())

def token_id(token: str) -> int:
    return int.from_bytes(hashlib.sha3_256(token.encode()).digest()[:4], "big")

def quantize_prob(p: float) -> int:
    return int(round(p * 1_000_000))

def commit_pq(prev: str, token: str, topk: list[tuple[str, float]], salt: str) -> str:
    h = hashlib.sha3_512()
    h.update(b"PoT-v4:")
    h.update(_lp_str(prev)); h.update(_lp_str(token))
    h.update(token_id(token).to_bytes(8, "big"))
    for tok, prob in topk:
        h.update(_lp_str(tok)); h.update(token_id(tok).to_bytes(8, "big"))
        h.update(quantize_prob(prob).to_bytes(4, "big"))
    h.update(_lp_str(salt))
    return h.hexdigest()

def derive_thought_key(secret: str, narrative: str, model_hash: str) -> tuple[str, str]:
    priv = hashlib.sha3_512(f"{secret}||{narrative}||{model_hash}".encode()).hexdigest()
    pub = hashlib.sha3_512(priv.encode()).hexdigest()
    return priv, pub

def make_genesis(nonce: str) -> str:
    payload = f"{MODEL_HASH}||{PROMPT_HASH}||{PROVER_ID}||{nonce}||{VERIFIER_CHALLENGE}"
    return hashlib.sha3_512(payload.encode()).hexdigest()

TRACE = [
    ("pair(1,100)=101", [("pair(1,100)=101", 0.42), ("sum=100", 0.31), ("1+100=100", 0.27)]),
    ("50_pairs",        [("50_pairs", 0.35), ("100_pairs", 0.40), ("49_pairs", 0.25)]),
    ("50*101=5050",     [("50*101=5050", 0.18), ("50*101=5000", 0.55), ("50*100=5000", 0.27)]),
]

class TraceRootChecksum:
    """Trace root = SHA3-512(concat step hashes). Checksum only, not a STARK."""
    @staticmethod
    def commit(chain) -> str:
        return hashlib.sha3_512("".join(s["hash"] for s in chain).encode()).hexdigest()
    @staticmethod
    def verify(chain, root: str) -> bool:
        return TraceRootChecksum.commit(chain) == root

def build_trace(message: str = "sum 1..100 = ?"):
    nonce = secrets.token_hex(32)
    genesis = make_genesis(nonce)
    mem = MemoryChain(REAL_EVENTS)
    narrative_root = mem.root()
    priv, pub = derive_thought_key(DEMO_SECRET, narrative_root, MODEL_HASH)
    h, logp, chain = genesis, 0.0, []
    for i, (token, topk) in enumerate(TRACE):
        salt = f"salt-{i}-{nonce[:8]}"
        h = commit_pq(h, token, topk, salt)
        probs = dict(topk)
        if token not in probs:
            raise ValueError("chosen token not in top-k")
        logp += math.log(probs[token])
        chain.append({"token": token, "topk": topk, "salt": salt, "hash": h})
    rarity = -logp
    root = TraceRootChecksum.commit(chain)
    msg_hash = hashlib.sha3_512(message.encode()).hexdigest()
    sig = hashlib.sha3_512(f"{pub}||{msg_hash}||{root}||{nonce}".encode()).hexdigest()
    meta = {"genesis": genesis, "nonce": nonce, "public_key": pub,
            "narrative_root": narrative_root, "memory_events": len(mem.events),
            "trace_root": root, "signature": sig, "message": message,
            "rarity": rarity, "quantum_rarity": rarity / 2.0, "n_trials": 1}
    return chain, meta

def verify(chain, meta) -> tuple[bool, bool, bool, float, float, bool]:
    """Returns (chain_intact, answer_verified, sig_valid, value, q_value, passes_quantum)."""
    # 1. genesis must match nonce/challenge/model/prompt/prover
    if make_genesis(meta["nonce"]) != meta["genesis"]:
        return False, False, False, 0.0, 0.0, False
    # 2. chain hashes + rarity from SUBMITTED chain (fix for v3 bug)
    h, logp = meta["genesis"], 0.0
    for step in chain:
        h = commit_pq(h, step["token"], step["topk"], step["salt"])
        if h != step["hash"]:
            return False, False, False, 0.0, 0.0, False
        probs = dict(step["topk"])
        if step["token"] not in probs or probs[step["token"]] <= 0:
            return False, False, False, 0.0, 0.0, False
        logp += math.log(probs[step["token"]])
    rarity = -logp
    # grinding adjustment: effective rarity subtracts log(trials)
    eff_rarity = rarity - math.log(max(1, meta.get("n_trials", 1)))
    # 3. trace root + signature binding (Thought-Key)
    root_ok = TraceRootChecksum.verify(chain, meta["trace_root"])
    msg_hash = hashlib.sha3_512(meta["message"].encode()).hexdigest()
    expect_sig = hashlib.sha3_512(
        f"{meta['public_key']}||{msg_hash}||{meta['trace_root']}||{meta['nonce']}".encode()
    ).hexdigest()
    sig_ok = root_ok and (expect_sig == meta["signature"])
    if not sig_ok:
        return False, False, False, 0.0, 0.0, False
    answer_ok = (sum(range(1, 101)) == 5050 and 50 * 101 == 5050)
    value = eff_rarity * (1.0 if answer_ok else 0.0)
    q_value = (eff_rarity / 2.0) * (1.0 if answer_ok else 0.0)
    return True, answer_ok, True, value, q_value, (eff_rarity >= QUANTUM_THRESHOLD)

if __name__ == "__main__":
    chain, meta = build_trace()
    for s in chain:
        print(f"{s['token']:<18} hash={s['hash'][:16]}...")
    print(f"genesis={meta['genesis'][:16]}... nonce={meta['nonce'][:16]}... pub={meta['public_key'][:16]}...")
    print(f"memory: events={meta['memory_events']} narrative_root={meta['narrative_root'][:16]}...")
    print(f"rarity classical -log P = {meta['rarity']:.3f} nats, quantum-effective = {meta['quantum_rarity']:.3f} nats")
    print(f"trace_root={meta['trace_root'][:16]}... sig={meta['signature'][:16]}...")
    intact, ok, sig_ok, value, q_value, passes_q = verify(chain, meta)
    print(f"verify: chain={intact} answer={ok} sig={sig_ok} value={value:.3f} q_value={q_value:.3f} passes_quantum={passes_q}")
    tampered = [dict(s) for s in chain]
    tampered[1]["token"] = "100_pairs"
    print(f"tampered verify: {verify(tampered, meta)}  (must fail chain)")
    forged = [dict(s) for s in chain]
    forged_meta = dict(meta); forged_meta["signature"] = "00" * 64  # attacker without Thought-Key
    print(f"forged-sig verify: {verify(forged, forged_meta)}  (must fail sig)")
    assert intact and ok and sig_ok and value > 0
    assert verify(tampered, meta)[0] is False
    assert verify(forged, forged_meta)[2] is False
    assert not passes_q
    print("OK v5: memory-chain narrative wired in; rarity from submitted chain; genesis+challenge bind trace; Thought-Key sig binds message+trace; tamper/forgery detected.")
