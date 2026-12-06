# SheetMorph

This extension bundles the `sheetmorph` agent skill in `skills/sheetmorph/`.

Activate the skill when: Inventory local CSV and XLSX workbooks and check explicitly mapped accounting equations offline. Use for workbook discovery and arithmetic review. Formula interpretation, schema inference, review workflows and application generation are not implemented. افحص لي ملف Excel محلي بصيغة XLSX أو CSV، واعرض الأوراق والأعمدة وراجع توازن المبالغ حسب المعادلات التي أحددها بدون إنترنت. Not for migration lock review, architecture specs, sensitive-value masking, MENA payment flows or schema comparison proofs.

Its scripts live in `skills/sheetmorph/scripts/` inside this extension's directory. Run them with `python3 -I` from the skill directory (on Windows: `py -3 -I`). They need Python 3.8+ and the standard library only, and make no network calls.

Never report a check as passed unless the script printed that result for the current files.
