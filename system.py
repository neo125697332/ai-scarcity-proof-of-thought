#!/usr/bin/env python3
"""System entry — one command runs the whole AI-scarcity system (v5).
Run: python3 system.py
Prints verification for all three parts, no big framework. Stdlib only
(except real_model_adapter, which isolates torch/transformers inside itself).
"""
from proof_of_thought_demo import build_trace, verify
from memory_chain import MemoryChain, REAL_EVENTS, derive_thought_key, MODEL_HASH, DEMO_SECRET
from attention_auction import run_round, ROUNDS, verify_no_carryover
from real_model_adapter import generate_trace, check_environment
from best_trace import build_hard_trace, verify_bundle

def main():
    print("== 1. Proof-of-Thought v5 ==")
    chain, meta = build_trace()
    intact, ok, sig_ok, value, qv, passes_q = verify(chain, meta)
    print(f"PoT: rarity={meta['rarity']:.3f} q={qv:.3f} chain={intact} answer={ok} "
          f"sig={sig_ok} passes_quantum={passes_q} memory_events={meta['memory_events']}")
    assert intact and ok and sig_ok

    print("== 2. Memory chain + Thought-Key ==")
    mem = MemoryChain(REAL_EVENTS)
    _, pub = derive_thought_key(DEMO_SECRET, mem.root(), MODEL_HASH)
    print(f"memory: events={len(mem.events)} verify={mem.verify()} "
          f"root={mem.root()[:16]}... pub={pub[:16]}... matches_PoT={pub == meta['public_key']}")
    assert mem.verify() and pub == meta["public_key"]

    print("== 3. Attention auction ==")
    results = [run_round(i, bids) for i, bids in enumerate(ROUNDS, 1)]
    print(f"auction: winners={[r['winner'] for r in results]} "
          f"shares_sum={[round(sum(r['shares']), 3) for r in results]} "
          f"budget_reset={verify_no_carryover(results)}")
    assert verify_no_carryover(results)

    print("== 4. Real-model adapter (mock here) ==")
    env = check_environment()
    trace, info = generate_trace()
    print(f"adapter: source={info['source']} real_verified={info['real_verified']} "
          f"torch={env['torch']} avail={env['avail_mb']}MB steps={len(trace)}")
    assert info["source"] == "mock" and not info["real_verified"]

    print("== 5. Best trace (mock upper bound, harder task) ==")
    bchain, bmeta = build_hard_trace(0.7, 42)
    bi, bok, bsig, brarity, bq, bpasses = verify_bundle(bchain, bmeta)
    print(f"best: task=sum 1..1000/10 blocks T=0.7 seed=42 rarity={brarity:.3f} "
          f"q={bq:.3f} chain={bi} answer={bok} sig={bsig} passes_quantum={bpasses} (mock)")
    assert bi and bok and bsig and bpasses and brarity >= 20.0

    print("OK system: PoT v5 + memory chain + auction + adapter + best-trace all verified (mock Top-K).")

if __name__ == "__main__":
    main()
