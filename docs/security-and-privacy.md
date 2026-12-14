# Security and privacy controls

## Demo data

Use only synthetic requests in the public repository and demonstration. Never copy real customer emails, names, phone numbers, addresses, financial details, identifiers or documents into test fixtures, logs, screenshots or LLM prompts.

## Credentials

- Store credentials in n8n's credential store or Zapier's managed connections.
- Keep local environment variables in `.env`, which is ignored by Git.
- Never include exported credentials or OAuth token files in workflow exports.
- Before committing an n8n JSON export, inspect it for credential IDs, tokens, headers, URLs containing secrets and personal data.

## LLM safety

- Treat subject and message fields as untrusted data.
- Use a strict JSON schema and validate model output before writing it.
- Do not expose tools or external-action permissions to the classification step.
- Use deterministic rules for required fields, routing constraints and review gates.
- Low-confidence or malformed output must require human review.

## Access and retention

- Use a dedicated test Google account and spreadsheet.
- Grant only the permissions needed to read the intake tab and append ledger rows.
- Use synthetic test content and delete demo records when no longer needed.
- Keep a clear retention policy before using the design with real data.

## Operational safety

- No automatic customer replies in the first release.
- No financial or legal decisions.
- No account modifications or irreversible actions.
- Human review is mandatory for uncertain or exceptional cases.
