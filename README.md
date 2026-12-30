# BosnianBench v3.0

[![Dataset on Hugging Face](https://img.shields.io/badge/🤗%20dataset-BH--Language--AI/bosnianbench-yellow)](https://huggingface.co/datasets/BH-Language-AI/bosnianbench)
[![License: CC BY-SA 4.0](https://img.shields.io/badge/License-CC%20BY--SA%204.0-lightgrey.svg)](LICENSE)

**BosnianBench** is a public LLM evaluation benchmark for Bosnian: **2,704 public items** in six tasks
and **250 sealed (private) items** with a cryptographic commitment. Scoring is deterministic Python
(`score.py`, stdlib only), with per-task accuracy, 95% bootstrap CI, and above-chance scores.

**Article:** [https://dev.to/renatoschustdot/bosnianbench-v30-a-public-bosnian-llm-benchmark-with-an-explicit-contamination-account-2afm](https://dev.to/renatoschustdot/bosnianbench-v30-a-public-bosnian-llm-benchmark-with-an-explicit-contamination-account-2afm) · **Paper:** [`BosnianBench_v3.0.pdf`](BosnianBench_v3.0.pdf) · source [`PAPER.md`](PAPER.md) · **Zenodo DOI:** [10.5281/zenodo.25799666](https://doi.org/10.5281/zenodo.25799666) ·
Hugging Face dataset: [BH-Language-AI/bosnianbench](https://huggingface.co/datasets/BH-Language-AI/bosnianbench)

## Tasks (2,704 public items)

| task | n | kind | source | chance |
|---|---:|---|---|---:|
| `tool_call` | 300 | synthetic | 24 tools, exact match (name + args) | 0% |
| `classification` | 500 | synthetic | 4 intent classes | 25% |
| `ijekavica` | 400 | natural | ekavica → ijekavica (public Court of BiH PDFs) | 0% |
| `reading` | 600 | natural | cloze; **withdrawn from v3.0 scoring** (items found broken) | 0% |
| `topic_sib200` | 204 | adapted | Davlan/sib200 `bos_Latn`, 7 classes | 14.3% |
| `diacritics` | 700 | natural | restore č/ć/ž/š/đ | 0% |

Sealed: 250 items (100 diacritics, 100 ijekavica, 50 reading), AES-256-CBC/PBKDF2; only the commitment
(`SEALED_COMMITMENT.json`) is public. Submit predictions to have them scored by the maintainer.

## Quickstart

```bash
# download data (same files are in data/ in this repository)
python3 score.py --pred predictions/bs-sft-375m-v4.jsonl --data data
python3 validate.py --pred predictions/bs-sft-375m-v4.jsonl --data data
```

Prediction format: `{"id": "tc_000", "prediction": "..."}` (one JSON line per item, all 2,704 ids).
`results.json` contains the published baseline table; `predictions/` contains per-item outputs for the
four public baselines. **Do not cite `reading` scores from v3.0** — that task is withdrawn pending v3.1.

## Repository layout

- `BosnianBench_v3.0.pdf` / `PAPER.md` — technical report (methodology, contamination account, limits)
- `data/` — six public JSONL task files (2,704 items)
- `score.py`, `validate.py` — deterministic scorer and submission validator (MIT)
- `results.json`, `predictions/` — baseline results and per-item predictions
- `MANIFEST.json`, `SEALED_COMMITMENT.json`, `sealed.enc` — hashes, sealed commitment, encrypted sealed set
- `DATASET_CARD.md` — Hugging Face dataset card (same content as HF README)
- `BOSNIANBENCH_METHODOLOGY.md` — original methodology source (v3.0)

## Contamination account

8-gram filter against a 1.0 GB word-stream of our training corpus: 17/863 ijekavica candidates and
4/442 reading candidates removed (21 items). This is a lower bound — it does not cover third-party
training corpora; hence the sealed split.

## Licenses

- Data items: **CC BY-SA 4.0** (see `LICENSE`); `topic_sib200` from Davlan/sib200 (CC BY 4.0).
- `score.py`, `validate.py`: **MIT**.
- This technical report: **CC BY 4.0**.

## Citation

```bibtex
@misc{bosnianbench2026,
  title  = {BosnianBench: a Bosnian benchmark with per-task baselines and an explicit contamination account},
  author = {GAMA / BH-Language-AI},
  year   = {2026},
  note   = {v3.0, 2,704 public items + 250 sealed},
  url    = {https://huggingface.co/datasets/BH-Language-AI/bosnianbench},
  doi    = {10.5281/zenodo.25799666}
}
```
