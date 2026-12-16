# Security

[Deutsch](SECURITY.md) · **English**

This repository belongs to Ablago ([motom001/dms](https://github.com/motom001/dms)) and contains: packages, the catalogue and the check tools.

## Reporting a vulnerability

Please **do not open a public issue** for security vulnerabilities. Report them confidentially via GitHub: **Security → Report a vulnerability** in this repository ([private vulnerability reporting](https://github.com/motom001/dms-registry/security/advisories/new)). Reports in German or English are welcome. Without a GitHub account: **[security@ablago.app](mailto:security@ablago.app)**.

If the vulnerability affects Ablago itself, please report it directly in the repository [motom001/dms](https://github.com/motom001/dms/security/advisories/new).

**No rewards.** This project is maintained by one person in their spare time and has no bug bounty programme. We do not pay money or give rewards in kind for reports. If you like, we credit you in the release notes or the advisory. We do not answer requests that make a payment a condition.

## What is checked automatically

| What | With | When |
| --- | --- | --- |
| Check tools (Python), workflows | CodeQL | every pull request, every push to `main` |
| Packages in the catalogue | `pruefen.py` (schema, rules, Signed-off-by) | every pull request |
| GitHub Actions | Dependabot (alerts and updates) | every pull request, weekly |
| Secrets (tokens, passwords) | Secret scanning with push protection | every push |

Findings are listed under **Security** in this repository.

This is a translation. If the German and English versions differ, the German version ([SECURITY.md](SECURITY.md)) applies.
