# Trace

Maple Bank collections workbench. Layer 2 answers a plain-English question from certified SQL, a source document, or a refusal. Person reads use the published Layer 1 release.

## Layout

| Path | What it is |
|---|---|
| `layer2/` | Answering engine, DuckDB connection, and gold person reads |
| `frontend/templates/` | The five rooms |
| `scripts/download_maple_data.ps1` | Fetch the hackathon dataset from Hugging Face |
| `scripts/run_layer2_benchmark.py` | Write `out/benchmark_answers.csv` |
| `scripts/test_layer12_connect.py` | Check the Layer 1 pin and gold reads |
| `contracts/` | Layer 1 column contract |
| `docs/` | Layer plans and the hackathon brief |
| `maple_data/` | Local dataset. Not committed |
| `out/` | Generated release and benchmark output. Not committed |

## Setup

```powershell
python -m pip install -r requirements.txt
.\scripts\download_maple_data.ps1
```

The dataset is about 15 GB unpacked. GitHub does not store it. Source: https://huggingface.co/datasets/nuxsh/maple-collections-hackathon

```powershell
python scripts/run_layer2_benchmark.py
python scripts/test_layer12_connect.py
```
