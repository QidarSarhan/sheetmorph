# Contracts

All examples are FICTIONAL data for fictional Noor company. CSV is UTF-8 (optional BOM), comma-separated; every field is literal text. No locale detection or formula evaluation.

Balance header must be exactly:

```csv
entry_id,assets,liabilities,equity,currency
JE-07,1000.0000,500.0000,250.0000,EGP
```

Each row explicitly supplies an accounting equation. Difference = assets - liabilities - equity, calculated separately per row. These are not automatically inferred debit/credit journal entries. Identifiers are unique ASCII letters/digits/underscore/hyphen, up to 32 characters. Currency is an explicit uppercase three-letter code; only one currency per file. No exchange conversion. Amounts are plain decimal strings with up to 14 integer and 4 fractional digits, optional minus sign, no exponent, whitespace, grouping, NaN or infinity. No rounding, tolerance or automatic correction. Suspense account is a report annotation, never a posted entry. Every report includes source hashes; balance rows include their source row number.

The source may be positional or passed with `--input` (never both). `--confirm-pii` is an alias for `--confirm-sensitive-data`. Use real directories for source and output paths. Linked directories and linked input files are refused.

CSV input is limited to 100000 rows including blank lines. Each JSON and Markdown report is limited to 8 MiB of UTF-8 including formatting. Repeated shared strings count at every use. Exceeding these limits returns 5 with an error report instead of a partial inventory or balance report.

Commands require a new `--out` directory. Successful inspect writes inspect.json, inspect.md, run.log; balance writes balance.json, balance.md, run.log. Failures write error.json/error.md/run.log when a fresh output directory can be created. Unsupported requests write refusal.json/refusal.md/run.log. Existing directories are never overwritten. Logs contain only the exit code, reports can contain sensitive source material.

Exit codes: 0 inventory without formulas or balanced equation; 2 invalid input/scope/output; 3 formula-bearing inventory is incomplete; 4 any nonzero equation difference; 5 unsafe file, missing consent, source change or filesystem failure; 6 unsupported generation. Argparse usage failures return 2 and may occur before an output directory can be created.

Resource limits: input 8 MiB; ZIP expanded total 32 MiB; 256 ZIP members; 100000 cells. These are conservative design limits, not measured performance claims. OOXML is read in memory, never extracted. Only unencrypted ZIP stored/deflate is accepted. Macro/active content, external relationships, protected sheets/workbooks, XML entity declarations, duplicate archive paths and traversal paths are refused. Strict OOXML namespaces, malformed/noncanonical relationship targets and shared/array formula interpretation are unsupported. Spreadsheet dimensions are reported as declared metadata, and can differ from the range of populated cells.
