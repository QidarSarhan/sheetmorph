"""Bounded, offline inventory and explicit accounting-equation checks."""
import argparse
import csv
from decimal import Decimal, InvalidOperation
import hashlib
import io
import json
from pathlib import Path, PurePosixPath
import re
import sys
import zipfile
import zlib
import xml.etree.ElementTree as ET

MAX_BYTES = 8 * 1024 * 1024
MAX_EXPANDED = 32 * 1024 * 1024
MAX_MEMBERS = 256
MAX_CELLS = 100000
DISCLAIMER = "Arithmetic review only; not accounting, legal or tax advice. No ETA integration."


class Failure(Exception):
    def __init__(self, code, message):
        super().__init__(message)
        self.code = code


def fail(code, message):
    raise Failure(code, message)


def xml(data):
    if b"\x00" in data or b"<!DOCTYPE" in data.upper() or b"<!ENTITY" in data.upper():
        fail(5, "E_UNSAFE_FILE: XML declarations")
    try:
        return ET.fromstring(data)
    except ET.ParseError:
        fail(5, "E_UNSAFE_FILE: malformed XML")


def local(tag):
    return tag.rsplit("}", 1)[-1]


def read_source(path, ownership, sensitive):
    # Consent is checked before even statting or opening the source.
    if not ownership:
        fail(5, "E_OWNERSHIP: explicit authorization required")
    if not sensitive:
        fail(5, "E_PII: all inputs treated as potentially personal; anonymize and confirm separately")
    p = Path(path)
    if p.is_symlink() or not p.is_file() or p.suffix.lower() not in (".csv", ".xlsx"):
        fail(5, "E_UNSAFE_FILE: expected a regular CSV or XLSX file")
    if p.stat().st_size > MAX_BYTES:
        fail(5, "E_UNSAFE_FILE: input size limit")
    with p.open("rb") as fh:
        data = fh.read(MAX_BYTES + 1)
    if len(data) > MAX_BYTES:
        fail(5, "E_UNSAFE_FILE: input size limit")
    return p, data


def csv_rows(data):
    try:
        rows = list(csv.reader(io.StringIO(data.decode("utf-8-sig"), newline=""), strict=True))
    except (UnicodeError, csv.Error):
        fail(2, "E_INPUT: expected UTF-8 comma-separated CSV")
    if sum(len(row) for row in rows) > MAX_CELLS:
        fail(5, "E_UNSAFE_FILE: cell limit")
    return rows


def xlsx_sheets(data):
    try:
        archive = zipfile.ZipFile(io.BytesIO(data))
    except zipfile.BadZipFile:
        fail(5, "E_UNSAFE_FILE: not an OOXML ZIP archive")
    with archive:
        members = archive.infolist()
        if len(members) > MAX_MEMBERS or sum(i.file_size for i in members) > MAX_EXPANDED:
            fail(5, "E_UNSAFE_FILE: archive limit")
        names = set()
        for member in members:
            name = member.filename
            parts = PurePosixPath(name).parts
            if name in names or "\\" in name or name.startswith("/") or ".." in parts or ":" in name:
                fail(5, "E_UNSAFE_FILE: archive path or duplicate")
            names.add(name)
            if member.flag_bits & 1 or member.compress_type not in (zipfile.ZIP_STORED, zipfile.ZIP_DEFLATED):
                fail(5, "E_UNSAFE_FILE: encryption or compression")
            low = name.lower()
            if any(s in low for s in ("vbaproject", "externallink", "embedding", "activex", "macrosheet")):
                fail(5, "E_UNSAFE_FILE: active or external content")
        # Validate all XML, including unreferenced relationships. Never extract.
        roots = {}
        for name in sorted(names):
            if name.endswith((".xml", ".rels")):
                root = xml(archive.read(name))
                roots[name] = root
                for element in root.iter():
                    tag = local(element.tag)
                    if tag in ("sheetProtection", "workbookProtection"):
                        fail(5, "E_UNSAFE_FILE: protected workbook")
                    if element.get("TargetMode", "").lower() == "external":
                        fail(5, "E_UNSAFE_FILE: external relationship")
                    if tag == "Override" and any(s in element.get("ContentType", "").lower() for s in ("macroenabled", "vba", "activex")):
                        fail(5, "E_UNSAFE_FILE: active content type")
        required = ("[Content_Types].xml", "xl/workbook.xml", "xl/_rels/workbook.xml.rels")
        if not all(name in roots for name in required):
            fail(5, "E_UNSAFE_FILE: incomplete workbook")
        relationships = {e.get("Id"): e.get("Target", "") for e in roots[required[2]]}
        shared = []
        if "xl/sharedStrings.xml" in roots:
            for si in roots["xl/sharedStrings.xml"]:
                shared.append("".join(e.text or "" for e in si.iter() if local(e.tag) == "t"))
        result, total = [], 0
        for sheet in roots["xl/workbook.xml"].iter():
            if local(sheet.tag) != "sheet":
                continue
            rid = next((v for k, v in sheet.attrib.items() if k.endswith("}id")), None)
            target = relationships.get(rid, "")
            target = target.lstrip("/") if target.startswith("/xl/") else "xl/" + target
            if ".." in PurePosixPath(target).parts or target not in roots:
                fail(5, "E_UNSAFE_FILE: missing worksheet")
            cells, formulas, headers = [], [], []
            for cell in roots[target].iter():
                if local(cell.tag) != "c":
                    continue
                total += 1
                if total > MAX_CELLS:
                    fail(5, "E_UNSAFE_FILE: cell limit")
                address = cell.get("r", "")
                if not re.fullmatch(r"[A-Z]{1,3}[1-9][0-9]{0,6}", address):
                    fail(5, "E_UNSAFE_FILE: cell address")
                cells.append(address)
                for element in cell:
                    if local(element.tag) == "f":
                        formulas.append({"cell": address, "formula": element.text or "", "status": "unresolved"})
                if re.fullmatch(r"[A-Z]+1", address):
                    value = "".join(e.text or "" for e in cell.iter() if local(e.tag) in ("t", "v"))
                    if cell.get("t") == "s":
                        try:
                            index = int(value)
                            if index < 0:
                                raise ValueError()
                            value = shared[index]
                        except (ValueError, IndexError):
                            fail(5, "E_UNSAFE_FILE: shared string index")
                    headers.append({"cell": address, "value": value})
            dimension = next((e.get("ref", "") for e in roots[target] if local(e.tag) == "dimension"), "")
            result.append({"name": sheet.get("name", ""), "state": sheet.get("state", "visible"),
                           "declared_dimension": dimension, "cell_count": len(cells), "headers": headers,
                           "formulas": formulas})
        if not result:
            fail(5, "E_UNSAFE_FILE: no worksheets")
        return result


def inspect(path, data):
    if path.suffix.lower() == ".csv":
        rows = csv_rows(data)
        sheets = [{"name": "CSV", "state": "visible", "rows": len(rows),
                   "columns": max([len(r) for r in rows] or [0]), "headers": rows[0] if rows else [], "formulas": []}]
    else:
        sheets = xlsx_sheets(data)
    formula_count = sum(len(s["formulas"]) for s in sheets)
    return {"sheets": sheets, "sheet_count": len(sheets), "formula_count": formula_count,
            "external_links": [], "status": "incomplete" if formula_count else "inventory_only",
            "warning": "No formulas are evaluated or interpreted. CSV fields are literal text."}


def money(value):
    if not re.fullmatch(r"-?(?:0|[1-9][0-9]{0,13})(?:\.[0-9]{1,4})?", value):
        fail(2, "E_INPUT: amounts need plain decimal notation, at most four fractional places")
    try:
        return Decimal(value)
    except InvalidOperation:
        fail(2, "E_INPUT: invalid amount")


def balance(path, data, suspense):
    if path.suffix.lower() != ".csv":
        fail(2, "E_INPUT: balance requires the explicit CSV contract")
    if not re.fullmatch(r"[A-Za-z0-9_-]{1,32}", suspense):
        fail(2, "E_INPUT: invalid suspense identifier")
    rows = csv_rows(data)
    if not rows or rows[0] != ["entry_id", "assets", "liabilities", "equity", "currency"] or len(rows) < 2:
        fail(2, "E_INPUT: expected entry_id,assets,liabilities,equity,currency and data")
    entries, ids, currencies = [], set(), set()
    for number, row in enumerate(rows[1:], 2):
        if len(row) != 5 or not re.fullmatch(r"[A-Za-z0-9_-]{1,32}", row[0]) or row[0] in ids:
            fail(2, "E_INPUT: invalid or duplicate entry")
        if not re.fullmatch(r"[A-Z]{3}", row[4]):
            fail(2, "E_INPUT: explicit currency code required")
        ids.add(row[0])
        currencies.add(row[4])
        assets, liabilities, equity = [money(v) for v in row[1:4]]
        delta = assets - liabilities - equity
        entries.append({"entry_id": row[0], "source_row": number, "currency": row[4],
                        "assets": format(assets, ".4f"), "liabilities": format(liabilities, ".4f"),
                        "equity": format(equity, ".4f"), "difference": format(delta, ".4f"),
                        "suspense_account": suspense if delta else None})
    if len(currencies) != 1:
        fail(2, "E_INPUT: mixed currencies require separate files")
    return {"entries": entries, "balanced": all(Decimal(e["difference"]) == 0 for e in entries),
            "policy": "Exact decimal arithmetic; no rounding or automatic correction. Each row is an explicitly mapped equation, not inferred journal semantics."}


def write_report(folder, name, report, code):
    # A fresh directory prevents overwrites, including source/report collisions.
    out = Path(folder)
    if out.exists() or out.is_symlink():
        fail(2, "E_OUTPUT: output directory must not exist")
    out.mkdir(parents=True)
    payload = json.dumps(report, ensure_ascii=False, indent=2, sort_keys=True) + "\n"
    (out / (name + ".json")).write_text(payload, encoding="utf-8")
    (out / (name + ".md")).write_text("# SheetMorph " + name + "\n\n" + DISCLAIMER + "\n\n```json\n" + payload + "```\n", encoding="utf-8")
    (out / "run.log").write_text("sheetmorph: exit %d\n" % code, encoding="utf-8")


def main(argv=None):
    parser = argparse.ArgumentParser(description="Offline inventory and explicit balance checks. No release exists.")
    parser.add_argument("command")
    parser.add_argument("input", nargs="?")
    parser.add_argument("--input", dest="input_option")
    parser.add_argument("--out", required=True, help="new output directory; never reuse an existing directory")
    parser.add_argument("--offline", action="store_true", default=True)
    parser.add_argument("--confirm-ownership", action="store_true")
    parser.add_argument("--confirm-sensitive-data", "--confirm-pii", action="store_true")
    parser.add_argument("--suspense", default="9999")
    args, unknown = parser.parse_known_args(argv)
    try:
        if args.command not in ("inspect", "balance"):
            generation = args.command == "generate"
            code = 6 if generation else 2
            message = "Not implemented: formula rules, review, schema and code generation. No migration, database writes, credentials, invoices, signatures, QR or tax compliance. Consult the official Egyptian Tax Authority (eta.gov.eg) for official requirements."
            write_report(args.out, "refusal", {"reason": message, "disclaimer": DISCLAIMER}, code)
            print("sheetmorph: refused (exit %d)" % code)
            return code
        if args.input and args.input_option:
            fail(2, "E_INPUT: supply only one source")
        args.input = args.input or args.input_option
        if unknown or not args.input:
            fail(2, "E_INPUT: unknown option or missing source")
        if Path(args.out).exists() or Path(args.out).is_symlink():
            fail(2, "E_OUTPUT: output directory must not exist")
        path, data = read_source(args.input, args.confirm_ownership, args.confirm_sensitive_data)
        before = hashlib.sha256(data).hexdigest()
        report = inspect(path, data) if args.command == "inspect" else balance(path, data, args.suspense)
        # Re-read under the same bounded read path to detect concurrent changes.
        _, after_data = read_source(path, True, True)
        after = hashlib.sha256(after_data).hexdigest()
        if before != after:
            fail(5, "E_UNSAFE_FILE: source changed during analysis")
        report.update({"sha256_before": before, "sha256_after": after, "ownership_confirmed": True,
                       "sensitive_data_confirmed": True, "disclaimer": DISCLAIMER})
        code = (3 if report.get("formula_count") else 0) if args.command == "inspect" else (0 if report["balanced"] else 4)
        write_report(args.out, args.command, report, code)
        print("sheetmorph: %s (exit %d)" % (args.command, code))
        return code
    except Failure as exc:
        # Error records contain fixed messages only; never raw cells or filenames.
        if not Path(args.out).exists():
            try:
                write_report(args.out, "error", {"reason": str(exc), "disclaimer": DISCLAIMER}, exc.code)
            except (Failure, OSError):
                pass
        print(str(exc), file=sys.stderr)
        return exc.code
    except (OSError, ValueError, KeyError, zipfile.BadZipFile, zlib.error, RuntimeError, NotImplementedError):
        if not Path(args.out).exists():
            try:
                write_report(args.out, "error", {"reason": "E_UNSAFE_FILE: unreadable input or output", "disclaimer": DISCLAIMER}, 5)
            except (Failure, OSError):
                pass
        print("E_UNSAFE_FILE: unreadable input or output", file=sys.stderr)
        return 5


if __name__ == "__main__":
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8", errors="backslashreplace")
    sys.exit(main())
