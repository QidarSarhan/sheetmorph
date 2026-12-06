<!-- Paste into your project's AGENTS.md. For tools that read AGENTS.md but not agent skills. -->
## SheetMorph

When the task matches the following, read `.agents/skills/sheetmorph/SKILL.md` first and follow it:
Inventory local CSV and XLSX workbooks and check explicitly mapped accounting equations offline. Use for workbook discovery and arithmetic review. Formula interpretation, schema inference, review workflows and application generation are not implemented. افحص لي ملف Excel محلي بصيغة XLSX أو CSV، واعرض الأوراق والأعمدة وراجع توازن المبالغ حسب المعادلات التي أحددها بدون إنترنت. Not for migration lock review, architecture specs, sensitive-value masking, MENA payment flows or schema comparison proofs.

Copy the `sheetmorph` skill folder to `.agents/skills/sheetmorph/` so the paths above resolve. Run its scripts with `python3 -I` (on Windows: `py -3 -I`); never report a check as passed without the script output.
