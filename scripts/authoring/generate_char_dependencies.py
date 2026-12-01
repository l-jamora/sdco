"""Encode that a characterization 2 class depends on one characterization 1 value.

Reads char_dependencies.csv (code, char1, char2_rule, din_clause) and appends one
marker-delimited block to SDCO.rdf with `:<code>2_<v> rdfs:subClassOf :<code>1_<char1>`
for every char2 class of the code. Since the char1 siblings are disjoint, a report
with that char2 and another char1 value becomes inconsistent. The rule `required`
(char2 required for that char1 value, forbidden for others) is enforced for plain
data by the SHACL shapes (generate_shapes.py); OWL only carries the subclass axioms.

Same block mechanism as generate_labels.py; run before labels/isDefinedBy/definitions.

Usage:
    python scripts/authoring/generate_char_dependencies.py --dry-run
    python scripts/authoring/generate_char_dependencies.py
"""

import argparse
import csv
import re
import sys
from pathlib import Path

from rdflib import OWL, RDF, RDFS, Graph
from rdflib.term import URIRef

sys.path.insert(0, str(Path(__file__).resolve().parent))
from generate_labels import SDCO_NS  # noqa: E402
from generate_node_codes import insert_before_footer  # noqa: E402

REPO_ROOT = Path(__file__).resolve().parent.parent.parent
CSV_PATH = Path(__file__).resolve().parent / "char_dependencies.csv"

BEGIN_MARKER = "###  ---- BEGIN GENERATED CHAR DEPENDENCIES (scripts/generate_char_dependencies.py -- do not hand-edit) ----"
END_MARKER = "###  ---- END GENERATED CHAR DEPENDENCIES ----"
_BLOCK_RE = re.compile(r"\n*" + re.escape(BEGIN_MARKER) + r".*?" + re.escape(END_MARKER) + r"\n*", re.DOTALL)
RULES = {"required"}


def strip_block(text: str) -> str:
    return _BLOCK_RE.sub("\n", text)


def read_rules(path: Path = CSV_PATH) -> list[dict]:
    with open(path, encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f))


def char2_classes(g: Graph, code: str) -> list[str]:
    """Local names of the code's char2 classes (subclasses of the code class named <code>2_*)."""
    parent = URIRef(SDCO_NS + code)
    return sorted(
        str(c)[len(SDCO_NS):] for c in g.subjects(RDFS.subClassOf, parent)
        if isinstance(c, URIRef) and str(c).startswith(SDCO_NS + code + "2_")
    )


def build_block(g: Graph, rules: list[dict]) -> tuple[str, int]:
    lines = []
    for row in rules:
        code, char1 = row["code"], row["char1"]
        if row["char2_rule"] not in RULES:
            raise ValueError(f"{code}: unknown char2_rule {row['char2_rule']!r}")
        for name in (code, f"{code}1_{char1}"):
            if (URIRef(SDCO_NS + name), RDF.type, OWL.Class) not in g:
                raise ValueError(f"{code}: class {name} not in SDCO.rdf")
        subs = char2_classes(g, code)
        if not subs:
            raise ValueError(f"{code}: no char2 classes found")
        lines += [f":{c} rdfs:subClassOf :{code}1_{char1} ." for c in subs]
    return BEGIN_MARKER + "\n" + "\n".join(lines) + "\n" + END_MARKER, len(lines)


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
    block, n = build_block(g, read_rules(Path(args.csv)))
    if args.dry_run:
        print(block)
        print(f"[dry-run] {n} axiom(s)")
        return 0
    source.write_text(base_text, encoding="utf-8", newline="\n")
    insert_before_footer(source, block)
    print(f"[done] wrote {n} char-dependency axiom(s) to {source}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
