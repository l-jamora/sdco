"""Self-check for generate_shapes.py. Run: uv run python severity/check_generate_shapes.py"""
import csv
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
import generate_shapes as gs  # noqa: E402
from rdflib import Graph, Namespace, RDF, RDFS  # noqa: E402

SH = Namespace("http://www.w3.org/ns/shacl#")
base = gs.BASE.read_text()
assert "Table A" not in base and "sh:construct" in base  # no rule-set content in the shared part
for name, prefix in [("illustrative", "ILLUSTRATIVE (not DWA-M 149-3): "), ("dwa", "DWA-M 149-3")]:
    csv_path, ttl = gs.paths(name)
    if not csv_path.exists():
        print(f"SKIP {name}: {csv_path.name} not present (licensed rule set is not shipped)")
        continue
    rows = list(csv.DictReader(csv_path.open(newline="")))
    gs.main(["--rules", name])
    first = ttl.read_text()
    gs.main(["--rules", name])
    assert ttl.read_text() == first, f"{name}: second run changed the file (not idempotent)"
    g = Graph().parse(ttl)
    ids = {x["rule_id"] for x in rows}
    generated = {r for r in g.subjects(RDF.type, SH.SPARQLRule) if str(r).split("#")[-1] in ids}
    assert len(generated) == len(rows) == len(ids), (name, len(generated), len(rows))
    by_string = {str(o) for r in generated for o in g.objects(r, RDFS.isDefinedBy)}
    assert by_string == {x["rule_string"] for x in rows}, f"{name}: rule strings not traceable"
    assert all(s.startswith(prefix) for s in by_string), name
    if name == "illustrative":
        assert all(x["rule_id"].startswith("ILL-") for x in rows)
        assert not any(x["dn_hi"] or x["materials"] for x in rows), "illustrative set must not use DN/material rows"
    print(f"OK {name}: {len(rows)} CSV rows == {len(generated)} generated rules, idempotent")
