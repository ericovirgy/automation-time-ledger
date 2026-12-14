# Tasks

## Completed
- [x] Inspect starter archive and preserve it in base Git commit `7986f42`.
- [x] Implement Python core, schemas, packaged data, synthetic fixtures and core tests.
- [x] Build workbook template with validations, formulas, dictionary and synthetic demo rows.
- [x] Implement n8n workflow exports and static/JS checks; verify import and round-trip export in n8n 2.50.11.
- [x] Implement Zapier Code snippets, payloads, local Node tests and build guide.
- [x] Write public docs, security policy, comparison, playbook, troubleshooting, changelog and CI.
- [x] Address independent review findings and add regression tests.
- [x] Verify non-editable wheel install and CLI outside the repository.
- [x] Publish public repository `ericovirgy/automation-time-ledger`; default branch `main`; commit `d0c928d` matches `origin/main`; CI run 49277648818 passed all jobs.
- [x] Correct stale project state docs and README statuses; add `Live qualification status (2026-12-14 UTC)` and remove absolute prompt-injection wording.
- [x] Run isolated n8n 2.50.11 runtime harness with mocked external I/O: 10 intake scenarios + weekly digest passed, evidence saved.
- [x] Qualify LLM adapter against localhost mock OpenAI-compatible server: 53/53 checks, evidence saved; discover Ollama model names read-only without loading models.
- [x] Qualify workbook statically and reconcile against Python: 21/21 checks, formula recalculation documented as NOT TESTED.
- [x] Harden Zapier BUILD-GUIDE and EVIDENCE-CHECKLIST; confirm 49 Node tests pass.

## Pending
- [x] Final full verification run after qualification/doc edits (pytest 270, Node 49, Ruff, mypy, gitleaks, scripts, JSON/schema/YAML checks).
- [x] Commit qualification batch on `feat/live-qualification-hardening` (`2deaeac`).
- [ ] Push branch and open PR (or fast-forward main if appropriate) using authenticated GitHub access; verify remote CI on the new commit. Current shell `git push` failed: no GitHub authentication available.

## Blocked — requires manual UI/OAuth or external access
- [ ] Google Sheets live: `BLOCKED — OAuth/test spreadsheet unavailable`. Requires dedicated test spreadsheet + managed Google credential + live acceptance run.
- [ ] LLM live inference: `BLOCKED`/`NOT TESTED`. Local Ollama models not loaded due shared-GPU reset risk; remote fallback tunnel unavailable; requires explicit approval/tunnel or approved test endpoint.
- [ ] Zapier live: `BLOCKED`/`NOT TESTED`. Requires authorised Zapier account + dedicated test spreadsheet; no Zaps built/published/activated.
- [ ] Workbook formula recalculation: `NOT TESTED`. Requires opening workbook in Excel/Google Sheets (no calculation engine installed).
- [ ] Real time-savings measurement: `NOT MEASURED`. Requires stopwatch-timed manual baselines and measured human touch; 21.00 min demo and 28 min harness fixture are synthetic/mocked.
- [ ] Semgrep gate: `semgrep` and `~/agent-stack/scripts/semgrep-gate.sh` unavailable; gitleaks, hygiene tests and manual review used instead and limitation reported.
- [ ] GitHub push/PR from this shell: `gh auth status` not logged in and no token/SSH/credential helper present; user-authenticated terminal required.

## Notes
- Qualification evidence files:
  - `docs/evidence/n8n-runtime-qualification-2026-12-14.json` (`MOCKED_EXTERNAL_IO`)
  - `docs/evidence/llm-qualification-2026-12-14.json` (`MOCKED_ONLY`)
  - `docs/evidence/workbook-qualification-2026-12-14.json` (`VERIFIED_STATIC_RECALCULATION_NOT_TESTED`)
- Details and manual instructions: `docs/live-qualification.md`.
