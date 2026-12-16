# AI-native artificial scarcity — full system (v5)

Status: complete and runnable, verified 2026-12-08/09. One command: `python3 system.py`
Total code: 728 lines (.py only, was 556 before the best-trace hunt).
Stdlib only in the core; heavy dependencies are isolated in
`real_model_adapter.py` and are NOT installed here. No model was
downloaded, no `pip install` was run.

## BEST RESULT — history best so far (2026-12-09)

**Best trace (mock upper bound, NOT a real-model score): rarity 27.247 nats,
quantum-effective 13.624 nats, passes_quantum=True (bar: 6 nats).**
Task: sum 1..1000 by 10 blocks of 100, 12 steps, temperature 0.7, seed 42.
`verify: chain=True answer=True sig=True`, every block recomputed
independently by the external verifier, total 500500. Tampered best trace
fails; forged signature on best fails. Evidence saved in `best_trace.json`
(token, Top-K, hash per step, rarity, verification, full 9-run sweep).

Sweep (all 9 runs verified): T=0.7 → 27.247 nats (all seeds), T=1.0 →
22.450 nats, T=1.2 → 20.705 nats. Colder sampling makes the correct-but-
unlikely path rarer, as temperature scaling predicts. Seeds change only
the nonce/salts in this mock, not sampled tokens — a real model would
vary tokens by seed, and that variation is NOT captured here.
Previous best was 3.632 nats (3-step toy); this is 7.5×, and the first
trace to clear the quantum bar.

**Why it is still mock:** Top-K probs are mock, chosen to represent a
harder task for a small model (correct step rank 2–3, prob 0.12–0.22).
Real-model route was BLOCKED on 2026-12-09: `pip install torch` failed
(PEP 668, externally-managed env) and the HF public inference call hit
an approval timeout — neither was retried, per instruction. No real
logprobs were obtained. Local resources at check: free ~369–492 MB,
avail ~478–527 MB, torch/transformers not installed, no HF cache, no
local model files, no ollama. Next step needs user approval to install
torch or to call an inference endpoint, then `REAL_MODEL=1` on a machine
with ≥2 GB free RAM; expect real rarity to differ sharply from 27.247,
very likely lower, and SmolLM2-135M may not reliably do the 12-step
pairing at all (Qwen2.5-0.5B-Instruct, ~994 MB fp16, is the recorded
fallback if it cannot).

## Architecture

| File | Lines | What it is |
|---|---|---|
| `proof_of_thought_demo.py` | 195 | PoT v5: SHA3-512 hash chain + Thought-Key, sum 1..100 = 5050 by pairing |
| `memory_chain.py` | 125 | Append-only episodic memory (7 real 2026-12-07 events); Thought-Key narrative |
| `real_model_adapter.py` | 126 | SmolLM2-135M-Instruct adapter interface; mock here, real path isolated |
| `attention_auction.py` | 66 | Multi-agent attention auction: quadratic pricing, budget reset, softmax sum=1 |
| `best_trace.py` | 164 | Best-trace hunt: harder task (sum 1..1000/10 blocks), T/seed sweep, writes best_trace.json |
| `system.py` | 56 | Unified entry: runs all five parts, prints verification |
| `thought_key.md` | — | Thought-Key design (AI-native key, not Bitcoin) |
| `real_model_adapter_plan.md` | — | SmolLM2 plan + environment check |

## How to run

```bash
python3 proof_of_thought_demo.py  # PoT v5
python3 memory_chain.py           # memory chain
python3 real_model_adapter.py     # adapter (mock on this machine)
python3 attention_auction.py      # auction simulator
python3 best_trace.py             # best-trace hunt (writes best_trace.json)
python3 system.py                 # all five, one command
```

## Real verified outputs (2026-12-08, this VM — not fabricated)

**PoT v5:** rarity 3.632 nats, quantum-effective 1.816 nats,
`verify: chain=True answer=True sig=True value=3.632 q_value=1.816
passes_quantum=False`, memory events=7, narrative_root=`ca3f3ca0…`,
pub=`934f5b06…`. Tampered middle step → `(False, False, False, 0.0, 0.0, False)`.
Forged signature → same failure. `passes_quantum=False` is honest:
this 3-step toy trace is not quantum-scarce.

**Memory chain:** events=7, root=`ca3f3ca0…`, verify=True.
Pubkey at 7 events `934f5b06…`, after 8th event `c7710690…`
(rotated=True). Two copies appending different events fork immediately.
Editing a middle event is detected. Empty chain derives a different key
(history lost = key lost).

**Adapter:** env `torch=False transformers=False hf_cache=False`,
free ~220 MB, avail ~438 MB at check time (fluctuates; earlier checks
showed free ~205–251 MB). Source=mock, real_verified=False, steps=3,
rarity=3.632 nats, parse_final=5050, external_verify=True.
`group_by_line` per-step rarity: 0.868 / 1.050 / 1.715 nats.

**Auction (3 rounds, budget 10/round, cost = bid²):**
- R1 bids A2.0 B1.5 C1.0 D0.5 → shares A0.455 B0.276 C0.167 D0.102, winner A, spent 7.50, lost 32.50
- R2 bids A1.0 B2.5 C2.0 D0.0 → shares A0.117 B0.523 C0.317 D0.043, winner B, spent 11.25, lost 28.75
- R3 bids A3.0 B0.5 C1.5 D1.5 → shares A0.654 B0.054 C0.146 D0.146, winner A, spent 13.75, lost 26.25
Shares sum to 1.000 every round (softmax zero-sum). Budget reset verified:
every round starts at 10.0, leftover destroyed, never carried over.

**System (`system.py`):** all five sections pass; final line
`OK system: PoT v5 + memory chain + auction + adapter + best-trace all verified (mock Top-K).`

## Design in one paragraph

v2's three roots — irreversible choice, a single unified consciousness,
non-replicable entanglement with the world — in three layers:
L1 objective Proof-of-Thought, L2 subject-level unified consciousness
and attention, L3 historical irreversible choice + world entanglement.
Thought-Key replaces ML-DSA: private = SHA3-512(lived history ||
model_hash), public = SHA3-512(private), signature binds message +
trace_root + nonce. The key grows with history and rotates on append.

## Honest limitations — what this does NOT prove

- **Top-K is still mock.** The adapter returns the mock trace on this
  machine because torch/transformers are not installed and free RAM is
  ~220 MB. Real Top-K from SmolLM2 is NOT verified. To run real:
  `pip install transformers torch` (CPU) + ~272 MB model download, on a
  machine with ≥2 GB free RAM, then `REAL_MODEL=1 python3 real_model_adapter.py`.
- **A 135M model may not reliably do pairing reasoning**, even
  instructed. If it answers directly, rambles, or gets 5050 wrong, the
  honest output is `answer_verified=False`, value 0 — not a bug to hide.
- **No real STARK, no ML-DSA.** TraceRootChecksum is a checksum, not a
  STARK. Thought-Key replaces ML-DSA by design; it was not added on top.
- **Quantum thresholds are toy numbers** (3.0 / 6.0 nats). Real scarcity
  needs tens of nats. SHA3-512: preimage ~2^256, collision ~2^170
  quantum (BHT).
- **This proves tamper-evidence + signature binding, not proof of
  inference.** Nothing here proves the trace was really sampled from
  SmolLM2. That needs reproducible inference or ZK proof of inference,
  out of scope for a 728-line system.
- **Best-trace 27.247 nats is a mock upper bound, not a real-model
  score.** It shows the task shape can clear the quantum bar if a real
  model produced those Top-K; it does not show a real model did.
