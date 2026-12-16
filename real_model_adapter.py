#!/usr/bin/env python3
"""
Real-model adapter — SmolLM2-135M-Instruct (v5, 125 lines).
Only this file imports transformers/torch, and only inside generate_trace_real().
On this VM torch is NOT installed and free RAM is ~250 MB, so generate_trace()
falls back to a deterministic MOCK adapter with the exact same shape:
list[(token, topk)], topk = list[(token, prob)].
MOCK IS NOT REAL: real Top-K is NOT verified here. Do NOT claim otherwise.
To run real: pip install transformers torch (CPU) + download ~272 MB model,
then set REAL_MODEL=1 on a machine with >=2 GB free RAM.
Real path (when enabled): AutoModelForCausalLM, output_scores=True,
temperature 0.7, fixed seed 42, NOT greedy. Tokens grouped by line for
display; rarity is summed per token, not per line (see group_by_line).
External verification: parse final number from output, check == 5050.
"""
import hashlib, math, os, importlib.util

MODEL_ID = "HuggingFaceTB/SmolLM2-135M-Instruct"
PROMPT = "Solve sum 1..100 by pairing, one step per line, end with 5050."
TEMPERATURE, SEED = 0.7, 42

MOCK_TRACE = [
    ("pair(1,100)=101", [("pair(1,100)=101", 0.42), ("sum=100", 0.31), ("1+100=100", 0.27)]),
    ("50_pairs", [("50_pairs", 0.35), ("100_pairs", 0.40), ("49_pairs", 0.25)]),
    ("50*101=5050", [("50*101=5050", 0.18), ("50*101=5000", 0.55), ("50*100=5000", 0.27)]),
]

def _mem_mb():
    try:
        d = dict(l.split(":") for l in open("/proc/meminfo").read().splitlines() if ":" in l)
        return int(d["MemFree"].split()[0]) // 1024, int(d["MemAvailable"].split()[0]) // 1024
    except Exception:
        return -1, -1

def check_environment() -> dict:
    free_mb, avail_mb = _mem_mb()
    torch_ok = importlib.util.find_spec("torch") is not None
    tf_ok = importlib.util.find_spec("transformers") is not None
    hf = os.path.exists(os.path.expanduser("~/.cache/huggingface"))
    can_real = torch_ok and tf_ok and hf and avail_mb >= 2000
    reason = ("ok" if can_real else
              f"torch={torch_ok} transformers={tf_ok} hf_cache={hf} avail={avail_mb}MB (<2000MB)")
    return {"torch": torch_ok, "transformers": tf_ok, "hf_cache": hf,
            "free_mb": free_mb, "avail_mb": avail_mb, "can_run_real": can_real, "reason": reason}

def generate_trace_mock():
    return list(MOCK_TRACE), {"source": "mock", "model": MODEL_ID + " (mock)",
                              "real_verified": False,
                              "note": "torch not installed / RAM too low here; Top-K are mock"}

def generate_trace_real(prompt: str = PROMPT):
    """Real SmolLM2 path. Only called when check_environment()['can_run_real'].
    Imports are inside so this module imports cleanly without torch."""
    import torch
    from transformers import AutoModelForCausalLM, AutoTokenizer
    torch.manual_seed(SEED)
    tok = AutoTokenizer.from_pretrained(MODEL_ID)
    model = AutoModelForCausalLM.from_pretrained(
        MODEL_ID, torch_dtype=torch.bfloat16, device_map="cpu")
    ids = tok(prompt, return_tensors="pt")
    out = model.generate(**ids, max_new_tokens=120, do_sample=True,
                         temperature=TEMPERATURE, output_scores=True,
                         return_dict_in_generate=True, pad_token_id=tok.eos_token_id)
    gen = out.sequences[0][ids["input_ids"].shape[1]:]
    trace, text_parts = [], []
    for i, tid in enumerate(gen.tolist()):
        scores = out.scores[i][0]
        probs = torch.softmax(scores.float(), dim=-1)
        topv, topi = torch.topk(probs, 3)
        topk = [(tok.decode([int(j)]), float(v)) for v, j in zip(topv, topi)]
        tok_text = tok.decode([tid])
        text_parts.append(tok_text)
        trace.append((tok_text, topk))
    return trace, {"source": "real", "model": MODEL_ID, "real_verified": True,
                   "text": "".join(text_parts), "note": "real Top-K from output_scores"}

def group_by_line(token_trace):
    """Group token-level trace into lines for display. Rarity stays per-token:
    line_rarity = sum(-log p(chosen token)) over tokens in that line.
    Mock steps have no newlines, so each step is its own line."""
    if not any("\n" in tok for tok, _ in token_trace):
        return [(tok, round(-math.log(dict(t).get(tok, 1e-9)), 3)) for tok, t in token_trace]
    lines, cur_text, cur_r = [], "", 0.0
    for tok, topk in token_trace:
        cur_text += tok
        cur_r += -math.log(dict(topk).get(tok, 1e-9))
        if "\n" in tok:
            lines.append((cur_text.strip(), round(cur_r, 3))); cur_text, cur_r = "", 0.0
    if cur_text.strip():
        lines.append((cur_text.strip(), round(cur_r, 3)))
    return lines

def parse_final_number(text: str):
    import re
    nums = re.findall(r"\d+", text)
    return int(nums[-1]) if nums else None

def verify_external(text: str) -> bool:
    return parse_final_number(text) == 5050 and sum(range(1, 101)) == 5050

def generate_trace():
    env = check_environment()
    if env["can_run_real"] and os.environ.get("REAL_MODEL") == "1":
        trace, info = generate_trace_real()
    else:
        trace, info = generate_trace_mock()
    info["env"] = env
    return trace, info

if __name__ == "__main__":
    env = check_environment()
    print(f"env: torch={env['torch']} transformers={env['transformers']} "
          f"hf_cache={env['hf_cache']} free={env['free_mb']}MB avail={env['avail_mb']}MB "
          f"can_run_real={env['can_run_real']} ({env['reason']})")
    trace, info = generate_trace()
    print(f"source={info['source']} model={info['model']} real_verified={info['real_verified']}")
    rarity = -sum(math.log(dict(t)[tok]) for tok, t in trace)
    print(f"steps={len(trace)} rarity={rarity:.3f} nats")
    for tok, topk in trace:
        print(f"  {tok:<18} topk={topk}")
    text = " ".join(t for t, _ in trace)
    print(f"parse_final={parse_final_number(text)} external_verify={verify_external(text)}")
    print(f"group_by_line={group_by_line(trace)}")
    assert len(trace) == 3 and all(len(t) == 3 for _, t in trace)
    assert info["source"] == "mock" and not info["real_verified"]
    print("OK adapter: mock shape matches PoT interface; real path isolated, not run here.")
