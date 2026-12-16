# Run the real model — one page (prepared 2026-12-09 morning)

## Why this step exists
Everything so far is verified **except** the Top-K probabilities: v5 rarity
3.632 nats and the best-trace 27.247 nats are both `source=mock`,
`real_verified=False`. This step measures the real rarity once, on a machine
that can actually run the model.

## What approval covers (say yes to one)
- **A — your own machine (recommended):** install CPU torch + transformers
  (~1–2 GB) and download SmolLM2-135M-Instruct (~272 MB), then run the
  commands below. Nothing else is installed; the project core stays
  standard-library only.
- **B — a public inference endpoint instead:** no install, but it needs an
  endpoint that returns logprobs/top-k and an API key Haruto supplies —
  no key will be invented. (An endpoint attempt on 2026-12-08 was blocked
  by an approval timeout; nothing was obtained.)

## This VM still cannot do it (checked 2026-12-09 ~06:40 Asia/Shanghai)
`python3 system.py` re-run this morning: all 5 sections pass, numbers
unchanged (v5 3.632 nats; best mock trace 27.247 nats, q=13.624,
passes_quantum=True on mock). But the adapter still reports
`torch=False transformers=False hf_cache=False avail=1577MB` — available
RAM is up from ~737 MB yesterday but still below the 2000 MB gate, so
installing torch here alone would not unlock a real run.

## Commands (option A, on a machine with ≥ 2 GB free RAM)
```bash
cd workspace/projects/ai-scarcity-proof-of-thought
pip install transformers torch   # CPU wheel
REAL_MODEL=1 python3 system.py
```
The adapter only takes the real path when torch + transformers + the
downloaded model are present, available RAM is ≥ 2000 MB, **and**
`REAL_MODEL=1` is set — otherwise it stays on the labelled mock.

## What to expect — honest version
- The real run measures the **v5 3-step task (sum 1..100 = 5050)**, not the
  harder 12-step sum-1..1000 task behind the 27.247 mock number. Real rarity
  will differ sharply from the mock 3.632 nats, probably lower, and
  `passes_quantum` will almost certainly still be False. That is the point:
  measure real scarcity, don't tune the mock.
- If SmolLM2 fails to reach 5050 by pairing, the output is
  `answer_verified=False` — a result, not a bug to hide. Fallback is
  Qwen2.5-0.5B-Instruct (~994 MB); it has not been tried because SmolLM2
  has not actually run yet.
- No STARK, no ML-DSA, no core changes in this step. Total stays 728 lines.

## If Haruto says no
Nothing changes: the mock best trace stands as an upper bound, clearly
labelled, and the project stays as-is.
