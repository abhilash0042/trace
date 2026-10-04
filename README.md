# Trace — Evidence-Backed Collections Workbench

Maple Bank collections workbench, built on the synthetic hackathon dataset. Trace gives a collector one actionable instruction backed by customer evidence and policy, while providing plain-English natural language querying over a certified Golden Customer 360 book.

- **Operating Business Date:** September 28, 2026
- **Pinned Golden Release:** `layer1-asof-2026-09-28-r2` (Status: `valid`, Gate A: `passed`)
- **Published Entities:** 1,041,604 Golden customer records across 1.84 million accounts
- **Dataset:** [nuxsh/maple-collections-hackathon](https://huggingface.co/datasets/nuxsh/maple-collections-hackathon) (~15 GB unpacked; 31 tables, 68,162,322 records)

---

## Submission Artifacts

| Deliverable | Location in Repo | Description |
|---|---|---|
| **1. Code Repository** | Private GitHub Repo | Complete 4-layer pipeline, frontend workbench, tests, and execution scripts. |
| **2. Architecture Diagram** | [`architecture_diagram.png`](architecture_diagram.png) (same file as [`image.png`](image.png)) | Final architecture: curation, golden C360, governed SQL, connected decisioning, human review, simulated dispatch. |
| **3. Data Contract** | [`DATA_CONTRACT_C360.yaml`](DATA_CONTRACT_C360.yaml) & [`contracts/DATA_CONTRACT_C360.yaml`](contracts/DATA_CONTRACT_C360.yaml) | Full golden C360 specification: owner, schema, quality rules, allowed/forbidden uses, and refresh schedule (patterned after `DC-COLL-001`). |
| **4. Data Quality Report** | [`DATA_QUALITY_REPORT.md`](DATA_QUALITY_REPORT.md) & [`docs/DATA_QUALITY_REPORT.md`](docs/DATA_QUALITY_REPORT.md) | Comprehensive audit of 32+ data quality rules, records affected, remediation strategies, and reconciliation balances. |
| **5. Benchmark Answers** | [`benchmark_answers.csv`](benchmark_answers.csv) | Engine output for BQ-001 through BQ-035. Columns match the release template. Five refusals. Answers were not edited by hand. |

---

## System Architecture

![Trace Architecture Diagram](architecture_diagram.png)

Trace is structured into four connected layers:
- **Layer 1 — Golden Customer 360:** Ingests 31 bronze tables, executes deterministic identity resolution across disparate account keys, performs single-character typo repairs, enforces currency isolation (CAD/USD), and publishes the certified 23-product analytical book.
- **Layer 2 — Natural Language Answering Engine:** Translates plain-English inquiries into registered SQL queries against the golden database, policy document citations, case-specific call transcript excerpts, or explicit refusals.
- **Layer 3 — Shared Features & Text Extraction:** Provides point-in-time feature extraction (`feature_set_v1`) and regex-based text extraction from collector notes and call transcripts (hardship disruption, disputes, channel preferences, cease requests).
- **Layer 4 — Connected Decisioning (The Card):** Composes one unified instruction for the collector: **Action (Do this)**, **Contact (Reach them)**, **Route (You)**, and **Contingencies (If this happens)**.

---

## How to Run

### 1. Prerequisites & Environment Setup

Python 3.11+ and Node.js 18+ (for frontend) are required.

```powershell
# Clone the repository
git clone https://github.com/abhilash0042/trace.git
cd trace

# Install Python dependencies
python -m pip install -r requirements.txt
```

### 2. Dataset Download

The hackathon dataset is stored locally in `maple_data/` (gitignored due to ~15 GB size):

```powershell
.\scripts\download_maple_data.ps1
```

*(Alternatively via Hugging Face CLI: `hf download nuxsh/maple-collections-hackathon --repo-type dataset --local-dir maple_data`)*

### 3. Verify Layer 1 & Golden Book Connectivity

Verify the published release manifest (`CURRENT.json` -> `layer1-asof-2026-09-28-r2`), table schemas, and person reads:

```powershell
python scripts/test_layer12_connect.py
```

### 4. Generate Benchmark Answers

Run all 35 benchmark questions through the Layer 2 answering engine to produce `benchmark_answers.csv`:

```powershell
python scripts/run_layer2_benchmark.py
```

### 5. Launch Interactive Workbench & Frontend

Trace offers two execution modes:

- **Live Desk (Backend API + Workbench):**
  ```powershell
  python -m frontend.server
  ```
  Open `http://127.0.0.1:8770/` for the Collector Workbench or `http://127.0.0.1:8770/dossier.html` for Customer Dossier view. Reads the live stored decision card and allows human accept/override.

- **Standalone Frontend Prototype (No dataset required):**
  ```powershell
  npm --prefix frontend install
  npm --prefix frontend run dev
  ```
  Open `http://127.0.0.1:4173/` for UI component exploration with synthetic mock fixtures.

### 6. Run Test Suites

Run the automated test suite across all layers:

```powershell
pytest layer1/tests layer2/tests layer3/tests layer4/tests
```

---

## What Changed from Your Design

During development, empirical discoveries in the 68M+ records and operational realities necessitated several critical architectural pivots from the initial design:

### 1. From "Joint Portfolio Optimization" to "Connected Decisioning"
- **Original Proposal:** An unconstrained combinatorial solver attempting to globally optimize actions, channels, time slots, and agent assignments simultaneously.
- **Empirical Reality:** Real-world collections is strictly governed by legal, regulatory, and policy constraints (e.g., consumer proposals, bankruptcies, cease requests, and contact caps under `POL-COLL-001`). Optimization cannot violate policy.
- **Adopted Architecture:** **Connected Decisioning**. Slots are computed in strict hierarchical order:
  $$\text{Gate} \longrightarrow \text{Action} \longrightarrow \text{Contact (Reach them)} \longrightarrow \text{Route (You)} \longrightarrow \text{Branches (If this happens)}$$
  A later stage can never undo an earlier constraint. If a customer has filed a consumer proposal or cease-contact, the Gate halts outreach immediately: Action is `Hold`, Reach them is `Empty`, and Route is `Insolvency Queue`.

### 2. Empirical Truths Discovered in Data
- **Promise Break Rate vs. Population Count:** Initial assumptions treated customer counts as promise breaks. In reality, while Quebec has 219,555 customers, exactly 4,470 Quebec residents actually had broken promises on the business date. Layer 2 SQL was hardened to prevent confusing cohort denominators.
- **Channel Performance Standardization:** Initial raw comparisons suggested Web promises were dramatically superior to Call promises (33.9% broken vs 43.5%). However, adjusting across 32 shared strata (product, DPD band, prior break count, epoch) reduced the gap to -5.09 percentage points, demonstrating that customer self-selection drives channel outcome differences.
- **Empirical Contact Timing:** Outbound contact analysis of 825,236 calls revealed peak right-party contact (RPC) occurs at **18:00 local time** (62.1% RPC rate on 17,712 September outbound calls). Trace schedules calls at this optimal hour rather than arbitrary morning slots.
- **"Missing Stays Missing":** Initial designs assumed unobserved fields could be imputed. Real data inspection revealed 207,340 accounts with null DPD and 541,604 customers with no salary history. Coercing these to 0 would falsely classify delinquent accounts as current and financially active customers as destitute. Nulls are now strictly preserved.

---

## Which AI tools were used, and for what

- **Cursor** was used to write and revise the pipeline, tests, contracts, and this report. It did not type the benchmark answers.
- **Layer 2** answers from registered SQL, a cited policy section, a named transcript, or a refusal. The model does not write SQL.
- **`sentence-transformers`** is installed for semantic routing of a question onto a registered metric. A question that does not match is refused.
- **Layer 3** extracts allowlisted spans from notes and transcripts (income disruption, dispute, resolution preference, cease). Protected-topic spans are dropped.
- **DuckDB** runs the identity repairs and the certified SQL.
- An XGBoost right-party model can be trained beside an hour-of-day table. It does not choose the action, and its AUC is not claimed here.

---

## Repository Layout

```text
trace/
├── architecture_diagram.png             # Architecture diagram (deliverable 2)
├── DATA_CONTRACT_C360.yaml             # Golden C360 Data Contract (deliverable 3)
├── DATA_QUALITY_REPORT.md              # Data Quality Report (deliverable 4)
├── benchmark_answers.csv               # 35 benchmark answers (deliverable 5)
├── README.md                           # System documentation & run guide
├── requirements.txt                    # Python environment specifications
├── contracts/                          # Machine-readable schema definitions
│   ├── DATA_CONTRACT_C360.yaml         # Customer 360 data contract
│   ├── decision_card.yaml              # Decision card schema & rules
│   └── feature_registry.yaml           # Layer 3 feature definitions
├── docs/                               # Architecture and implementation plans
│   ├── PROJECT.md                      # Problem statement & standing record
│   ├── DATA_QUALITY_REPORT.md          # Mirrored data quality audit
│   ├── architecture_diagram.png        # Mirrored architecture diagram
│   └── layer1-plan.md, layer2-plan.md  # Detailed layer designs
├── layer1/                             # Bronze ingestion & Golden C360 pipeline
├── layer2/                             # Answering engine & semantic SQL router
├── layer3/                             # Feature computation & text/voice extract
├── layer4/                             # Connected decisioning (card composer)
├── frontend/                           # Interactive workbench web application
├── scripts/                            # Benchmark runner and setup scripts
└── out/                                # Output directory (CURRENT.json pointer)
```
