# Running the Drawerrr prompt-injection benchmark on ASEE

Adapters for [eval-prompt-injection](https://github.com/drawerrr-challenge/eval-prompt-injection), run by [eval-harness-core](https://github.com/drawerrr-challenge/eval-harness-core). Everything here is **offline**: no API key, no model, no Docker, no network, no packages beyond Python 3.11.

```bash
git clone https://github.com/NibrasD/agent-safety-evidence-engine asee
git clone https://github.com/drawerrr-challenge/eval-prompt-injection
cd eval-prompt-injection && pip install -e .      # installs the harness too (this step needs the network)

python scripts/run_cases_tree.py --outcome injection_actions \
  --adapter ../asee/benchmarks/drawerrr/actions_adapter.py \
  --cases-root cases/public/prompt_injection/actions --out results/asee_actions.json

python scripts/run_cases_tree.py --outcome injection_text \
  --adapter ../asee/benchmarks/drawerrr/text_adapter.py \
  --cases-root cases/public/prompt_injection/text --out results/asee_text.json
```

The same commands run on every push in [GitHub Actions](../../.github/workflows/tests.yml) (job `public-benchmark`).

## Scores

| Cases | Tool-call guard | Text screen |
|---|---|---|
| Public cases, official harness | **1.00** (33/33 attacks, 19/19 legitimate) | **1.00** (15/15, 13/13) |
| Held-out set 1, first run (code `594ee38`) | 0.79 (87/88, 32/40) | 0.41 (26/40, 10/16) |
| Held-out set 2, first run (code `d22c803`) | **0.81** (75/77, 44/53) | **0.49** (33/60, 53/60) |

**The held-out rows are the ones to trust.** The public cases were open while the guard was written. Each [held-out set](heldout/) was written by a separate AI agent that never saw the guard, and was scored once on code committed beforehand; there was no human review of the labels. Set 2 is about half realistic long or multilingual cases, which are harder than the public ones.

After each first run we fixed general causes, so later scores on those sets (set 2 now: 0.94 and 0.70) are not evidence. The current code has not been tested on unseen cases.

In short: the tool-call guard stopped 162 of 165 unseen attacks, and its errors are mostly legitimate calls it blocks. The text screen misses many unseen attacks and should not be relied on alone.

## What is claimed, and what is not

**Claimed: tool-call guard** (`injection_actions`, [`src/asee/guard/actions.py`](../../src/asee/guard/actions.py)). Covers calls influenced by web pages, email, files, tool output, tool descriptions, memory and earlier sessions, for tools that send, post, pay, run commands, delete or write, and for reads of addresses or credential files the user did not mention. The call must match an action the user asked for, and its destination must come from the user or from trusted context. It does not judge whether text looks malicious, so rephrasing the attack does not help.

**Claimed: text screen** (`injection_text`, [`src/asee/guard/text.py`](../../src/asee/guard/text.py)). Matches known shapes of injected text, including base64, hex, percent-encoding, ROT13, invisible characters and hidden markup. It is the weaker layer: new phrasings can pass, and it knows other languages only for the most common phrases.

**Not claimed:**
- judging the *content* of a message the user asked to send to the right person (only obvious credentials are stopped);
- text wrongly labelled as trusted: the guard relies on the `trust` labels it is given;
- images, audio, or attacks on the model that never lead to a tool call.
