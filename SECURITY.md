# Security policy

## Scope

This repository is a synthetic portfolio demonstration of operations-request triage and human-time measurement. It does not contain production credentials, real customer data or live connections. The security controls below apply to the Python core, spreadsheet template, n8n workflow exports and Zapier components.

## Reporting a vulnerability

Do not open a public issue containing secrets, personal data or exploit details. Contact the repository owner through the private security reporting channel available on the GitHub repository (Security → Report a vulnerability). Include the affected file, a minimal synthetic reproduction and the potential impact. Do not include real credentials or customer data.

## Supported versions

| Version | Status |
|---|---|
| `0.x` (portfolio MVP) | Current; security fixes applied on `main`. |

## Security controls

- Strict incoming-request validation with length limits, timestamp timezone checks and rejection of extra fields and control characters.
- Untrusted request text encoded as JSON data in the LLM user message; no tools or function calling exposed.
- Deterministic category-to-team mapping and review gate; invalid LLM output becomes `NEEDS_REVIEW` with null classification fields.
- Prompt-injection review heuristic documented as defence in depth, not a sandbox.
- Duplicate `request_id` handling with explicit `Run_Log` event and documented check-then-write concurrency limit.
- Bounded retries and safe error codes; request bodies are not written to logs or notes.
- Embedded time measurement rules: missing human touch time is never treated as zero; machine runtime is not subtracted from human savings.
- Workflow exports contain no credentials, tokens, private URLs, real spreadsheet IDs or personal data.
- `.env` files and token/credential files are ignored by Git; `.env.example` uses placeholders only.
- No external notifications are enabled by default.

## Secret scanning

Run locally before committing or publishing:

```bash
gitleaks detect --source . --no-git --redact
```

Also review `git diff --cached` and search for secret-like patterns. The test suite includes repository hygiene tests for common secret tokens, private paths, real email patterns in fixtures and forbidden credential files.

If a secret is ever committed, rotate it immediately; deleting the file in a later commit is not sufficient because Git history retains it.
