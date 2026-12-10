"""Reproduce every claim about the synthetic example from its XML. Run via `make verify` (repo root).

Parse -> materialize -> validate -> severity -> map run into a scratch directory; each output is compared
(RDF: graph isomorphism, serialization order is not stable) with the committed copy in examples/synthetic/
(and derived/sdco_shapes.ttl). Then check_synthetic.py (hand-written expected values) and `make test`.
Nothing in the repository is overwritten. Exit status 1 if any claim fails."""
import os
import subprocess
import sys
import tempfile
from pathlib import Path

from rdflib import Graph
from rdflib.compare import isomorphic

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent.parent
M150_DIR = Path(os.environ.get("M150_DIR", ROOT.parent / "m150-onto")).resolve()
XML = HERE / "sdco-synthetic.xml"
STEM = "sdco-synthetic-parsed"
results = []


def run(*cmd, cwd=ROOT):
    return subprocess.run(cmd, cwd=cwd, capture_output=True, text=True)


def claim(name, ok, detail=""):
    results.append((name, ok))
    print(f"{'PASS' if ok else 'FAIL'}  {name}" + (f"\n      {detail[-600:]}" if not ok and detail else ""), flush=True)


def same_graph(a: Path, b: Path):
    return isomorphic(Graph().parse(a), Graph().parse(b))


def main():
    with tempfile.TemporaryDirectory() as t:
        t = Path(t)
        py = [sys.executable]
        parsed = t / f"{STEM}.rdf"
        r = run("uv", "run", "--no-project", "--with-requirements", "ontoparser/requirements.txt", "python", "-m",
                "ontoparser.parser", "--input", str(XML), "--output", str(parsed), cwd=M150_DIR)
        claim("parse: XML -> m150-onto individuals, identical to the committed parsed file",
              r.returncode == 0 and same_graph(parsed, HERE / f"{STEM}.rdf"), r.stdout + r.stderr)
        if not parsed.exists():
            parsed = HERE / f"{STEM}.rdf"  # parser unavailable: continue with the committed file
        mat = t / "materialized.rdf"
        r = run(*py, "scripts/pipeline/materialize_object_properties.py", str(parsed), "--output", str(mat))
        claim("materialize: 106 findings = 212 triples, 11 quantifications = 55 triples, identical to the committed file",
              r.returncode == 0 and "106 findings = 212 triples" in r.stdout and "11 quantifications = 55 triples" in r.stdout and same_graph(mat, HERE / "sdco-synthetic-materialized.rdf"), r.stdout + r.stderr)
        shapes = t / "sdco_shapes.ttl"
        r = run(*py, "scripts/pipeline/generate_shapes.py", "--output", str(shapes), "--validate", str(parsed))
        claim("validate: 73 reports checked, 4 violations",
              r.returncode == 0 and "73 condition reports checked, 4 violation(s)" in r.stdout, r.stdout + r.stderr)
        claim("shapes: generated SHACL shapes identical to the committed derived/sdco_shapes.ttl",
              shapes.exists() and same_graph(shapes, ROOT / "derived" / "sdco_shapes.ttl"))
        r = run(*py, "severity/run_shacl.py", str(parsed), "--rules", "illustrative", "--out-dir", str(t))
        sev = t / f"{STEM}_severity_illustrative.ttl"
        claim("severity: 176 triples (34 assessments on 24 reports), 2 input gaps, identical to the committed file",
              r.returncode == 0 and "input gaps (SHACL violations): 2" in r.stdout and "(176 triples)" in r.stdout
              and sev.exists() and same_graph(sev, HERE / sev.name), r.stdout + r.stderr)
        r = run(*py, "severity/build_map.py", str(parsed), "--rules", "illustrative", "--out-dir", str(t))
        html = t / f"{STEM}_map_illustrative.html"
        claim("map: 7 pipes, 8 nodes, 73 reports, identical to the committed HTML",
              r.returncode == 0 and "7 pipes, 8 nodes, 73 reports" in r.stdout and html.exists()
              and html.read_text() == (HERE / html.name).read_text(), r.stdout + r.stderr)
        sys.path.insert(0, str(ROOT / "severity"))
        from check_map_js import check as check_map_js
        status, msg = check_map_js(html)
        if status != "SKIP":  # no node: print SKIP, not PASS, and do not count it
            results.append(("map script", status == "PASS"))
        print(f"{status}  map script: runs in node against stubs, one layer per pipe, pipe report and node ({msg})", flush=True)
        r = run(*py, "severity/check_generate_shapes.py")
        claim("rules: CSV rows == generated SHACL rules, idempotent (skips absent licensed sets)", r.returncode == 0, r.stdout + r.stderr)
        r = run(*py, "examples/synthetic/check_synthetic.py")
        claim("expected values (hand-written before the run) match every stage", r.returncode == 0, r.stdout + r.stderr)
        r = run("make", "test")
        claim("make test: pytest suite", r.returncode == 0, r.stdout + r.stderr)
    bad = [n for n, ok in results if not ok]
    print(f"\n{len(results) - len(bad)}/{len(results)} claims PASS" + ("" if not bad else "; FAILED: " + "; ".join(bad)))
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
