# Real-model adapter — plan (prepared 2026-12-07, BUILT 2026-12-08 as mock)

Status: built as `real_model_adapter.py` (126 lines). Mock on this VM:
torch/transformers NOT installed, no HF cache, free RAM ~220 MB at
check time — real path not run, no model downloaded, no pip install.
Core is now `proof_of_thought_demo.py` v5 (195 lines), not v2's 98.

Update 2026-12-07 (v4): core was upgraded to 184 lines per cryptographer
review, and ML-DSA is now REPLACED by Thought-Key (see `thought_key.md`)
— AI-native key, not a Bitcoin transplant. The adapter plan below is
otherwise unchanged; the adapter must return token IDs + quantized
logprobs in the v4 length-prefixed format, and must include the
verifier challenge in genesis.

## The decision Haruto was asked in the side chat (2026-12-07 07:27 UTC)
"要不要下一步就只做'接真实模型'那 120 行，其他的先不动？"
This plan makes that yes/no concrete, with a smaller model than the 0.5–2 GB quoted in chat.

## Recommended model: SmolLM2-135M-Instruct
- `HuggingFaceTB/SmolLM2-135M-Instruct`, 135M params, ~272 MB safetensors, Apache 2.0, 8k context.
- Why it, not the base model: the Instruct version follows a "solve by pairing" instruction; the base model is raw next-token prediction and will wander.
- Why it, not Qwen2.5-0.5B-Instruct: Qwen is 494M params, ~994 MB in fp16 — nearly 4× the download for a toy demo whose point is the chain, not reasoning quality. Qwen is the fallback if SmolLM2 cannot produce the pairing steps at all.
- Why not GPT-2: 124–137M params, similar size, but its Hub repo ships ~5.6 GB across many formats; SmolLM2 ships one safetensors file.

## Environment check (2026-12-07, this VM)
- `transformers` NOT installed, `torch` NOT installed, no Hugging Face cache.
- Disk: 149 GB free — download is fine. RAM: 8 GB total, only ~0.5 GB free at check — running even a 135M model here needs care (CPU torch, bf16/fp32, short generation) and may not be the right machine.
- Honest correction to the chat estimate: the code is ~120 lines / 2–3 h, but setup is the real cost — `pip install transformers torch` (CPU wheel, ~1–2 GB) + 272 MB download + first-run load. Recommend building/running it on Haruto's own machine, or accepting a slow CPU run here.

## Design: one new file, core untouched
New file `real_model_adapter.py`, target ~110–130 lines, all heavy imports inside it:
1. Load tokenizer + `AutoModelForCausalLM` (SmolLM2-135M-Instruct, `torch_dtype=bfloat16` on CPU, or float32 if bf16 is unavailable).
2. Prompt (few-shot, short): ask for the sum 1..100 by pairing, one step per line, ending with the number 5050. Keep the prompt fixed so runs are comparable.
3. Generate with `output_scores=True, return_dict_in_generate=True`, sampling at a fixed temperature/seed (e.g. temperature 0.7, seed fixed) — NOT greedy, because greedy top-1 probability ~1 would make rarity ~0 and prove nothing.
4. For each generated token: `softmax(logits)` → top-3 `(token_text, prob)` pairs. Return exactly the shape the demo already expects: `list[(token, topk)]`, so `commit_pq` / `verify` / `HashBasedProof` are reused unchanged.
5. Grouping decision (open, to confirm at build time): treat each generated *line* as one trace step (tokens inside a line are hashed as one step), not each subword token — otherwise a 3-step demo becomes a 30-token chain and rarity is no longer comparable to the mock 3.632 nats.
6. Verification stays external, as now: parse the final number from the output and check `sum(range(1,101)) == 5050`; if the model fails to reach 5050, `answer_verified=False` and value is 0 — that is a result, not a bug to hide.

## Size budget (Haruto's constraint: don't let the project get庞大)
- Core: 98 lines, unchanged, stdlib only.
- Adapter: ~120 lines in its own file, `transformers` + `torch` only there.
- Total project: still < 250 lines of code. ML-DSA and real STARK stay out, as decided in chat.

## Risks to state plainly
- A 135M model may not reliably do pairing reasoning, even instructed — it may answer directly, ramble, or get 5050 wrong. Then the honest output is "real-model trace failed verification", and the fix is a better prompt or the Qwen 0.5B fallback, not fudging the probabilities.
- Real top-k probabilities will differ sharply from the mock ones, so rarity will NOT be 3.632 nats — expect it to move, probably down, and `passes_quantum` will almost certainly still be False. That is the point of the step: measure real scarcity, not mock scarcity.
- Token text from a real tokenizer includes subwords/whitespace; the hash payload must use the decoded token strings exactly as returned, or verify/recompute will diverge.

## If Haruto says yes, the build order is
1. `pip install transformers torch` (CPU) + download SmolLM2-135M-Instruct (~272 MB).
2. Write `real_model_adapter.py` (~120 lines) to the interface above.
3. Run it, print real rarity / quantum-effective rarity / verify result next to the mock 3.632 / 1.816, and record whether the model reached 5050 by pairing.
4. Stop there — no ML-DSA, no STARK, no core changes.
