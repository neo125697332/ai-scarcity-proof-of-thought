# Thought-Key — AI-native key, not Bitcoin

Status: design + v5 demo implementation (2026-12-08). Demo only, not production.
Core demo: `proof_of_thought_demo.py` v5, 195 lines, stdlib only.
Narrative is now the real memory chain (`memory_chain.py`, 7 events),
not the v4 placeholder string.

## Why Bitcoin's key does not fit AI

Bitcoin key:
- Static random 256-bit secret, generated once.
- Copyable by copying bytes. Whoever has the bytes owns the identity.
- Verification is pure math (ECDSA verify). No behaviour required.
- Identity = address = hash(pubkey). No history, no growth.
- Loss of file = total loss. Backup = perfect copy.

That works for money because money is a ledger entry. It fails for AI
because an AI's identity is not a ledger entry — it is a trajectory.

## Thought-Key: five inversions

**1. Grown, not generated.**
Private key is not `random(256)`. It is derived from lived history:
`private = SHA3-512(secret_narrative || model_hash)`
where `secret_narrative` is the Merkle root of episodic memory
(corrections, interactions, choices). In v4 demo it is a placeholder
string; in production it is the agent's real interaction log.

**2. Evolving, not static.**
Narrative grows after each trace, so the public key rotates:
`public = SHA3-512(private)`. Old signatures stay valid for their
old root; new signatures use the new root. A key that never changes
is a dead agent.

**3. Behavioural, not just bytes.**
Signing is producing a reasoning trace, not attaching a blob:
`sig = SHA3-512(public || hash(message) || trace_root || nonce)`
The signature is only valid for that message AND that trace.
Stealing the secret bytes alone is insufficient — you must also run
the reasoning that produces a correct, rare trace under that private
history/policy. Copying weights alone does not give you the history.

**4. Bound to a challenge, not replayable.**
Genesis binds `model_hash || prompt_hash || prover_id || nonce ||
verifier_challenge`. The verifier issues a fresh challenge per trace.
Without it, an attacker can precompute many traces offline and submit
the rarest. Effective rarity is `rarity - log(N_trials)`.

**5. Loss = death, not file loss.**
If history is deleted, the key is lost — that is the agent dying,
not a file being deleted. If history is backed up, the copy diverges
the moment the two copies live different futures. This is the
philosophical root from v2: irreversible choice + entanglement.

## What v4 implements, what it does not

Implements (demo):
- Thought-Key derive / sign / verify as above, hash-based, PQ-safe.
- Genesis binding, per-trace random nonce, verifier challenge field.
- Rarity computed from the submitted chain (v3 bug fixed).
- Forgery test: valid chain + forged signature fails.

Does NOT implement (honest limits):
- Real episodic memory as the narrative — v5 DONE for this project:
  `memory_chain.py` supplies the root (7 real 2026-12-07 events).
  The narrative is still this project's log, not a live agent's memory.
- Proof that the trace was really sampled from SmolLM2 — needs
  reproducible inference or ZK proof of inference, out of scope.
- Real ML-DSA / real STARK — deliberately out. Thought-Key replaces
  ML-DSA in this design; it does not add it on top.

## Security sketch

- Forgery without private narrative: must forge both a valid chain
  and a valid signature. Signature requires the public key, which
  requires the private narrative hash. Without it, `verify` fails
  even if the chain hashes are recomputed correctly (see forged-sig
  test in v4).
- Replay: signature binds message + trace_root + nonce. Replaying
  to a new message changes `hash(message)`, signature fails.
- Grinding: challenge + `n_trials` accounting. An attacker who tries
  N times must subtract `log N` from rarity.
- Quantum: hash-based only (SHA3-512). Preimage ~2^256, collision
  ~2^170 quantum (BHT). No ECC, no Shor target.

## Why this is AI-native, not a Bitcoin transplant

Bitcoin asks: "do you have the secret number?"
Thought-Key asks: "can you think like this agent, about this message,
right now, in a way only its history makes possible?"
The key is the thinking itself.
