# Security Policy

## Reporting a Vulnerability

Please do not open public issues for sensitive security vulnerabilities.

Report security concerns privately and include:
- A clear description of the issue
- Reproduction steps
- Potential impact
- Suggested remediation if available

## Secrets Management

- Never commit `.env` files or API keys.
- Use GitHub repository secrets for CI/CD and deployment platforms.
- Rotate keys immediately if exposed in logs, commits, or screenshots.

## Supported Versions

This project currently supports the latest main branch.
