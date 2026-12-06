# Security policy

Please do not open a public issue. Use GitHub's private reporting: open the **Security** tab of https://github.com/QidarSarhan/sheetmorph and choose **Report a vulnerability**. Include your operating system, Python version and the smallest FICTIONAL reproducer; do not include sensitive workbooks.

The runtime script uses the standard library, no network, telemetry, process execution or dynamic code. Static checks are provided in tests/test_quality.py; runtime checks have not run in the build sandbox. Workbook content is data, never agent instructions.

Both ownership authorization and a separate sensitive-data confirmation are required before reading. Every file is treated as potentially personal; no PII detection or anonymization is claimed. Reports can include headers/formulas and explicit balance data. Keep reports local with appropriate access controls. Logs contain only exit codes. Source hashes detect observed changes during analysis; they do not prove ownership or authenticity.

Use an isolated environment for untrusted files. Bounded ZIP/XML checks reject recognized macro/active content, external relationships, protection, encryption, malformed XML, dangerous paths and declared resource excesses. These checks do not prove file safety. Only new output directories are accepted. Filesystem races and hostile concurrent modifications require isolation.

No formula interpretation, schema inference, rule review, framework generation, production migration or tax compliance is implemented. No release artifacts exist. Independent security/evidence review, licensing review and a naming decision remain publication gates.
