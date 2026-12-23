# Limits

- No formula parser, evaluation, business-rule YAML, circular-reference detection, human rule review or decision ledger. Formulas are unresolved inventory text only. CSV formulas remain literal text.
- No schema inference, transliteration, Laravel/Odoo generation or generated framework tests. No production migration, database writes, credentials, Google Sheets API, invoice/signature/QR generation or ETA compliance.
- No XLS/BIFF, encrypted/protected, macro/active-content or externally linked workbooks. The bounded ZIP/XML checks are not proof of safety; use isolated environments for untrusted inputs. Sensitive-data confirmation is conservative for every file, not PII detection or anonymization.
- The tests define synthetic workbook and arithmetic cases. Use the README example to check your interpreter and measure representative workbooks for timing or memory. Arithmetic balance cannot establish source-data correctness. The repository records no formal trademark clearance or independent security review.

- The code is licensed under Apache-2.0. See `LICENSE` in the repository for the terms. Section 6 covers trademarks.
