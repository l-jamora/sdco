"""Derive SHACL shapes from SDCO.rdf and (optionally) validate parsed M150 data.

For every main code class (plain hasValue equivalentClass on m150-onto:hasConditionCode)
the allowed hasCharacterization1/2 values are collected from its characterization
subclasses (intersection axioms `( :CODE [hasCharacterizationN hasValue "V"] )`).
Each main code gets a NodeShape (sh:targetClass :CODE) with `sh:in` over those values,
or `sh:maxCount 0` if the code has no characterization N. One more shape on
m150-onto:ConditionReport requires exactly one hasConditionCode from the main codes.

For codes listed in scripts/authoring/char_dependencies.csv (char2 required when char1 has
the given value, forbidden otherwise) the code's NodeShape also gets two sh:sparql constraints.

Literals are emitted plain (as in SDCO's hasValue restrictions). parse_any() normalizes
xsd:string data literals to plain on load, so validation sees matching RDF terms.

Usage:
    python scripts/pipeline/generate_shapes.py                    # write derived/sdco_shapes.ttl
    python scripts/pipeline/generate_shapes.py --validate DATA    # classify DATA, run pySHACL
"""

import argparse
import csv
import sys
from collections import Counter
from pathlib import Path

from rdflib import RDF, SH, BNode, Graph, Literal, Namespace, URIRef
from rdflib.collection import Collection

sys.path.insert(0, str(Path(__file__).resolve().parent))
from materialize_object_properties import classify_individuals, parse_any  # noqa: E402

REPO_ROOT = Path(__file__).resolve().parent.parent.parent
M150 = Namespace("https://l-jamora.github.io/m150-onto#")
SDCO = Namespace("https://l-jamora.github.io/sdco#")
DEPENDENCIES_CSV = REPO_ROOT / "scripts" / "authoring" / "char_dependencies.csv"
DEFAULT_DATA = REPO_ROOT.parent / "m150-onto" / "m150-onto-parsed.rdf"

MAIN_CODES = """
PREFIX owl: <http://www.w3.org/2002/07/owl#>
PREFIX m150: <https://l-jamora.github.io/m150-onto#>
SELECT ?cls ?val WHERE {
  ?cls owl:equivalentClass [ a owl:Restriction ; owl:onProperty m150:hasConditionCode ; owl:hasValue ?val ] .
}
"""

CHAR_VALUES = """
PREFIX rdf: <http://www.w3.org/1999/02/22-rdf-syntax-ns#>
PREFIX owl: <http://www.w3.org/2002/07/owl#>
SELECT ?base ?prop ?val WHERE {
  ?cls owl:equivalentClass ?inter .
  ?inter owl:intersectionOf ?list .
  ?list rdf:rest*/rdf:first ?base .
  ?list rdf:rest*/rdf:first ?restr .
  ?restr a owl:Restriction ; owl:onProperty ?prop ; owl:hasValue ?val .
  FILTER (?base != ?restr)
}
"""


# {char1}/{rule} placeholders; STR() makes xsd:string and plain literals compare equal.
DEPENDENCY_PREFIXES = "PREFIX m150: <https://l-jamora.github.io/m150-onto#> "
MISSING_CHAR2 = DEPENDENCY_PREFIXES + (
    'SELECT $this ?path ?value WHERE { $this m150:hasCharacterization1 ?value . FILTER (STR(?value) = "%s") '
    "FILTER NOT EXISTS { $this m150:hasCharacterization2 ?c2 } BIND (m150:hasCharacterization2 AS ?path) }")
FORBIDDEN_CHAR2 = DEPENDENCY_PREFIXES + (
    'SELECT $this ?path ?value WHERE { $this m150:hasCharacterization2 ?value . '
    'FILTER NOT EXISTS { $this m150:hasCharacterization1 ?c1 . FILTER (STR(?c1) = "%s") } '
    "BIND (m150:hasCharacterization2 AS ?path) }")


def add_dependency_constraints(sh: Graph, codes: dict) -> None:
    with open(DEPENDENCIES_CSV, encoding="utf-8", newline="") as f:
        for row in csv.DictReader(f):
            cls = SDCO[row["code"]]
            assert cls in codes, f"{row['code']} in char_dependencies.csv is not a main code"
            shape = SDCO[f"{row['code']}Shape"]
            for query, msg in (
                (MISSING_CHAR2, f"{row['code']} with characterization 1 = {row['char1']} requires characterization 2"),
                (FORBIDDEN_CHAR2, f"{row['code']} allows characterization 2 only with characterization 1 = {row['char1']}"),
            ):
                c = BNode()
                sh.add((shape, SH.sparql, c))
                sh.add((c, SH.message, Literal(msg)))
                sh.add((c, SH.select, Literal(query % row["char1"])))


def build_shapes(sdco: Graph) -> Graph:
    codes = {cls: val for cls, val in sdco.query(MAIN_CODES)}
    allowed = {cls: {1: set(), 2: set()} for cls in codes}
    for base, prop, val in sdco.query(CHAR_VALUES):
        if base in allowed and str(prop).startswith(str(M150) + "hasCharacterization"):
            allowed[base][int(str(prop)[-1])].add(val)

    sh = Graph()
    for p, ns in (("sh", SH), ("sdco", SDCO), ("m150", M150)):
        sh.bind(p, ns)

    for cls in sorted(codes, key=str):
        shape = SDCO[f"{str(cls).rsplit('#', 1)[-1]}Shape"]
        sh.add((shape, RDF.type, SH.NodeShape))
        sh.add((shape, SH.targetClass, cls))
        for n in (1, 2):
            ps = BNode()
            sh.add((shape, SH.property, ps))
            sh.add((ps, SH.path, M150[f"hasCharacterization{n}"]))
            if allowed[cls][n]:
                head = BNode()
                Collection(sh, head, sorted(allowed[cls][n], key=str))
                sh.add((ps, SH["in"], head))
            else:
                sh.add((ps, SH.maxCount, Literal(0)))

    add_dependency_constraints(sh, codes)

    shape = SDCO.ConditionReportCodeShape
    ps = BNode()
    sh.add((shape, RDF.type, SH.NodeShape))
    sh.add((shape, SH.targetClass, M150.ConditionReport))
    sh.add((shape, SH.property, ps))
    sh.add((ps, SH.path, M150.hasConditionCode))
    sh.add((ps, SH.minCount, Literal(1)))
    sh.add((ps, SH.maxCount, Literal(1)))
    head = BNode()
    Collection(sh, head, sorted(codes.values(), key=str))
    sh.add((ps, SH["in"], head))
    return sh


def validate(sdco: Graph, shapes: Graph, data: Graph):
    """Classify data (typing reports with their code class), run pySHACL.
    Returns (conforms, results_graph, data_graph)."""
    from pyshacl import validate as shacl_validate
    g = Graph()
    for t in (*sdco, *data):
        g.add(t)
    classify_individuals(g)
    conforms, results, _ = shacl_validate(g, shacl_graph=shapes, inference="none")
    return conforms, results, g


def summarize(results: Graph, data: Graph) -> str:
    n_reports = len(set(data.subjects(RDF.type, M150.ConditionReport)))
    rows = list(results.subjects(RDF.type, SH.ValidationResult))
    kinds = Counter()
    examples = {}
    for r in rows:
        key = (str(results.value(r, SH.sourceConstraintComponent)).rsplit("#", 1)[-1],
               str(results.value(r, SH.resultPath)).rsplit("#", 1)[-1])
        kinds[key] += 1
        examples.setdefault(key, (str(results.value(r, SH.focusNode)).rsplit("#", 1)[-1], results.value(r, SH.value)))
    out = [f"{n_reports} condition reports checked, {len(rows)} violation(s)"]
    for (comp, path), n in kinds.most_common():
        out.append(f"  {n:4d}  {comp} on {path}  e.g. {examples[(comp, path)]}")
    return "\n".join(out)


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--validate", metavar="DATA", nargs="?", const=str(DEFAULT_DATA), help="Validate a parsed M150 file instead of only writing shapes.")
    ap.add_argument("--output", default=str(REPO_ROOT / "derived" / "sdco_shapes.ttl"))
    args = ap.parse_args()

    sdco = parse_any(REPO_ROOT / "SDCO.rdf")
    shapes = build_shapes(sdco)
    out = Path(args.output)
    out.parent.mkdir(parents=True, exist_ok=True)
    shapes.serialize(out, format="turtle")
    print(f"[done] {len(list(shapes.subjects(RDF.type, SH.NodeShape)))} shapes -> {out}")
    if args.validate:
        conforms, results, g = validate(sdco, shapes, parse_any(Path(args.validate)))
        print(summarize(results, g))
    return 0


if __name__ == "__main__":
    sys.exit(main())
