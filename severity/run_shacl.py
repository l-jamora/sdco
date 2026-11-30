"""Thin runner: data + SDCO.rdf -> classify_individuals() -> pyshacl (SHACL-AF rules) -> sev: triples.
Run: uv run python severity/run_shacl.py [data.rdf] [--rules NAME] [--out-dir DIR]. Rule logic lives in
SDCO-severity-shapes.ttl (inputs, crack length) plus shapes_<rules>.ttl (generated rows)."""
import argparse
import sys
import time
from pathlib import Path

import pyshacl
from rdflib import Graph
from rdflib.namespace import SH

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "scripts" / "pipeline"))
from materialize_object_properties import DEFAULT_DATA, REPO_ROOT, classify_individuals, parse_any  # noqa: E402

SEV = "https://l-jamora.github.io/sdco/severity#"
SHAPES = HERE / "SDCO-severity-shapes.ttl"


def shapes_graph(rules: str) -> Graph:
    f = HERE / f"shapes_{rules}.ttl"
    if not f.exists():
        sys.exit(f"missing {f}: run `uv run python severity/generate_shapes.py --rules {rules}`")
    return Graph().parse(SHAPES) + Graph().parse(f)


def apply_shacl(g: Graph, rules: str = "illustrative"):
    """classify_individuals() then the SHACL-AF rules in place; returns (conforms, report_graph)."""
    classify_individuals(g)
    conforms, report_graph, _ = pyshacl.validate(
        g, shacl_graph=shapes_graph(rules), advanced=True, inplace=True, allow_warnings=True)
    return conforms, report_graph


def run(data: Path, rules: str = "illustrative", out_dir: Path = HERE / "derived", quiet: bool = False):
    g = parse_any(REPO_ROOT / "SDCO.rdf")
    g += parse_any(data)
    t0 = time.perf_counter()
    classify_individuals(g)
    t_classify = time.perf_counter() - t0
    before = set(g)
    t0 = time.perf_counter()
    conforms, report_graph = apply_shacl(g, rules)  # classify again is a no-op (already classified)
    t_shacl = time.perf_counter() - t0
    out = Graph()
    out.bind("sev", SEV)
    for t in set(g) - before:
        out.add(t)
    out_dir.mkdir(parents=True, exist_ok=True)
    dest = out_dir / f"{data.stem}_severity_{rules}.ttl"
    out.serialize(destination=str(dest), format="turtle")
    if not quiet:
        gaps = sorted(str(o) for o in report_graph.objects(None, SH.resultMessage))
        print(f"input gaps (SHACL violations): {len(gaps)}" + "".join(f"\n  - {m}" for m in sorted(set(gaps))))
        print(f"classify {t_classify:.2f}s, pyshacl {t_shacl:.2f}s; wrote {dest} ({len(out)} triples)")
    return g, out, conforms, report_graph


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("data", nargs="?", default=str(DEFAULT_DATA))
    ap.add_argument("--rules", default="illustrative")
    ap.add_argument("--out-dir", default=str(HERE / "derived"))
    a = ap.parse_args()
    run(Path(a.data), a.rules, Path(a.out_dir))
