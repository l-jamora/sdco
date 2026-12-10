"""State what a condition report's quantification measures and in which unit (GitHub issue #16).

Reads quantifications.csv (quantification, field, unit, code, char1, din_clause) and appends one
marker-delimited block to SDCO.rdf with
- the class :Quantification and one subclass per quantity (:CrackWidth, ...), each with its unit
  (`rdfs:subClassOf [ qudt:hasUnit value unit:MilliM ]`, none for the two channel classes) and the
  M150-Onto field it is recorded in (`:recordedInField`),
- the properties :hasQuantification, :hasLowerValue, :hasUpperValue and the QUDT terms they use
  (referenced, not imported),
- on each code class `rdfs:subClassOf [ :hasQuantification some :CrackWidth ]`: on the main code class
  if the row has no char1 letters, otherwise on each characterization 1 class. The class is resolved
  from its equivalentClass axiom (code + characterization 1 value), not from its name.

The bare decimals m150-onto:hasQuantification1/2 stay as they are. The materialization script turns
them into Quantification nodes; generate_shapes.py derives its plausibility checks from these axioms.

Same block mechanism as generate_char_dependencies.py; run before labels/isDefinedBy/definitions.

Usage:
    python scripts/authoring/generate_quantifications.py --dry-run
    python scripts/authoring/generate_quantifications.py
"""

import argparse
import csv
import re
import sys
from pathlib import Path

from rdflib import OWL, RDF, RDFS, Graph
from rdflib.collection import Collection
from rdflib.term import URIRef

sys.path.insert(0, str(Path(__file__).resolve().parent))
from generate_labels import SDCO_NS  # noqa: E402
from generate_node_codes import insert_before_footer  # noqa: E402

REPO_ROOT = Path(__file__).resolve().parent.parent.parent
CSV_PATH = Path(__file__).resolve().parent / "quantifications.csv"
M150_NS = "https://w3id.org/m150-onto#"

BEGIN_MARKER = "###  ---- BEGIN GENERATED QUANTIFICATIONS (scripts/authoring/generate_quantifications.py -- do not hand-edit) ----"
END_MARKER = "###  ---- END GENERATED QUANTIFICATIONS ----"
_BLOCK_RE = re.compile(r"\n*" + re.escape(BEGIN_MARKER) + r".*?" + re.escape(END_MARKER) + r"\n*", re.DOTALL)

# QUDT unit terms (referenced as individuals, QUDT itself is not imported) and their English labels.
UNITS = {"MilliM": "millimetre", "PERCENT": "percent", "DEG": "degree", "NUM": "number (count)", "PPM": "parts per million"}

SCOPE_NOTE = ("Not the bare decimal of M150-Onto: m150-onto:hasQuantification1 and hasQuantification2 only hold the recorded number. "
              "%s states what that number measures and, where the standard gives one, its unit.")
HEADER = f"""@prefix qudt: <http://qudt.org/schema/qudt/> .
@prefix unit: <http://qudt.org/vocab/unit/> .

qudt:hasUnit rdf:type owl:ObjectProperty .
""" + "".join(f'unit:{u} rdf:type owl:NamedIndividual ; rdfs:label "{lab}"@en .\n' for u, lab in UNITS.items()) + f"""
:recordedInField rdf:type owl:AnnotationProperty ;
    rdfs:comment "On a quantity class: the M150-Onto property (hasQuantification1 or hasQuantification2) that holds its value."@en .

:hasLowerValue rdf:type owl:DatatypeProperty ;
    rdfs:domain :Quantification ;
    rdfs:range xsd:decimal .

:hasUpperValue rdf:type owl:DatatypeProperty ;
    rdfs:domain :Quantification ;
    rdfs:range xsd:decimal ;
    skos:scopeNote "Equal to the lower value for a single value."@en .

:hasQuantification rdf:type owl:ObjectProperty ;
    rdfs:domain <{M150_NS}ConditionReport> ;
    rdfs:range :Quantification ;
    skos:scopeNote "{SCOPE_NOTE % 'This property'}"@en .

:Quantification rdf:type owl:Class ;
    rdfs:comment "A quantity of a condition report, such as a crack width: what is measured, in which unit, with a lower and an upper value."@en ;
    skos:scopeNote "{SCOPE_NOTE % 'This class'}"@en .
"""


def strip_block(text: str) -> str:
    return _BLOCK_RE.sub("\n", text)


def read_rows(path: Path = CSV_PATH) -> list[dict]:
    with open(path, encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f))


def read_clauses(path: Path = CSV_PATH) -> dict[str, str]:
    """quantity class -> its din_clause values joined, in file order, for rdfs:isDefinedBy."""
    out: dict[str, list[str]] = {}
    for r in read_rows(path):
        if r["din_clause"] not in out.setdefault(r["quantification"], []):
            out[r["quantification"]].append(r["din_clause"])
    return {q: "; ".join(c) for q, c in out.items()}


def code_class(g: Graph, code: str, letter: str | None) -> str:
    """Local name of the class defined by code (+ characterization 1 = letter), read from its equivalentClass axiom."""
    found = []
    for cls in g.subjects(RDF.type, OWL.Class):
        if not isinstance(cls, URIRef) or not str(cls).startswith(SDCO_NS):
            continue
        for eq in g.objects(cls, OWL.equivalentClass):
            if letter is None and str(g.value(eq, OWL.hasValue)) == code and str(g.value(eq, OWL.onProperty)) == M150_NS + "hasConditionCode":
                found.append(cls)
            inter = g.value(eq, OWL.intersectionOf)
            if letter is not None and inter is not None:
                members = list(Collection(g, inter))
                if URIRef(SDCO_NS + code) in members and any(
                        str(g.value(m, OWL.onProperty)) == M150_NS + "hasCharacterization1" and str(g.value(m, OWL.hasValue)) == letter
                        for m in members if (m, RDF.type, OWL.Restriction) in g):
                    found.append(cls)
    if len(found) != 1:
        raise ValueError(f"{code} char1={letter}: expected one class, found {[str(c) for c in found]}")
    return str(found[0])[len(SDCO_NS):]


def build_block(g: Graph, rows: list[dict]) -> tuple[str, int]:
    quantities: dict[str, dict] = {}
    axioms = []
    for row in rows:
        q = quantities.setdefault(row["quantification"], {"field": row["field"], "unit": row["unit"]})
        if q != {"field": row["field"], "unit": row["unit"]} or row["field"] not in ("1", "2") or (row["unit"] and row["unit"] not in UNITS):
            raise ValueError(f"{row['quantification']}: inconsistent or unknown field/unit")
        for letter in row["char1"].split() or [None]:
            axioms.append(f":{code_class(g, row['code'], letter)} rdfs:subClassOf [ rdf:type owl:Restriction ; "
                          f"owl:onProperty :hasQuantification ; owl:someValuesFrom :{row['quantification']} ] .")
    classes = []
    for name, q in quantities.items():
        unit = f" ;\n    rdfs:subClassOf [ rdf:type owl:Restriction ; owl:onProperty qudt:hasUnit ; owl:hasValue unit:{q['unit']} ]" if q["unit"] else ""
        note = (' ;\n    skos:scopeNote "The standard states no unit for this value, so SDCO assigns none."@en') if not q["unit"] else ""
        classes.append(f":{name} rdf:type owl:Class ;\n    rdfs:subClassOf :Quantification{unit} ;\n"
                       f"    :recordedInField <{M150_NS}hasQuantification{q['field']}>{note} .")
    body = HEADER + "\n" + "\n".join(classes) + "\n\n" + "\n".join(axioms)
    return BEGIN_MARKER + "\n" + body + "\n" + END_MARKER, len(quantities)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", default=str(REPO_ROOT / "SDCO.rdf"), help="Ontology file to update.")
    parser.add_argument("--csv", default=str(CSV_PATH))
    parser.add_argument("--dry-run", action="store_true", help="Print the block; write nothing.")
    args = parser.parse_args()

    source = Path(args.source)
    base_text = strip_block(source.read_text(encoding="utf-8"))
    g = Graph()
    g.parse(data=base_text, format="turtle")
    block, n = build_block(g, read_rows(Path(args.csv)))
    if args.dry_run:
        print(block)
        print(f"[dry-run] {n} quantity class(es)")
        return 0
    source.write_text(base_text, encoding="utf-8", newline="\n")
    insert_before_footer(source, block)
    print(f"[done] wrote {n} quantity class(es) to {source}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
