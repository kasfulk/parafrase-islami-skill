# parafrase-islami

A Hermes Agent skill that rewrites Indonesian Islamic fiqh prose that reads like AI slop, in the
register of Indonesian ustadz answering a question. Arabic text, translations of quotations, and
citation locators are locked: the tooling compares them character by character and refuses to pass
a draft that changes them.

It ships two Python scripts plus the style references that calibrate them.

## What's inside

```
SKILL.md                       the skill (Indonesian): rules, procedure, pitfalls
references/korpus.md           measured style targets from 237 Indonesian pre-2024 articles
references/gaya.md             writing traits to copy, patterns to remove, rewrite table
references/contoh.md           before/after examples
scripts/cek_parafrase.py       style gate (stdlib only, offline): metrics, locked elements, copies
scripts/parafrase_murah.py     fast path: rewrites a draft paragraph by paragraph via an LLM
```

`cek_parafrase.py` is the gate. It locks the original text first, then measures each rewrite against
style bands derived from human-authored articles, checks that every Arabic run, translation, and
locator `(al-Majmu', 4: 93)` is byte-identical, and records per-paragraph passes in
`~/.hermes/parafrase/lulus-v2.txt`.

`parafrase_murah.py` drives a cheap OpenAI-compatible model to rewrite paragraph by paragraph. The
model only ever sees numbered prose paragraphs; the script puts Arabic, translations, and locators
back. Each paragraph is checked by code (rulings, negation, names, numbers, foreign terms) and then
by two model votes as a meaning witness. Anything that fails is restored to the original and
reported.

## Requirements

- Python 3.10+ (standard library only, no pip installs)
- Any OpenAI-compatible `/v1/chat/completions` endpoint for `parafrase_murah.py`
  (the gate script needs no network at all)

## Install

For Hermes Agent:

```bash
git clone https://github.com/kasfulk/parafrase-islami-skill.git \
  ~/.hermes/skills/research/parafrase-islami
```

The skill then loads by name (`parafrase-islami`). For other agents, drop SKILL.md and the two
supporting folders into the agent's skills directory, or just read `SKILL.md` and run the scripts by
hand.

## Usage

```bash
# 1. Measure a draft (also works as a self-check of the checker)
python3 scripts/cek_parafrase.py --self-check
python3 scripts/cek_parafrase.py NASKAH.md

# 2. Lock the original before editing a single sentence
python3 scripts/cek_parafrase.py --kunci NASKAH.md

# 3. Fast path: rewrite with a cheap model, gate included
PARAFRASE_URL=http://127.0.0.1:20128/v1/chat/completions \
LITELLM_API_KEY=... \
python3 scripts/parafrase_murah.py NASKAH.md

# 4. Gate only (exit 0 = pass, per-paragraph result recorded)
python3 scripts/cek_parafrase.py --gate NASKAH.md
```

Environment variables for `parafrase_murah.py`:

| Variable | Default | Meaning |
|---|---|---|
| `PARAFRASE_URL` | `http://127.0.0.1:20128/v1/chat/completions` | Chat completions endpoint |
| `PARAFRASE_MODEL` | `ai-hub/deepseek-v4.1-flash` | Model id; any OpenAI-compatible model works |
| `PARAFRASE_EFFORT` | `low` | `reasoning_effort` passed through (`low`, not `none`) |
| `PARAFRASE_DETIK` | `420` | Wall-clock budget in seconds |
| `LITELLM_API_KEY` | reads `~/.config/jev/key` | Bearer token; never stored in the repo |

## Honest limits

- The gate checks shape and locked elements, not meaning. It catches missing negations, changed
  rulings, renamed people, altered numbers, added content. It cannot tell whether a sentence still
  says the same thing in subtler ways.
- The model witness misses some real errors (8-9 of 11 on the author's error set). A draft meant for
  publication still needs a human or a stronger model to compare original and result.
- `references/gaya.md` and `references/contoh.md` cite companion files from the author's private
  `islamic-knowledge` skill (`gaya-penulisan-1.md` … `-4.md`, `writing-style/*.md`) and
  `~/research/gaya-islami/`. Those paths are not in this repo. The rules in `SKILL.md` and the tables
  in `gaya.md` stand on their own; the citations are provenance.
- Built for Indonesian fiqh drafts with Arabic quotations. Not meant for Arabic prose, academic
  writing, or text inside quotations.
- Default endpoint points at a local LiteLLM/9router proxy; point `PARAFRASE_URL` at your own.

## License

MIT. See `LICENSE`.
