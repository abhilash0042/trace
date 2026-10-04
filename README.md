# Trace — Maple Bank Collections Workbench

> **A collections workbench for evidence-backed resolution: Next Best Action, Channel Optimization, and Agent Routing.**  
> Built for the CIBC Collections Hackathon · Business Snapshot: **28 September 2026**

Submission files: [architecture diagram](docs/images/trace-architecture.png), [golden C360 contract](DATA_CONTRACT_C360.yaml), [data quality report](DATA_QUALITY_REPORT.md), [benchmark answers](benchmark_answers.csv) (BQ-001 to BQ-035, produced by the answering engine).

---

## Table of Contents
1. [System Architecture](#system-architecture)
2. [Overview & System Vision](#overview--system-vision)
3. [How to Run It](#how-to-run-it)
   - [Option A: Instant Interactive Prototype (Zero Dataset / No Heavy Install)](#option-a-instant-interactive-prototype-zero-dataset--no-heavy-install)
   - [Option B: Full Python Pipeline, Test Suite & Benchmarks](#option-b-full-python-pipeline-test-suite--benchmarks)
   - [Automated Test Execution (135/135 Python + 7/7 Node Tests Passing)](#automated-test-execution)
4. [What Changed from Your Design](#what-changed-from-your-design)
   - [Architecture Evolution: Phase 1 Proposed vs. Build Phase Implemented](#architecture-evolution)
   - [Detailed Comparison & Rationale](#detailed-comparison--rationale)
   - [Why Connected Decisioning Replaced Monolithic Portfolio Optimization](#why-connected-decisioning-replaced-monolithic-portfolio-optimization)
5. [Which AI Tools We Used and For What](#which-ai-tools-we-used-and-for-what)
   - [Tooling Breakdown & Specific Contributions](#tooling-breakdown--specific-contributions)
   - [AI Governance, Guardrails & Code Verification](#ai-governance-guardrails--code-verification)
6. [Repository Structure](#repository-structure)
7. [Core Data Contracts & Governance Guardrails](#core-data-contracts--governance-guardrails)

---

## System Architecture

![Trace End-to-End System Architecture](docs/images/trace-architecture.png)

### End-to-End Architectural Flow

The architecture diagram above illustrates the complete data lineage, governance boundaries, and decisioning flow implemented in Trace:

1. **Multi-Source Ingestion & Data Sources:**
   - Ingests across 16 core entities: `customers`, `card_accounts`, `loan_accounts`, `deposit_accounts`, `collection_cases`, `promises_history`, `contact_history`, `fees_indebts`, `risk_flags`, `transactions`, `sales_credit_history`, `external`, `bureau_history`, unstructured call/chat `transcripts`, statutory/programme `policies`, and reference data.
2. **Layer 1: Data Curation & Identity Resolution:**
   - Raw data loading with strict data quality quarantine.
   - Strict currency isolation (`past_due_cad` vs `past_due_usd`).
   - Deterministic entity matching producing reusable crosswalks (`identity_map`) and the golden Customer 360 release (`layer1-asof-2026-09-28-r2`) with temporal lineage.
3. **Customer 360 Data Features:**
   - Consolidates account & payment features, interaction & promise histories, risk & vulnerability indicators, programme eligibility features, and transcript text evidence.
4. **Layer 2: SQL + Evidence Retrieval (Governed Answering Engine):**
   - Certified DuckDB SQL templates bound to semantic metric definitions.
   - Decision-card consistency (quotes stored cards when asked about live case actions).
   - Strict refusal guardrails for uncertified, out-of-bounds, or sensitive queries.
5. **Collections Workbench (Frontend Prototype):**
   - Zero-dependency interactive web client providing queue inspection, live decision cards, plan review/overrides, agent task execution (*My Work*), Ask the Book NLQ, and outcome tracking.
6. **Layer 3: Shared Features & Text Evidence:**
   - Unified feature definitions shared between offline batch and live real-time scoring.
   - Speaker-attributed transcript and note span extraction with PII and protected-attribute masking.
   - Feeds evidence and citations to LLM explanation layers without leaking unmasked attributes.
7. **Layer 4: Connected Decisioning Engine (Replaces Monolithic Portfolio Optimization):**
   - **Step 1: Policy Gates First:** Hard statutory stop rules (3 calls in 7 days, permitted contact hours), vulnerability safeguards, and immediate disclosure handling (e.g. consumer proposal, bankruptcy, cease-and-desist).
   - **Step 2: Programme Eligibility:** Evaluates hardship programmes, settlement options, and payment restructuring constraints.
   - **Step 3: Right-Party Contact (RPC) Prediction:** Ranks optimal contact channels (phone/email) and local contact hours using leak-free out-of-time scoring.
   - **Step 4: Qualified Agent Selection:** Matches skills (e.g., bilingual), shift availability, certification requirements, and digital/no-agent branches.
   - **Step 5: Plan Assembly:** Produces a unified connected decision card (Next Best Action + Channel & Timing + Agent Assignment).
8. **Downstream Execution, Audit & Continuous Feedback:**
   - **Decision Receipt:** Immutable, versioned decision log with input feature snapshots.
   - **Human Review & Override:** Allows frontline supervisors/collectors to approve or override with mandatory reason codes.
   - **Recalculate Current State:** Triggers an immediate stage-wise rebuild upon any new interaction, payment, or customer disclosure.
   - **Transactional Actions:** Governed simulated dispatch (dialer disabled for safety).
   - **Capture & Outcome Ledger:** Tracks matured repayment, broken promise rates, and roll rates.
   - **Evaluation & Retraining Loop:** Performance monitoring, A/B testing, feature drift tracking, and model retraining feeding back to curation.

---

## Overview & System Vision

**Trace** gives a collections agent **one clear, actionable instruction**, backed by customer evidence, statutory policy, and temporal lineage. When customer circumstances change (e.g., disclosure of a consumer proposal or immediate settlement), Trace does not patch an isolated field—it **rebuilds the instruction, contact timing, and agent assignment together as a connected plan**.

The system operates across four modular layers:
- **Layer 1 (Identity & Data Curation):** Deterministic entity resolution, explicit crosswalks, currency separation (CAD vs. USD), and an immutable published Customer 360 release.
- **Layer 2 (Governed Answering Engine):** Certified SQL execution over DuckDB, semantic metric routing, strict refusal guardrails, and decision-card consistency.
- **Layer 3 (Shared Features & Text Evidence):** Unified feature definitions across batch and live scoring, speaker-attributed transcript extractions, and PII/protected-attribute masking.
- **Layer 4 (Connected Decisioning Engine):** Policy gates first, programme eligibility, right-party contact (RPC) timing prediction, qualified agent selection, human review/override receipts, and disclosure-driven stage rebuilds.
- **Collections Workbench Frontend:** Responsive, accessible, dependency-free interface providing live dossier inspection, Ask the Book, decision review/override, and financial outcome monitoring.

---

## How to Run It

### Option A: Instant Interactive Prototype (Zero Dataset / No Heavy Install)

The entire interactive frontend prototype runs out of the box with Node.js 20+ without downloading the 15+ GB dataset or installing heavy Python dependencies.

```bash
# 1. Start the prototype preview server (port 4173)
npm --prefix frontend run dev
# Alternatively: node frontend/server.mjs
```

Open your browser to: **[http://127.0.0.1:4173](http://127.0.0.1:4173)**

#### Demo Walkthrough (5-Minute Journey):
1. **Queue Inspection:** Review the queue containing synthetic cases representing core operational conditions (Alex Morgan, Jordan, Sam, Taylor).
2. **Review Decision Card:** Open Alex Morgan (`CS-2026-918993`). Inspect the three core card lines:
   - **Do this** (Next Best Action): Prior promise broke; request commitment with amount and date.
   - **Reach them** (Channel & Timing): Primary phone at 18:00 local time (attempt 2 of 3; dialer disabled).
   - **You** (Agent Assignment): Continuous ownership by qualified bilingual collector on shift.
3. **Interactive Plan Change:** Change the action from Phone to Secure Email. Notice how the channel and agent assignment immediately adapt as a unified plan (digital/no-agent branch). Return to phone.
4. **Human Review & Approval:** Approve the reviewed plan or record an override with mandatory reason code.
5. **Simulated Dispatch & Acceptance:** Transition to *My Work*, accept assignment, and record an interaction.
6. **Disclosure & Immediate Rebuild:** Simulate customer disclosing a **Consumer Proposal**. Observe how the decisioning engine triggers the policy gate:
   - Action becomes: *"Hold. Do not call. Leave the file."*
   - Reach is immediately cleared (*"No contact on this card"*).
   - Assigned to *Insolvency Queue* (*"Nobody calls this file"*).
7. **Special Scenarios:**
   - **Jordan:** Payment dispute hold.
   - **Sam:** Existing commitment hold (no-contact defaults).
   - **Taylor:** Missing legal authority (outbound outreach strictly blocked).

---

### Option B: Full Python Pipeline, Test Suite & Benchmarks

To execute the backend APIs, Layer 1/2/3/4 pipelines, and data benchmarks:

#### 1. Environment Setup
```bash
# Python 3.11 or higher recommended
python -m pip install -r requirements.txt
```

#### 2. (Optional) Fetch Hackathon Dataset
```powershell
# Downloads and unzips the 15+ GB Maple Bank dataset from Hugging Face:
.\scripts\download_maple_data.ps1
```

#### 3. Run Layer 2 Answering Benchmark & Contract Checks
```bash
# Run question-answering benchmark to generate out/benchmark_answers.csv
python scripts/run_layer2_benchmark.py

# Verify Layer 1 release pin and golden reads
python scripts/test_layer12_connect.py
```

#### 4. Run Full Python API & Live Desk
```bash
# Starts the Python backend on http://127.0.0.1:8770 serving Ask the Book & Live Decision API
python -m frontend.server
```

---

### Automated Test Execution

Both the backend and frontend suites are fully automated, validated, and passing:

```bash
# 1. Run all Python unit and integration tests (135 tests across Layers 1, 2, 3, 4)
python -m pytest layer1/tests layer2/tests layer3/tests layer4/tests

# 2. Run frontend workflow invariant tests (7 invariant tests)
npm --prefix frontend test

# 3. Run frontend syntax and module checks
npm --prefix frontend run check
```

**Results:**
- **Python:** `135 passed in ~6.3s` (Entity resolution, answer rules, DuckDB intent routing, contracts, policy gates, eligibility, reach models, decision receipts).
- **Node.js:** `7 passed in ~0.15s` (Digital routing, authority holds, approval gates, immutable reviewed choices, payment invalidation, pending financial outcomes, post-reconciliation holds).

---

## What Changed from Your Design

### Architecture Evolution

In Phase 1, we proposed an initial high-level system design. Below is the original Phase 1 proposed diagram contrasted against the implemented reality:

#### Phase 1: Initial Proposed Architecture
![Phase 1 Proposed Architecture](docs/images/phase1-proposed-architecture.png)

#### Build Phase: Implemented Architecture
![Trace Implemented System Architecture](docs/images/trace-architecture.png)

During the Build Phase, as we interrogated the 15+ GB Maple Bank dataset and confronted real-world regulatory and operational banking constraints, we systematically evolved our architecture from a theoretical monolithic optimizer into a **deterministic, policy-first connected decisioning engine**.

---

### Detailed Comparison & Rationale

| Dimension | Phase 1 Proposed Design | Build Phase Implemented Architecture | Rationale & Practical Evidence |
| :--- | :--- | :--- | :--- |
| **Optimization Strategy** | **Monolithic Joint Optimizer:** Simultaneous mathematical programming (OR-Tools MIP) solving treatment, channel, time, and agent together. | **Connected Stage-Wise Decisioning (`layer4/`):** Sequential evaluation: Policy Gates $\rightarrow$ Programme Eligibility $\rightarrow$ Contact Timing $\rightarrow$ Qualified Agent Routing. | **Regulatory Compliance Cannot Be Soft-Optimized:** In banking collections, statutory rules (e.g. consumer proposal, bankruptcy, cease-and-desist, 3-call caps) are absolute stop-conditions, not objective-function penalty terms to trade off against dollars. Connected staging ensures instant, auditable downstream rebuilds when upstream facts change. |
| **Recovery & Risk Models** | **End-to-End Predictive Models:** Deep ML predicting debt cure rates, roll rates, and personalized channel uplift. | **Observational Grounding + Targeted RPC Timing:** Rely on bank-audited risk bands for credit risk. Focus ML strictly on **Right-Party Contact (RPC) timing prediction** using historical call attempts. | **Observational Selection Bias:** Full-data Colab analysis revealed raw channel differences (Web 33.93% vs Call 43.49% break rates) shrank to 34.99% vs 40.08% after stratified matching on 32 strata. The gap is driven by customer mix, not channel causality. We rejected spurious causal claims and avoided uncalibrated uplift scores. |
| **Natural Language & SQL** | **Generative LLM Querying:** Free-form LLM translation of plain English into live SQL across the warehouse. | **Certified Answering Engine (`layer2/`):** Semantic intent classification mapped strictly to pre-certified SQL templates in DuckDB, with mandatory refusal gates. | **Hallucination Prevention & Auditability:** Regulated financial reporting cannot tolerate hallucinated metrics, unindexed table scans, or mixed currencies. Unsupported questions (e.g., customer gender, local weather) or unmasked PII requests are deterministically refused with explanations. |
| **Decision Execution** | **Transactional Outbox & Live Telephony:** Real-time telephony reservations, automated outbound dialer row insertion, and SMS gateways. | **Decision Receipts & Simulated Execution:** Versioned, immutable decision receipts (`contracts/decision_card.yaml`) with optimistic concurrency and simulated execution. | **Safety & Ethical Dialing:** Putting an automated dialer on synthetic or hackathon data creates severe regulatory hazards. Trace generates an auditable receipt with an expiration timestamp and invalidation hooks (e.g. if payment arrives post-approval). |
| **Identity Resolution** | **Graph / Splink Clustering:** Complex probabilistic graph clustering across all person attributes. | **Deterministic Corroborating Links (`layer1/identity/`):** Explicit rules requiring matching salted national ID, phone, or name+DOB corroboration; ambiguous edges enter a quarantine review queue. | **Audit Trail Integrity:** Probabilistic graph drift can merge distinct family members or co-borrowers. Explicit deterministic crosswalks preserve full lineage and allow reversible debugging. |
| **Protected Attributes** | **Assumed Complete Omission:** Complete exclusion of protected demographic attributes. | **Explicit Forbidden Plate Contract + Open Defect Tracking:** Visible card strictly forbids demographic attributes (`forbidden_visible`). Identified open defect: `vulnerability_flag` still routes to certified agents, which is documented and isolated. | **Algorithmic Fairness Transparency:** Rather than making blanket claims of neutrality, we formally codified forbidden fields in `contracts/decision_card.yaml` and documented remaining indirect interactions transparently. |

---

### Why Connected Decisioning Replaced Monolithic Portfolio Optimization

1. **Deterministic Regulatory Precedence:** A customer disclosing an active bankruptcy or consumer proposal cannot be placed on an outbound call list simply because an optimizer finds high recovery expected value. Regulatory gates must execute **first**, completely clearing contact instructions and routing the file to specialized insolvency queues.
2. **Transparent Auditability for Frontline Collectors:** When an agent looks at a decision card, they must know *exactly* why an action was recommended. Connected decisioning produces three human-readable sentences backed by cited policy sections (e.g. `POL-COLL-001 §5.2`), rather than an uninterpretable matrix weight.
3. **Reactive Rebuilds on Live Disclosures:** During a live call, if a customer discloses a hardship or makes a full payment, Trace immediately fires a stage-wise rebuild: the old approved card is invalidated, outbound contact is halted, and an internal reconciliation plan is issued.

---

## Which AI Tools We Used and For What

We utilized AI coding assistants, Large Language Models, and machine learning libraries deliberately and transparently throughout the hackathon. Every line of AI-generated code underwent strict human code review, static verification, and unit test enforcement.

```
+---------------------------------------------------------------------------------------------------+
|                                      AI TOOLING ECOSYSTEM                                         |
+------------------------------+------------------------------+-------------------------------------+
| Anthropic Claude             | Google Gemini                | Machine Learning Tools              |
| (Claude 3.5 & 3.7 Sonnet)    | (Gemini 2.5 / 3 Flash & Pro) | (scikit-learn & XGBoost)            |
| • Layer 2 DuckDB engine      | • Large-scale EDA (68M rows) | • Right-Party Contact (RPC)         |
| • Metric semantic contracts  | • Unstructured text extract  |   hour-of-day scoring               |
| • Pytest suite generation    | • Frontend UI design system  | • Out-of-time evaluation            |
| • Decision card schemas      | • Workflow state transitions | • Stratified observational matching |
+------------------------------+------------------------------+-------------------------------------+
| GitHub Copilot: Contextual code autocompletion for SQL syntax, DuckDB schemas & test fixtures      |
+---------------------------------------------------------------------------------------------------+
```

### Tooling Breakdown & Specific Contributions

#### 1. Anthropic Claude (Claude 3.5 Sonnet & Claude 3.7 Sonnet via Cursor)
- **Layer 2 Certified Answering Engine:** Formulated the semantic router (`layer2/answer.py`, `layer2/intent.py`) that classifies user questions, extracts temporal windows (`layer2/period.py`), and binds parameters to verified DuckDB SQL templates.
- **Contract & Schema Architecture:** Authored YAML contracts (`contracts/decision_card.yaml`, `contracts/feature_registry.yaml`, `contracts/metric_semantics.yaml`) enforcing strict data boundaries.
- **Test-Driven Verification:** Generated comprehensive unit test suites covering edge cases in identity resolution, boundary conditions in delinquency calculations, and policy gates.

#### 2. Google Gemini (Gemini 2.5 Flash, Gemini 3 Flash & Pro via Google Antigravity)
- **Large-Scale Dataset EDA & Profiling:** Ingested schema metadata across 31 tables (68M+ rows) to uncover data anomalies, such as currency contamination, null vs. zero DPD distinctions, and contact attempt disagreements.
- **Unstructured Text & Voice Feature Extraction (`layer3/`):** Developed regular-expression and NLP extraction logic (`layer3/text_extract.py`) to parse collector notes and transcript summaries, extracting speaker roles, timestamp spans, and masking protected topics. Profiled 2,000 voice audio files (47.38 hours) for duration and channel metadata.
- **Frontend Prototype & Visual Design System:** Created the modern, responsive, accessible collections workbench (`frontend/src/styles.css`, `frontend/src/app.js`), including CSS custom properties, keyboard navigation, high-contrast states, and reduced-motion support.

#### 3. GitHub Copilot
- **Developer Acceleration:** Provided repetitive syntax completion for DuckDB dialect constructs, table catalog definitions (`docs/TABLE_CATALOG.txt`), and synthetic model fixtures (`frontend/src/model.js`).

#### 4. Classical Machine Learning (scikit-learn & XGBoost)
- **Targeted RPC Timing Model:** Built an XGBoost classifier predicting right-party contact probability by hour of day, trained exclusively on historical outbound call features and evaluated against out-of-time test sets.
- **Observational Stratification:** Implemented propensity-score and subclassification analysis across 32 strata (`frontend/RESEARCH-NOTES.md`) to evaluate promise break rate disparities across web vs. call channels.

---

### AI Governance, Guardrails & Code Verification

To ensure compliance with banking standards and eliminate hallucinated outputs:
1. **Zero Raw LLM SQL Execution:** LLMs were never permitted to execute raw, dynamically generated SQL against customer data in production or live demo modes. All executed SQL statements are strictly mapped to certified, pre-tested query templates.
2. **Deterministic Fallbacks & Refusals:** Layer 2 contains explicit refusal logic. Prompts asking for sensitive personal attributes (gender, marital status, ethnicity) or irrelevant external data (weather) are immediately rejected with human-readable audit messages.
3. **Dual Verification Pipeline:** All code developed with AI assistance had to pass:
   - Python syntax and linting checks (`python -m py_compile`).
   - 135 automated Python tests (`pytest layer1/tests layer2/tests layer3/tests layer4/tests`).
   - 7 automated browser workflow tests (`node --test frontend/tests/*.test.mjs`).
   - ECMAScript syntax compilation (`node --check frontend/src/*.js`).

---

## Repository Structure

```
trace/
├── contracts/                         # Formal system specifications & contracts
│   ├── c360_customer.yaml             # Customer 360 gold schema contract
│   ├── decision_card.yaml             # Collector card plate & forbidden attributes
│   ├── feature_registry.yaml          # Unified feature definitions & coverage states
│   ├── metric_semantics.yaml          # Certified metric definitions & temporal scopes
│   ├── product_schemas.yaml           # Schema specifications across banking products
│   └── release.schema.json            # JSON schema for published release manifests
│
├── layer1/                            # Layer 1: Identity & Data Curation Pipeline
│   ├── identity/                      # Deterministic entity resolution & clustering
│   ├── bronze.py                      # Bronze table ingestion & row count verification
│   ├── consumer.py                    # Contract-aware parquet reader
│   ├── normalize.py                   # Data type normalization & currency isolation
│   ├── publish.py                     # Golden release publisher (as-of 2026-09-28-r2)
│   └── tests/                         # Layer 1 test suite (clustering, rules, interface)
│
├── layer2/                            # Layer 2: Governed Answering Engine
│   ├── answer.py                      # Main answering entry point with evidence routing
│   ├── connect.py                     # DuckDB database connection & table attachments
│   ├── gold.py                        # Gold customer view queries & aggregates
│   ├── intent.py                      # Question intent classification & refusal logic
│   ├── period.py                      # Temporal window extraction & validation
│   ├── semantic.py                    # Semantic metric binding
│   └── tests/                         # Layer 2 test suite (SQL rules, intent, windows)
│
├── layer3/                            # Layer 3: Shared Features & Text Extraction
│   ├── definitions.py                 # Feature definitions (delinquency, RPC history)
│   ├── text_extract.py                # Transcript & note span extraction with speaker tags
│   ├── text_score.py                  # Text feature scoring & protected-topic masks
│   ├── voice.py                       # Audio file metadata profiling & duration checks
│   └── tests/                         # Layer 3 test suite (contracts, text extraction)
│
├── layer4/                            # Layer 4: Connected Decisioning Engine
│   ├── accept.py                      # Human review, override recording & disclosures
│   ├── brief.py                       # Collector narrative brief generation
│   ├── card.py                        # Complete decision card assembly & validation
│   ├── eligibility.py                 # Hardship, dispute & programme eligibility
│   ├── load.py                        # Feature loading from published golden release
│   ├── policy.py                      # Statutory stop gates (caps, insolvencies, DNCL)
│   ├── reach.py                       # Right-party contact hour timing & channel fallback
│   ├── value.py                       # Monetary exposure & repayment reconciliation
│   └── tests/                         # Layer 4 test suite (brief, card, gates, reach)
│
├── frontend/                          # Collections Workbench Prototype
│   ├── src/
│   │   ├── app.js                     # Workbench UI (queue, dossier, review, drawer)
│   │   ├── live.js                    # Live desk engine & dynamic case inspection
│   │   ├── model.js                   # Synthetic test fixtures & workflow state machine
│   │   └── styles.css                 # Responsive, accessible visual design system
│   ├── tests/
│   │   └── workflow.test.mjs          # Automated workflow invariant tests (Node test runner)
│   ├── index.html                     # Prototype HTML5 entry point
│   ├── server.mjs                     # Zero-dependency Node preview server (port 4173)
│   ├── server.py                      # Python backend server (port 8770)
│   └── RESEARCH-NOTES.md              # Empirical findings on channel break rates & strata
│
├── docs/                              # Architecture, plans & hackathon guides
│   ├── images/                        # Architecture diagrams & schematics
│   │   ├── trace-architecture.png     # Complete end-to-end implemented architecture
│   │   └── phase1-proposed-architecture.png # Original Phase 1 proposed architecture
│   ├── DATA_SCHEMA.md                 # Detailed table dictionary & column specifications
│   ├── SOURCE_FIELD_MAP.md            # Bronze-to-Gold lineage mappings
│   ├── final-deck-copy.md             # Deck copy, demo script & judge answers
│   └── LAYER34_IMPLEMENTATION_PLAN.md # Technical implementation plan for Layers 3 & 4
│
├── fixtures/                          # Interface fixtures & contract validation JSONs
│   └── interface/                     # Gold customer, registry & observation fixtures
│
├── scripts/                           # Operational scripts & benchmark runners
│   ├── download_maple_data.ps1        # Dataset fetch script from Hugging Face
│   ├── run_layer2_benchmark.py        # Answering engine benchmark runner
│   └── test_layer12_connect.py        # Connection verification between Layer 1 and 2
│
├── requirements.txt                   # Python dependencies (DuckDB, PyArrow, etc.)
├── pyproject.toml                     # Pytest configuration & project metadata
└── README.md                          # Main project documentation (this file)
```

---

## Core Data Contracts & Governance Guardrails

1. **Currency Isolation:** CAD and USD balances are strictly isolated across all schemas (`past_due_cad` vs `past_due_usd`). Multi-currency accounts are never aggregated into a single unlabeled scalar.
2. **Delinquency Integrity:** A null Days Past Due (`max_dpd_primary_open IS NULL`) strictly signifies missing or unobserved data, never assumed to be zero.
3. **Statutory Contact Limits:** Enforces Canadian regulatory calling standards (maximum 3 outbound call attempts within any rolling 7-day window, per `POL-COLL-001 §5.2`).
4. **Immediate Cease on Insolvency:** Consumer proposals, bankruptcies, or formal cease-and-desist disclosures halt all outbound communication instantly, re-routing files to specialized queues.
5. **Forbidden Demographic Attributes:** Race, gender, citizenship, marital status, and newcomer tags are formally marked as `forbidden_visible` in `contracts/decision_card.yaml` and cannot be displayed on the collector card.
6. **Release Immutability:** Consumers require pinned release manifests (e.g. `layer1-asof-2026-09-28-r2`), rejecting incompatible schema evolutions or uncertified field additions.
