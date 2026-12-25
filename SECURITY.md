# Security policy

During development, fixes target the latest development branch. No supported production release or response-time guarantee is implied.

## Report privately

Use the repository's **Security** tab and **Report a vulnerability** if available. If private reporting is unavailable, open a public issue asking for a private contact without disclosing the issue or attaching evidence. Wait for the maintainer to establish a channel before sending details.

Include the affected revision, expected and actual behavior, impact and a minimal fictional reproducer. Never include credentials, personal records, customer logs or a live target.

## Trust boundaries

Keep the manifest and digest map under independent reviewer control. SHA-256 compares text bytes against that map. It cannot authenticate an author or prove that a change was deployed. A disclosed answer key can be copied. Never use these examples for certification or production assurance.

Inspect code before running it. Use your trusted local dashboard to open JSON results. HTML reports contain JavaScript and must be treated as executable content. Keep case IDs and evidence IDs free of sensitive data. Exports include those IDs and the full baseline. Do not upload confidential results to public CI.

No network calls are needed during scoring. CI uses GitHub-hosted runners and third-party tooling supplied by the runner. The import test checks runtime dependencies only. It does not audit the operating system or establish that the project is vulnerability-free.
