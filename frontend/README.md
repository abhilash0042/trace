# Trace frontend

Responsive, dependency-free collections prototype covering next best action, channel optimization and agent routing as one complete plan. Replaces the previous `frontend/templates/` screens.

## Run without the dataset

Node.js 20 or later; no package install required:

```sh
cd frontend
npm run dev
```

Open http://127.0.0.1:4173. Set `PORT` to change the port. The server binds only to loopback. The interface is also a static site: deploy `index.html` and `src/` together, preserving paths. No build step is required. Google Fonts is optional; system fonts are the fallback.

```sh
npm test
npm run check
```

## Demo walkthrough

1. Open Alex Morgan from the queue. Review the evidence and measured aggregate patterns.
2. Change the action: the channel and handler update as one compatible plan.
3. Choose secure email to see the digital/no-agent branch, then return to phone.
4. Review the plan, acknowledge its missing evidence and approve the demo plan.
5. Simulate dispatch, open My work, accept the assignment and record an interaction.
6. Open Outcome monitor: interaction completion does not imply a matured financial outcome.
7. Return to the case and simulate verified full payment. The prior plan becomes invalid and cannot dispatch. Review a new internal reconciliation plan.
8. Explore Jordan (payment dispute), Sam (existing commitment) and Taylor (missing authority). Taylor cannot receive an outbound plan.

Search, filters, evidence drawers, pattern charts, workflow transitions, JSON receipt export and session reset work. Browser refresh resets the session. Notes remain in memory unless explicitly exported. No real communication, payment, enrolment or dataset download occurs.

## Data boundaries

- People, financial values, quotes, agent skills, time slots and capacity are explicitly **synthetic fixtures** in `src/model.js`.
- The patterns drawer separately displays measured aggregate findings from the prior full-data Colab analysis: raw and standardized promise-creation-channel break rates, with denominators, overlap and noncausal interpretation. These are not peers selected for a fixture customer. Source methodology and numbers are in `RESEARCH-NOTES.md`.
- No risk scores, personalized uplift, model quality or real-time backend connection are claimed.
- Capacity counts are illustrative constants; the browser does not implement real resource reservations. Approval and revalidation messages describe the simulation only.
- The runtime is a prototype, not production authorization or policy enforcement.

## Structure

| File | Purpose |
|---|---|
| `src/app.js` | Fixture queue, customer workspace, agent desk, monitoring, drawers and interactions |
| `src/live.js` | The same screens reading `GET /api/decision` and `GET /api/work` when the Python server is hosting the page |
| `src/model.js` | Synthetic data, compatible combinations and workflow state transitions |
| `src/styles.css` | Responsive layout, visual system, focus and reduced-motion behavior |
| `tests/workflow.test.mjs` | Workflow invariants and critical blocked/stale-plan cases |
| `server.mjs` | Dataset-free static preview server |
| `server.py` | Existing backend API host, retained with new static asset routes |

## Connecting the existing backend

The existing Python entry point (`python -m frontend.server`, port 8770) now serves the new interface at `/`, `/ask` and `/next`. Its `/api/decision` and `/api/ask` implementations remain intact. It still needs the existing Python dependencies and locally published gold release to start. This environment did not download the dataset or execute that backend against customer data.

`npm run dev` stays in fixture mode and never calls the API. `python -m frontend.server` serves this same page and `src/live.js` takes over: the queue is `GET /api/work`, the open case is `GET /api/decision`, and accept, override, and outcome post back to the stored card. The fixture planner (`createPlan` / `changePlan`) does not run in that mode. An override with an empty reason leaves the card unchanged.

The patterns drawer stays the measured aggregate from `RESEARCH-NOTES.md`. It does not print one file's reach rate.

## Verification

Seven automated workflow tests cover digital routing, evidence holds, approval gates, immutable approved choices, payment invalidation, pending financial outcomes and preservation of contact holds after reconciliation. JavaScript and Python syntax checked. Manual Chrome walkthrough verified queue → review → approval → dispatch → agent acceptance → outcome → invalidation → recomputation, plus desktop and 390px mobile layout. The backend's data-dependent startup and API execution were not run.
