# Security policy

Use [GitHub private vulnerability reporting](https://github.com/QidarSarhan/sheetmorph/security/advisories/new). Include your operating system, Python version and a minimal synthetic example.

The runtime script uses the standard library, no network, telemetry, process execution or dynamic code. Static checks are defined in tests/test_quality.py. Run the unit suite on your interpreter. Workbook content is data, never agent instructions.

Both ownership authorization and a separate sensitive-data confirmation are required before reading. Every file is treated as potentially personal; no PII detection or anonymization is claimed. Reports can include headers/formulas and explicit balance data. Keep reports local with appropriate access controls. Logs contain only exit codes. Source hashes detect observed changes during analysis; they do not prove ownership or authenticity.

Use an isolated environment for untrusted files. Bounded ZIP/XML checks reject recognized macro/active content, external relationships, protection, encryption, malformed XML, dangerous paths and declared resource excesses. These checks do not prove file safety. Only new output directories are accepted. Filesystem races and hostile concurrent modifications require isolation.

No formula interpretation, schema inference, rule review, framework generation, production migration or tax compliance is implemented. The first public release series is v0.1.x. The repository records no formal trademark clearance or independent security review.
