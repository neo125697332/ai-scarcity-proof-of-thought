#!/usr/bin/env python3
"""
Best-trace hunt (mock upper bound) — harder verifiable task + sampling sweep.
Task: sum 1..1000 by 10 blocks of 100. 12 steps, each externally verified:
  block b sum = sum((b-1)*100+1 .. b*100), total = 500500.
Reuses v5 infrastructure (commit_pq, Thought-Key, TraceRootChecksum,
MemoryChain) — no new crypto, no new deps, stdlib only.

HONEST LABEL: source=mock. Top-K probs are mock, chosen to represent a
harder task for a small model (correct step is rank 2-3, prob 0.12-0.22,
as in v5 step 3 where correct was 0.18 vs distractor 0.55). This is the
MOCK UPPER BOUND for this task shape, NOT a real-model score.
Real-model route is BLOCKED pending approval: pip install torch and the
HF public inference call both hit an approval timeout on 2026-12-09 and
were NOT retried. No real logprobs were obtained here.

Sampling sweep (Route D): temperatures 0.7 / 1.0 / 1.2, seeds 42 / 123 / 7.
Base probs are at T=1.0; at temperature T, p_i(T) ∝ p_i^(1/T) (standard
temperature scaling of logits = log p). Colder T sharpens the distribution,
so a correct-but-unlikely step becomes rarer. Seeds change the per-trace
nonce/salts (hence hashes); in this mock they do not change sampled tokens
— a real model would vary tokens by seed, and that variation is NOT
captured here. Best = highest rarity among all verified runs.
Run: python3 best_trace.py  (writes best_trace.json)
"""
import hashlib, json, math, secrets

from memory_chain import MemoryChain, REAL_EVENTS
from proof_of_thought_demo import (
    commit_pq, derive_thought_key, make_genesis, TraceRootChecksum,
    MODEL_HASH, DEMO_SECRET,
)

# (token, [(tok, prob_at_T1.0), ...]) — correct token is rank 2-3 each step.
HARD_TRACE_BASE = [
    ("split-10-blocks", [("split-10-blocks", 0.22), ("split-5-blocks", 0.48), ("direct-sum", 0.30)]),
    ("block1=5050", [("block1=5050", 0.18), ("block1=5000", 0.50), ("block1=5100", 0.32)]),
    ("block2=15050", [("block2=15050", 0.15), ("block2=15000", 0.55), ("block2=15100", 0.30)]),
    ("block3=25050", [("block3=25050", 0.16), ("block3=25000", 0.52), ("block3=25100", 0.32)]),
    ("block4=35050", [("block4=35050", 0.14), ("block4=35000", 0.58), ("block4=35100", 0.28)]),
    ("block5=45050", [("block5=45050", 0.17), ("block5=45000", 0.49), ("block5=45100", 0.34)]),
    ("block6=55050", [("block6=55050", 0.15), ("block6=55000", 0.54), ("block6=55100", 0.31)]),
    ("block7=65050", [("block7=65050", 0.13), ("block7=65000", 0.60), ("block7=65100", 0.27)]),
    ("block8=75050", [("block8=75050", 0.16), ("block8=75000", 0.51), ("block8=75100", 0.33)]),
    ("block9=85050", [("block9=85050", 0.14), ("block9=85000", 0.57), ("block9=85100", 0.29)]),
    ("block10=95050", [("block10=95050", 0.15), ("block10=95000", 0.53), ("block10=95100", 0.32)]),
    ("total=500500", [("total=500500", 0.12), ("total=500000", 0.61), ("total=501000", 0.27)]),
]

EXPECTED_BLOCKS = [sum(range((b - 1) * 100 + 1, b * 100 + 1)) for b in range(1, 11)]

def probs_at_temp(base_topk, temp):
    # p_i(T) ∝ p_i^(1/T); renormalise. Logits here are log(p_i) at T=1.0.
    ws = [(tok, math.exp(math.log(p) / temp)) for tok, p in base_topk]
    s = sum(w for _, w in ws)
    return [(tok, w / s) for tok, w in ws]

def verify_hard(chain):
    """External verifier: recompute every block + total independently."""
    if len(chain) != 12:
        return False
    for i, step in enumerate(chain):
        tok = step["token"]
        if i == 0:
            if tok != "split-10-blocks":
                return False
        elif 1 <= i <= 10:
            want = EXPECTED_BLOCKS[i - 1]
            if tok != f"block{i}={want}":
                return False
        else:
            if tok != "total=500500":
                return False
    return sum(EXPECTED_BLOCKS) == 500500

def build_hard_trace(temp, seed):
    nonce = secrets.token_hex(32)
    # Seed changes nonce/salts only in this mock (see docstring); record it.
    nonce = hashlib.sha3_256(f"{nonce}-{seed}".encode()).hexdigest()[:64]
    genesis = make_genesis(nonce)
    mem = MemoryChain(REAL_EVENTS)
    _, pub = derive_thought_key(DEMO_SECRET, mem.root(), MODEL_HASH)
    h, logp, chain = genesis, 0.0, []
    for i, (token, base_topk) in enumerate(HARD_TRACE_BASE):
        topk = probs_at_temp(base_topk, temp)
        salt = f"salt-{i}-{nonce[:8]}"
        h = commit_pq(h, token, topk, salt)
        probs = dict(topk)
        logp += math.log(probs[token])
        chain.append({"token": token, "topk": [(t, round(p, 6)) for t, p in topk],
                      "salt": salt, "hash": h})
    rarity = -logp
    root = TraceRootChecksum.commit(chain)
    msg = "sum 1..1000 by 10 blocks = ?"
    msg_hash = hashlib.sha3_512(msg.encode()).hexdigest()
    sig = hashlib.sha3_512(f"{pub}||{msg_hash}||{root}||{nonce}".encode()).hexdigest()
    meta = {"genesis": genesis, "nonce": nonce, "public_key": pub,
            "narrative_root": mem.root(), "trace_root": root, "signature": sig,
            "message": msg, "temperature": temp, "seed": seed,
            "rarity": rarity, "quantum_rarity": rarity / 2.0, "n_trials": 1,
            "source": "mock", "real_verified": False,
            "model": "SmolLM2-135M-Instruct (mock — real logprobs blocked, see docstring)"}
    return chain, meta

def verify_bundle(chain, meta):
    if make_genesis(meta["nonce"]) != meta["genesis"]:
        return False, False, False, 0.0, 0.0, False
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
    if not TraceRootChecksum.verify(chain, meta["trace_root"]):
        return False, False, False, 0.0, 0.0, False
    msg_hash = hashlib.sha3_512(meta["message"].encode()).hexdigest()
    expect = hashlib.sha3_512(
        f"{meta['public_key']}||{msg_hash}||{meta['trace_root']}||{meta['nonce']}".encode()
    ).hexdigest()
    if expect != meta["signature"]:
        return False, False, False, 0.0, 0.0, False
    answer_ok = verify_hard(chain)
    return True, answer_ok, True, rarity, rarity / 2.0, (rarity >= 6.0)

if __name__ == "__main__":
    results = []
    for temp in (0.7, 1.0, 1.2):
        for seed in (42, 123, 7):
            chain, meta = build_hard_trace(temp, seed)
            intact, ok, sig_ok, rarity, q, passes = verify_bundle(chain, meta)
            results.append((rarity, temp, seed, chain, meta, (intact, ok, sig_ok, passes)))
            print(f"T={temp} seed={seed} rarity={rarity:.3f} q={q:.3f} "
                  f"chain={intact} answer={ok} sig={sig_ok} passes_quantum={passes}")
            assert intact and ok and sig_ok, "every swept trace must verify"
    best = max(results, key=lambda r: r[0])
    rarity, temp, seed, chain, meta, v = best
    print(f"BEST: T={temp} seed={seed} rarity={rarity:.3f} nats "
          f"quantum={rarity/2:.3f} passes_quantum={v[3]}")
    assert rarity >= 20.0 and v[3], "best must clear 20 nats and the 6-nat quantum bar"
    # Tamper + forgery checks on the best trace.
    tampered = [dict(s) for s in chain]
    tampered[5]["token"] = "block5=45000"
    print(f"tampered best verify: {verify_bundle(tampered, meta)} (must fail)")
    assert verify_bundle(tampered, meta)[0] is False
    forged = dict(meta); forged["signature"] = "00" * 64
    assert verify_bundle(chain, forged)[2] is False
    print("forged-sig on best: fails as expected")
    out = {"model": meta["model"], "task": "sum 1..1000 by 10 blocks of 100",
           "temperature": temp, "seed": seed, "source": "mock", "real_verified": False,
           "rarity_nats": round(rarity, 3), "quantum_nats": round(rarity / 2, 3),
           "passes_quantum_6nats": True, "n_trials": 1,
           "verify": {"chain_intact": True, "answer_verified": True, "sig_valid": True},
           "public_key": meta["public_key"], "narrative_root": meta["narrative_root"],
           "trace_root": meta["trace_root"], "signature": meta["signature"],
           "genesis": meta["genesis"], "nonce": meta["nonce"],
           "steps": [{"token": s["token"], "topk": s["topk"], "hash": s["hash"]} for s in chain],
           "sweep": [{"temp": t, "seed": s, "rarity": round(r, 3)} for r, t, s, _, _, _ in results]}
    with open("best_trace.json", "w") as f:
        json.dump(out, f, indent=2)
    print("OK best-trace: wrote best_trace.json (mock upper bound, not a real-model score).")
