# Security Policy

## Scope

**One Nomad** is a static curated directory built from Markdown files and hosted on GitHub Pages. Security reports are welcome for:

- Build scripts (`scripts/`) and GitHub Actions workflows (`.github/workflows/`)
- The generated static site (`site/`) — including XSS, CSP, or service worker issues
- Malicious, phishing, or compromised external links listed in `categories/*.md`

## Reporting a Vulnerability

Please do **not** open a public issue for exploitable vulnerabilities or malicious link incidents requiring urgent removal.

1. Use **GitHub Private Vulnerability Reporting** (`Security` tab → `Report a vulnerability`) on [aamirmanisa/onenomad](https://github.com/aamirmanisa/onenomad/security/advisories/new).
2. Include the affected file, URL, or workflow, plus minimal reproduction steps.

For routine broken links or redirects, use the [Report Dead Link](.github/ISSUE_TEMPLATE/report-dead-link.yml) issue template instead.

## Response Expectations

Maintainers aim to acknowledge reports within **72 hours** and resolve or remove confirmed malicious entries promptly.
