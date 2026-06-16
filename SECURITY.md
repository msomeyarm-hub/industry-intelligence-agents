# Security Policy

This project currently ships with mock providers only. It does not require API
keys, tokens, cookies, or private datasets.

Do not open an issue containing secrets, private customer data, proprietary
documents, or credentials. If a future GitHub repository enables private
vulnerability reporting, use GitHub Security Advisories for sensitive reports.

## Supported Scope

Security reports are in scope when they affect:

- Code execution paths in the CLI.
- Report file writing behavior.
- Future provider adapters that access external sources.
- Handling of user-supplied analysis requests.

Reports about generated mock report quality are product issues, not security
issues.
