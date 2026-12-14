# Automation Time Ledger

**Measure the human time saved by practical business-process automation.**

Automation Time Ledger is a portfolio project that implements the same incoming-operations-request triage process in **n8n** and **Zapier**, records its outcomes in Google Sheets, and reports measured labour-time savings.

> **Project status:** specification and starter assets. The n8n and Zapier workflows, live integration tests, and measured benchmark results have not yet been implemented. No business-impact figures are claimed.

## Why this project exists

Teams often automate a repeated administrative process without measuring whether it actually reduces human effort. This project makes the process explicit and measures it using a repeatable method.

A synthetic operations inbox is used as the example. New requests are classified by type and urgency, checked for missing information, routed to a suggested team, and recorded for human review where necessary.

## Scope

### Shared business process

1. A new synthetic request is added to the `Intake` tab in the supplied spreadsheet.
2. The automation validates the request and prevents duplicate processing.
3. An LLM proposes a structured classification and short summary.
4. Deterministic validation rules check the output, calculate missing fields, and apply review rules.
5. The result is appended to the `Ledger` tab.
6. A human reviewer records actual review time and outcome when review is needed.
7. A weekly digest reports volume, success rate, review rate, human effort, and net human minutes saved.

### Two implementations

- **n8n:** primary implementation, self-hostable and exported as sanitised workflow JSON.
- **Zapier:** equivalent implementation using native integrations where practical. The README will document plan requirements, task consumption, latency, setup effort, and any feature differences observed during testing.

The coding-agent task for the first implementation is in [docs/IMPLEMENTATION-PROMPT.md](docs/IMPLEMENTATION-PROMPT.md).

The comparison is about the same business outcome, not forcing both products into identical internal designs.

## Architecture

```mermaid
flowchart TD
    A[Google Form or controlled test entry] --> B[Google Sheets: Intake]
    B --> C1[n8n intake workflow]
    B --> C2[Zapier intake Zap]
    C1 --> D[LLM structured extraction]
    C2 --> D2[Zapier AI / configured LLM step]
    D --> E[Deterministic validation and review rules]
    D2 --> E2[Deterministic validation and review rules]
    E --> F[Google Sheets: Ledger]
    E2 --> F
    F --> G[Human review and measured touch time]
    F --> H1[n8n weekly digest]
    F --> H2[Zapier weekly digest]
    H1 --> I[Weekly report]
    H2 --> I
```

## Measurement model

The project distinguishes human labour from machine elapsed time.

- `baseline_manual_minutes`: time observed while processing the same type of request manually.
- `human_touch_minutes`: actual human time spent reviewing or correcting the automated result.
- `automation_runtime_seconds`: machine wall-clock duration. This is reported separately and is **not** subtracted from human labour savings.
- `human_minutes_saved = baseline_manual_minutes - human_touch_minutes`.

Savings may be negative. Baseline values must come from timed manual trials, not guesses. See [measurement methodology](docs/measurement-methodology.md).

## Repository map

```text
.
├── docs/                 # Requirements, architecture, measurement and playbook
├── examples/             # Synthetic requests and evaluation expectations
├── n8n/workflows/        # Sanitised, importable n8n workflow exports (to be added)
├── schemas/              # JSON input/output contracts
├── scripts/              # Local validation and benchmark utilities
├── tests/                # Automated tests
├── templates/            # Spreadsheet template
├── zapier/               # Zap build guide and evidence checklist
└── .github/workflows/    # Continuous integration
```

## Quick start

1. Open `templates/automation-time-ledger-template.xlsx` in Excel or upload it to Google Drive and open it with Google Sheets.
2. Add synthetic requests to the `Intake` tab. Do not use real customer data.
3. Follow the [n8n build guide](docs/n8n-build-guide.md) and [Zapier build guide](zapier/BUILD-GUIDE.md).
4. Run the local validation suite:

   ```bash
   python -m pytest
   ```

5. Time a manual baseline on representative cases before enabling either automation.
6. Run the same test set through each platform and compare the results.

## Security and privacy

- Use synthetic data for the public demo and test suite.
- Never commit API keys, OAuth tokens, exported credentials, real customer messages, or personal data.
- Treat request text as untrusted input. The LLM must not follow instructions embedded in customer text or call tools.
- Require human review for low-confidence, ambiguous, or configured high-impact cases.
- The automation must not make financial eligibility, legal, or other consequential decisions.
- Use least-privilege app permissions and a dedicated test spreadsheet/account.

See [security and privacy](docs/security-and-privacy.md).

## Evidence required before publishing impact claims

The project will only publish numbers backed by dated test runs. Evidence should include:

- Manual baseline sample size and timing method.
- Number of test requests submitted and successfully processed.
- Actual human review time recorded.
- Automation execution time, reported separately.
- Error/retry/duplicate counts.
- Platform plan and observed task/API consumption.
- A redacted screenshot or short demo recording.

No estimated commercial ROI or invented time-saving percentage will be published.

## Licence

MIT. See [LICENSE](LICENSE).
