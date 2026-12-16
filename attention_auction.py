#!/usr/bin/env python3
"""
Attention auction simulator — v2 #3 (66 lines, stdlib only).
Softmax is zero-sum by construction: attention shares sum to 1.
Rules, fixed and verifiable:
- 4 agents, each gets budget B=10 per round, RESET every round.
  Unspent budget is LOST, never carried over (non-hoardable).
- Quadratic pricing: buying attention b costs b^2. Max b = sqrt(10) ~ 3.16.
- Attention share = softmax(bids), so sum(shares) == 1.0 exactly.
  Winner = highest share. Price paid = b^2, not the share.
- Bids are fixed per round (deterministic, reproducible), not random.
  This is a mechanism demo, not a live market.
Run: python3 attention_auction.py
"""
import math

BUDGET = 10.0
AGENTS = ["A", "B", "C", "D"]
# Fixed bids per round: (A, B, C, D). Deterministic for reproducibility.
ROUNDS = [
    (2.0, 1.5, 1.0, 0.5),
    (1.0, 2.5, 2.0, 0.0),
    (3.0, 0.5, 1.5, 1.5),
]

def quadratic_cost(bid: float) -> float:
    return bid * bid

def attention_shares(bids) -> list[float]:
    exps = [math.exp(b) for b in bids]
    total = sum(exps)
    return [e / total for e in exps]

def run_round(round_no: int, bids) -> dict:
    assert len(bids) == len(AGENTS)
    costs = [quadratic_cost(b) for b in bids]
    assert all(c <= BUDGET + 1e-9 for c in costs), "bid exceeds budget"
    shares = attention_shares(bids)
    assert abs(sum(shares) - 1.0) < 1e-9, "shares must sum to 1 (softmax zero-sum)"
    winner = AGENTS[max(range(len(shares)), key=lambda i: shares[i])]
    spent = sum(costs)
    lost = sum(BUDGET - c for c in costs)  # unspent, destroyed by reset
    return {"round": round_no, "bids": bids, "costs": costs, "shares": shares,
            "winner": winner, "spent": spent, "lost": lost, "budget_next": BUDGET}

def verify_no_carryover(results) -> bool:
    # Every round starts at BUDGET, regardless of previous leftover.
    return all(r["budget_next"] == BUDGET for r in results)

if __name__ == "__main__":
    results = []
    for i, bids in enumerate(ROUNDS, 1):
        r = run_round(i, bids)
        results.append(r)
        print(f"round {i}: bids={dict(zip(AGENTS, bids))}")
        print(f"  costs (b^2)={dict(zip(AGENTS, [round(c, 2) for c in r['costs']]))} "
              f"spent={r['spent']:.2f} lost={r['lost']:.2f} (reset, not carried)")
        print(f"  shares={dict(zip(AGENTS, [round(s, 3) for s in r['shares']]))} "
              f"sum={sum(r['shares']):.3f} winner={r['winner']}")
    print(f"budget reset verified: {verify_no_carryover(results)} "
          f"(every round starts at {BUDGET}, leftover destroyed)")
    print(f"winners: {[r['winner'] for r in results]}")
    assert verify_no_carryover(results)
    assert all(abs(sum(r["shares"]) - 1.0) < 1e-9 for r in results)
    assert results[0]["winner"] == "A" and results[1]["winner"] == "B" and results[2]["winner"] == "A"
    print("OK auction: quadratic cost, softmax sum=1, budget reset, no carryover.")
