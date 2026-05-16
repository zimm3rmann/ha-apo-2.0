# Security Policy

## Reporting Security Issues

Please do not open public issues for security problems or leaked credentials.

Report security concerns through GitHub private vulnerability reporting if it is enabled for the repository. If it is not enabled, open a minimal issue asking for a private contact path without including exploit details, tokens, logs, or diagnostics.

## Credential Handling

This integration uses an Anova Personal Access Token. Treat it like a password.

- Do not post tokens in GitHub issues.
- Rotate tokens that were shared publicly or pasted into logs.
- Redact Home Assistant diagnostics before sharing them if they include device IDs or account-specific data.

