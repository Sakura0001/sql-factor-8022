"""Each step is (SQL, expected result). None marks an observation without a verdict."""
import json
from pathlib import Path

CATALOG = Path(__file__).resolve().parents[1] / "catalog" / "binary.json"
OPTIONS = " ENGINE=InnoDB ROW_FORMAT=DYNAMIC"
MODES = {"strict": "STRICT_TRANS_TABLES,NO_ZERO_IN_DATE,NO_ZERO_DATE,ERROR_FOR_DIVISION_BY_ZERO,NO_ENGINE_SUBSTITUTION",
         "loose": "NO_ENGINE_SUBSTITUTION"}


def table(columns):
    return f"CREATE TABLE t ({columns}){OPTIONS}"


def cases(collations):
    data = json.loads(CATALOG.read_text())
    for kind, nullable, widths, rejected, errno in data["boundaries"]:
        for width in widths + [rejected]:
            suffix = "NULL" if nullable else "NOT NULL"
            sql = table(f"b {kind}({width}) {suffix}")
            if width == rejected:
                steps = [(sql, {"errno": errno})]
            else:
                steps = [(sql, {}), (f"INSERT INTO t VALUES (REPEAT('A',{width}))", {}),
                         ("SELECT OCTET_LENGTH(b), b = REPEAT('A',OCTET_LENGTH(b)) FROM t",
                          {"rows": [[width, 1]]})]
            yield "width", dict(type=kind, nullable=nullable, width=width), steps

    for kind in data["types"]:
        for name, literal, raw in data["samples"]:
            size = None if raw is None else len(raw) // 2
            for mode in ("strict", "loose"):
                overflow = size is not None and size > 4
                insert = f"INSERT INTO t(b) VALUES ({literal})"
                steps = [(table(f"b {kind}(4) NULL"), {})]
                if overflow and mode == "strict":
                    steps.extend([(insert, {"errno": 1406}),
                                  ("SELECT COUNT(*) FROM t", {"rows": [[0]]})])
                else:
                    result = None if raw is None else raw[:8]
                    if result is not None and kind == "BINARY":
                        result = result.ljust(8, "0")
                    length = None if result is None else len(result) // 2
                    tail = None if result is None else result[-2:]
                    steps.extend([(insert, {"warnings": [1265] if overflow else []}),
                                  ("SELECT HEX(b), OCTET_LENGTH(b), HEX(SUBSTRING(b,-1)) FROM t",
                                   {"rows": [[result, length, tail]]})])
                yield "value", dict(type=kind, width=4, sample=name, bytes=size, mode=mode), steps

    for kind in data["types"]:
        for storage in ("VIRTUAL", "STORED"):
            factors = dict(type=kind, width=4, storage=storage)
            expected = "41000000" if kind == "BINARY" else "41"
            column = f"g {kind}(4) GENERATED ALWAYS AS (b) {storage}"
            for path in ("create", "alter"):
                steps = ([(table(f"b VARBINARY(4), {column}"), {})] if path == "create" else
                         [(table("b VARBINARY(4)"), {}), (f"ALTER TABLE t ADD COLUMN {column}", {})])
                steps.extend([
                    ("INSERT INTO t(b,g) VALUES ('A',DEFAULT)", {}),
                    ("SELECT HEX(b),HEX(g) FROM t", {"rows": [["41", expected]]}),
                    ("UPDATE t SET b = NULL", {}),
                    ("SELECT HEX(b),HEX(g) FROM t", {"rows": [[None, None]]}),
                    ("INSERT INTO t(b,g) VALUES ('A','X')", {"errno": 3105}),
                    ("SELECT COUNT(*) FROM t", {"rows": [[1]]})])
                yield "generated_target", dict(**factors, path=path), steps
            yield "generated_source", factors, [
                (table(f"b {kind}(4), g VARCHAR(8) AS (HEX(b)) {storage}"), {}),
                ("INSERT INTO t(b) VALUES ('A')", {}),
                ("SELECT g FROM t", {"rows": [[expected]]})]
            yield "generated_reject", dict(**factors, expression="RAND()"), [
                (table(f"b {kind}(4), g {kind}(4) AS (RAND()) {storage}"), {"errno": 3763})]
            for ref in ("b", "g"):
                # The manual and an individual build can differ. Keep g observational.
                check = None if ref == "g" else {}
                yield "trigger", dict(**factors, ref=ref, timing="BEFORE INSERT"), [
                    (table(f"b VARBINARY(4), {column}"), {}),
                    ("SET @seen = NULL", {}),
                    (f"CREATE TRIGGER tr BEFORE INSERT ON t FOR EACH ROW SET @seen=NEW.{ref}", check),
                    ("INSERT INTO t(b) VALUES (X'41')", check),
                    ("SELECT HEX(@seen),HEX(b),HEX(g) FROM t",
                     None if ref == "g" else {"rows": [["41", "41", expected]]})]

    # Same source text in different column types. Expected units are explicit.
    for kind, declaration, units in [
        ("BINARY", "BINARY(5)", ["41", "E4", "B8", "AD", "00"]),
        ("VARBINARY", "VARBINARY(5)", ["41", "E4", "B8", "AD"]),
        ("VARCHAR", "VARCHAR(5) CHARACTER SET utf8mb4", ["41", "E4B8AD"])
    ]:
        n = len(units)
        for pos in dict.fromkeys([None, -n-1, -n, -1, 0, 1, 2, n, n+1]):
            position = "NULL" if pos is None else str(pos)
            if pos is None:
                expected = None
            elif pos == 0 or abs(pos) > n:
                expected = ""
            else:
                expected = units[pos-1 if pos > 0 else pos]
            yield "substring", dict(function="SUBSTRING", type=kind, width=5,
                                    position=pos, length=1, sample="A_han"), [
                (table(f"b {declaration}"), {}),
                ("INSERT INTO t VALUES (_utf8mb4'A中')", {}),
                (f"SELECT HEX(SUBSTRING(b,{position},1)), "
                 f"HEX(SUBSTRING(b FROM {position} FOR 1)) FROM t",
                 {"rows": [[expected, expected]]})]

    for item in collations:
        cs, co = item["charset"], item["collation"]
        yield "charset", dict(charset=cs, collation=co), [
            (table(f"b VARCHAR(4) CHARACTER SET {cs} COLLATE {co}"),
             {"allowed_warning_codes": [1287, 3778, 4079]}),
            ("INSERT INTO t VALUES (_utf8mb4'A')", {}),
            ("SELECT CHARSET(b), COLLATION(b), HEX(CONVERT(b USING utf8mb4)), HEX(b) FROM t",
             {"prefix": [cs, co, "41"]})]
