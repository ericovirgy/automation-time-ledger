# Platform comparison: n8n vs Zapier

This comparison uses the same business process, contract, synthetic request set and measurement rules in both platforms. It separates what was locally verified from what requires a live account. No setup times, latency, prices, task allowances or benchmarks are invented; unmeasured items are marked `NOT MEASURED`.

Official sources were consulted on **2026-12-14** (see the source list at the end of this page and the detailed notes in `n8n/workflows/README.md` and `zapier/BUILD-GUIDE.md`). Plan features and prices change; verify them in the active account before building. Runtime qualification details and evidence are in `docs/live-qualification.md`.

## Status of each implementation

| Item | n8n | Zapier |
|---|---|---|
| Implementation artefacts | `request-intake.json`, `weekly-digest.json`, README/build guide | Code by Zapier snippets, synthetic payloads, local Node tests, build guide |
| Local tests | Python static workflow tests; extracted Code-node JS executed in Node; isolated runtime harness 10 intake + weekly PASS with mocked external I/O | 49 local Node tests running the actual snippets |
| Import / build in platform | **VERIFIED import + round-trip export** in n8n 2.50.11 temporary instance on 2026-12-14 | **NOT TESTED** — no authorised Zapier account |
| Controlled runtime | **VERIFIED (`MOCKED_EXTERNAL_IO`)** in isolated n8n 2.50.11 on 2026-12-14; external Google Sheets/LLM mocked | **NOT TESTED** — no account/connections |
| Live external execution with Google Sheets/LLM | **BLOCKED / NOT TESTED** — OAuth/test spreadsheet and approved live LLM endpoint unavailable | **BLOCKED / NOT TESTED** — no authorised account |
| Published/active automations | Production exports are `active: false`; only temporary isolated harness copies executed | None; no Zap claimed active or published |
| Task/credit consumption | Platform execution not measured; self-hosted execution has no Zapier task model | **NOT MEASURED** — no account run; official counting rules documented |
| Observed latency | **NOT MEASURED** | **NOT MEASURED** |
| Setup time | **NOT MEASURED** | **NOT MEASURED** |
| Cost | **NOT MEASURED** — hosting cost depends on deployment; no per-task fee for self-hosted n8n | **NOT MEASURED** — pricing/plan varies; no price claimed |

## Qualitative comparison

| Dimension | n8n | Zapier |
|---|---|---|
| Ease of configuration | Visual builder plus Code nodes and self-hosting setup. Import is a single CLI/UI operation; credentials/IDs must be rebound. | Visual Classic Zap builder; no infrastructure to host, but branching and steps are configured manually and UI labels vary by plan. Code steps require runtime/plan verification. |
| Flexibility | High: arbitrary Code nodes, HTTP requests, explicit error outputs, self-hosted data path, versioned workflow JSON. | Good within supported apps/steps; advanced branching (Paths), Webhooks, AI steps and export availability depend on plan. |
| Maintenance | You own upgrades, backups, node version compatibility and hosting. Workflow JSON is reviewable in Git. | Vendor manages infrastructure; Zap changes/export/import and plan changes affect portability. Code snippets are stored as repository files for review. |
| Execution model / consumption | Self-hosted execution count is not Zapier task-based; infrastructure/resources determine capacity. An n8n Cloud plan would have its own limits (not evaluated). | Only successful actions consume tasks (per official docs); Code, AI tiers and search/update steps have product-specific rules. Actual test consumption is NOT MEASURED. |
| Latency | **NOT MEASURED**; includes trigger polling/queue, HTTP LLM call, retries and Sheets writes. Workflow timer is partial and excludes trigger/write. | **NOT MEASURED**; schedule triggers are not guaranteed at the exact minute and use the account timezone per official docs. |
| Error handling | Explicit error output from HTTP Request, bounded retries (`maxTries: 3`), review/failure branches, Run_Log events. Isolated n8n runtime with mocked external I/O exercised error paths: HTTP 500 produced 3 real attempts and `retry_count=2`; internal retries that later succeed are not counted. Live external error paths not exercised. | Filters/Paths and Code steps can route failures; LLM action errors appear in Zap history. Error-handling/autoreplay availability depends on plan and must be configured. No automatic retries configured in the public guide. Live Zapier blocked/not tested. |
| Hosting / data location | Self-hosted option gives control over host and database; requires operational care. | Vendor-hosted SaaS. |
| AI integration | Provider-neutral HTTP Request to any tested OpenAI-compatible endpoint; no tools/functions exposed. | AI by Zapier (providers/tiers depend on plan; Free cannot publish an AI step) or Webhooks by Zapier to an OpenAI-compatible endpoint. Keys must stay out of Git/screenshots. |
| Google Sheets | Native Google Sheets Trigger and Google Sheets nodes with RAW/ignore-extra mapping. | Native Google Sheets trigger, Lookup and Get Many/Create Row actions; permissions and row caps documented by Zapier. |
| Reproducibility | Workflow JSON imports into compatible n8n (import verified); isolated mocked-IO runtime harness reproducible with `scripts/qualify_n8n_runtime.py`; exact node typeVersions and limitations documented. | Snippets and payload tests run locally; full Zap export is plan/account-dependent and not assumed. |
| Notifications | Optional email node shipped disabled/no credentials. | Initial guide deliberately omits email; notifications off by default. |
| Idempotency/concurrency | Check-then-write against Ledger; non-transactional race documented. | Same check-then-write race between Lookup and Create Row; documented. |
| Measurement parity | Same enums, rules, Ledger mapping, UTC ISO week window, `data_origin` filtering and reconciliation identities. | Same contract replicated in JS; parity covered by Node tests and shared payload expectations. Python preserves timestamps to microseconds while JS Date normalization is millisecond precision; timestamp separator/uppercase-Z rules match. |
| Spreadsheet formula safety | Google Sheets append uses RAW cell format. | Parse snippet neutralizes formula-like summary prefixes (`=`, `+`, `-`, `@`, tab/CR) before Sheets mapping; build guide warns not to bypass it. |

## Same synthetic test set

Both implementations consume the same contract and synthetic fixtures:

- valid request (`request-valid.json` / `examples/requests.jsonl`, id `demo-001` pattern);
- duplicate `request_id`;
- prompt-injection text;
- invalid incoming request;
- valid proposal, low-confidence proposal, invalid-enum/malformed proposal;
- weekly ledger/run-log fixtures with eligible/excluded timing rows, duplicate event, failure/retry cases and negative/zero savings.

The Python package and Node tests exercise these paths offline. n8n import is verified; neither platform has live Google Sheets/LLM execution evidence in this environment.

## Plan limitations to verify before building Zapier

- **Code by Zapier:** docs list Node.js 22 and plan-dependent runtime (Free 1 s standard, no extended runtime; paid plans longer). Snippet runtimes in Zapier are `NOT MEASURED`. Confirm the account plan can run each Code step.
- **Filters:** official page has conflicting wording (all-plan badge vs paid prerequisite). Verify on the account.
- **Paths:** up to 10 branches per group, 3 nested levels, 100 Classic Zap steps. If unavailable, use the three-Zap Filter-only fallback documented in `zapier/BUILD-GUIDE.md`.
- **AI by Zapier:** Free cannot publish a Zap with this step; model tiers multiply task usage (Standard 1x, Advanced 3x, Premium 5x, BYOK 1x as documented). No AI step was tested.
- **Webhooks by Zapier:** custom headers are stored in the Zap step, not a managed OAuth connection; consider AI BYOK/private app if that conflicts with policy.
- **Google Sheets:** Lookup/Get Many row caps apply (up to 500 lookup/1,500 Get Many rows per official docs); whole-tab reads in the guide are for synthetic volumes.
- **Export/import:** official page title mentions Team/Enterprise while the availability badge lists more plans and the page says import is unavailable in a free trial. Do not assume export capability; confirm on the account.
- **Zapier Forms:** not used; official Help Center lists Forms as shutting down. Use Google Forms or controlled test entry to the `Intake` tab.

## Official sources (consulted 2026-12-14)

n8n:

- <https://docs.n8n.io/build/manage-workflows/export-and-import/>
- <https://docs.n8n.io/integrations/builtin/core-nodes/n8n-nodes-base.code/>
- <https://docs.n8n.io/integrations/builtin/core-nodes/n8n-nodes-base.httprequest/>
- <https://docs.n8n.io/build/flow-logic/handle-errors-gracefully/>
- <https://docs.n8n.io/build/manage-workflows/configure-workflow-settings/>
- npm metadata: `n8n@2.50.11`, `n8n-nodes-base@3.5.7` (node typeVersions inspected in the official tarball).
- Local import command output from n8n 2.50.11 on 2026-12-14 (see `n8n/workflows/README.md`).

Zapier Help Center (page update dates as displayed on 2026-12-14):

- Code by Zapier: <https://help.zapier.com/hc/en-us/articles/8496310939021-Use-JavaScript-code-in-Classic-Zaps> (1 Dec 2026)
- Code usage/task measurement: <https://help.zapier.com/hc/en-us/articles/45885581698573-How-is-Code-by-Zapier-usage-measured> (10 Dec 2026)
- Filters: <https://help.zapier.com/hc/en-us/articles/8496276332557-Add-conditions-to-Classic-Zaps-with-filters> (1 Dec 2026)
- Paths: <https://help.zapier.com/hc/en-us/articles/8496288555917-Add-branching-logic-to-Classic-Zaps-with-Paths> (1 Dec 2026)
- Webhooks: <https://help.zapier.com/hc/en-us/articles/8496326446989-Send-webhooks-in-Classic-Zaps> (1 Dec 2026)
- AI by Zapier: <https://help.zapier.com/hc/en-us/articles/8496342944013-Use-AI-by-Zapier-to-analyze-and-return-data> (28 Oct 2026)
- Google Sheets: <https://help.zapier.com/hc/en-us/articles/8495994922509-How-to-get-started-with-Google-Sheets-on-Zapier> (11 Dec 2026)
- Google Sheets lookup/update: <https://help.zapier.com/hc/en-us/articles/8495978803213-Find-and-update-spreadsheet-rows-in-Google-Sheets-on-Zapier> (31 Mar 2026)
- Schedule: <https://help.zapier.com/hc/en-us/articles/8496288648461-Schedule-Classic-Zaps-to-run-at-specific-intervals> (1 Dec 2026)
- Task usage: <https://help.zapier.com/hc/en-us/articles/8496196837261-How-is-task-usage-measured-in-Zapier> (10 Dec 2026)
- Export/import of Classic Zaps: <https://help.zapier.com/hc/en-us/articles/8496308481933-Import-and-export-Classic-Zaps-in-your-Team-or-Enterprise-account> (8 Dec 2026)
