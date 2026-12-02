"""Run the whole chain on one DWA M 150 XML file: parse -> materialize -> validate -> severity -> map -> summary.txt.
Used by the bundle-level `make run` (examples/bundle/Makefile); every step is an existing script. Steps that cannot
apply to the data are skipped with the reason in summary.txt instead of failing.
Run: uv run python scripts/pipeline/run_chain.py IN.xml --out-dir DIR [--name NAME] [--rules illustrative]
With --out-dir omitted, the output goes to <bundle root>/output/<NAME>."""
import argparse
import os
import re
import subprocess
import sys
import time
from pathlib import Path

from rdflib import RDF, Graph, Namespace

ROOT = Path(__file__).resolve().parents[2]
M150_DIR = Path(os.environ.get("M150_DIR", ROOT.parent / "m150-onto")).resolve()
M = Namespace("https://l-jamora.github.io/m150-onto#")
SEV = Namespace("https://l-jamora.github.io/sdco/severity#")


def safe_name(xml: Path) -> str:
    return re.sub(r"[^A-Za-z0-9._-]+", "_", xml.stem).strip("_.") or "data"


def sh(*cmd, cwd=ROOT):
    t = time.perf_counter()
    r = subprocess.run(cmd, cwd=cwd, capture_output=True, text=True)
    return r, time.perf_counter() - t, r.stdout + r.stderr


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("xml")
    ap.add_argument("--out-dir")
    ap.add_argument("--name")
    ap.add_argument("--rules", default="illustrative")
    a = ap.parse_args()
    xml, rules = Path(a.xml).resolve(), a.rules
    name = a.name or safe_name(xml)
    out = Path(a.out_dir or ROOT.parent / "output" / name).resolve()
    out.mkdir(parents=True, exist_ok=True)
    parsed = out / f"{name}-parsed.rdf"
    py = [sys.executable]
    steps, facts = [], {}  # steps: (name, status, seconds, note)

    def done(step, status, secs, note=""):
        steps.append((step, status, secs, note))
        print(f"[{status}] {step} ({secs:.1f}s) {note}".rstrip(), flush=True)

    def write_summary():
        lines = [f"SDCO run: {name}", f"input: {xml}", f"rules: {rules}", f"output: {out}", "", "Counts"]
        lines += [f"  {k}: {v}" for k, v in facts.items()] + ["", "Steps"]
        lines += [f"  {s:<12}{st:<8}{t:6.1f}s  {n}" for s, st, t, n in steps]
        (out / "summary.txt").write_text("\n".join(lines) + "\n")
        print("\n" + "\n".join(lines))

    if not xml.is_file():
        print(f"input file not found: {xml}")
        return 2
    r, t, log = sh("uv", "run", "--no-project", "--with-requirements", "ontoparser/requirements.txt", "python", "-m",
                   "ontoparser.parser", "--input", str(xml), "--output", str(parsed), cwd=M150_DIR)
    if r.returncode or not parsed.exists():
        done("parse", "FAILED", t, log.strip()[-400:])
        write_summary()
        return 1
    done("parse", "ok", t)

    g = Graph().parse(parsed)
    n_rep = len(set(g.subjects(RDF.type, M.ConditionReport)))
    facts.update({"pipes": len(set(g.subjects(RDF.type, M.PipeSection))), "nodes": len(set(g.subjects(RDF.type, M.Node))),
                  "inspections": len(set(g.subjects(RDF.type, M.InspectionReport))), "condition reports": n_rep,
                  "geometry points": len(set(g.subjects(RDF.type, M.GeometryPoint)))})
    del g

    r, t, log = sh(*py, "scripts/pipeline/materialize_object_properties.py", str(parsed), "--output", str(out / f"{name}_materialized.rdf"))
    m = re.search(r"wrote (\d+) triples", log)
    facts["materialized triples"] = m.group(1) if m else "n/a"
    done("materialize", "ok" if r.returncode == 0 and m else "FAILED", t, "" if m else log.strip()[-300:])

    if n_rep == 0:
        facts["validation violations"] = facts["validation warnings"] = facts["validation infos"] = "n/a"
        done("validate", "SKIPPED", 0, "no condition reports in the data (master data only): nothing to check")
    else:
        r, t, log = sh(*py, "scripts/pipeline/generate_shapes.py", "--output", str(out / f"{name}_shapes.ttl"), "--validate", str(parsed))
        (out / f"{name}_validation.txt").write_text(log)
        m = re.search(r"(\d+) condition reports checked, (\d+) violation\(s\), (\d+) warning\(s\), (\d+) info", log)
        facts["validation violations"] = m.group(2) if m else "n/a"
        facts["validation warnings"] = m.group(3) if m else "n/a"
        facts["validation infos"] = m.group(4) if m else "n/a"
        done("validate", "ok" if r.returncode == 0 and m else "FAILED", t, f"report: {name}_validation.txt" if m else log.strip()[-300:])

    shapes, csv = ROOT / "severity" / f"shapes_{rules}.ttl", ROOT / "severity" / f"rules_{rules}.csv"
    sev_ok = False
    if not shapes.exists() and not csv.exists():
        facts["severity assessments"] = "n/a"
        done("severity", "SKIPPED", 0, f"rule set {rules!r} not found: expected severity/rules_{rules}.csv (see severity/README.md)")
    else:
        if not shapes.exists():
            sh(*py, "severity/generate_shapes.py", "--rules", rules)
        r, t, log = sh(*py, "severity/run_shacl.py", str(parsed), "--rules", rules, "--out-dir", str(out))
        sev = out / f"{parsed.stem}_severity_{rules}.ttl"
        if r.returncode or not sev.exists():
            facts["severity assessments"] = "n/a"
            done("severity", "FAILED", t, log.strip()[-300:])
        else:
            facts["severity assessments"] = len(set(Graph().parse(sev).subjects(RDF.type, SEV.PreliminaryAssessment)))
            gaps = re.search(r"input gaps \(SHACL violations\): (\d+)", log)
            facts["severity input gaps"] = gaps.group(1) if gaps else "n/a"
            done("severity", "ok", t, "no condition reports: 0 assessments" if n_rep == 0 else "")
            sev_ok = True
    if not sev_ok:
        done("map", "SKIPPED", 0, "needs the severity step")
    else:
        r, t, log = sh(*py, "severity/build_map.py", str(parsed), "--rules", rules, "--out-dir", str(out))
        if r.returncode == 3:
            facts["map"] = "not built"
            done("map", "SKIPPED", t, log.strip().splitlines()[0].removeprefix("map skipped: "))
        elif r.returncode:
            facts["map"] = "not built"
            done("map", "FAILED", t, log.strip()[-300:])
        else:
            m = re.search(r": (\d+) pipes, (\d+) nodes, (\d+) reports", log)
            facts["map"] = f"{m.group(1)} pipes, {m.group(2)} nodes, {m.group(3)} condition reports shown" if m else "built"
            left = re.search(r"left out \(no coordinates\): (.*)", log)
            if left:
                facts["map, left out (no coordinates)"] = left.group(1)
            done("map", "ok", t)
    for kind, ext in (("severity", "ttl"), ("map", "html")):  # the scripts name outputs <data stem>_..., the bundle wants <NAME>_...
        f = out / f"{parsed.stem}_{kind}_{rules}.{ext}"
        if f.exists():
            f.replace(out / f.name.replace(parsed.stem, name, 1))
    write_summary()
    return 0 if all(s[1] != "FAILED" for s in steps) else 1


if __name__ == "__main__":
    sys.exit(main())
