"""Write an @de rdfs:label for every SDCO class and property that has an @en label, as one
marker-delimited block at the end of SDCO.rdf (GitHub issue #14).

Base terms (taxonomy classes, categories, properties) come from the reviewed CSV
labels_de.csv (German edition of DIN EN 13508-2; labels only, no definitions). Code classes
(those with an equivalentClass) are composed like the English labels by generate_labels.compose():
"BAB (Rissbildung)", "BAB Charakterisierung 1=A (Oberflaechenriss)", from the German base terms.

Same block mechanism as the other generators: the block is stripped before parsing, so a re-run is
idempotent and no existing line of SDCO.rdf is edited. Fails when a term has no German base term
or the CSV has rows for terms that no longer exist.

Usage:
    python scripts/authoring/generate_labels_de.py --dry-run
    python scripts/authoring/generate_labels_de.py
"""

import argparse
import csv
import re
import sys
from pathlib import Path

from rdflib import OWL, RDF, RDFS, Graph
from rdflib.term import URIRef

sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "pipeline"))
from build_explainer import label_en, local_name  # noqa: E402
from generate_labels import REPO_ROOT, SDCO_NS, _esc, compose  # noqa: E402
from generate_node_codes import insert_before_footer  # noqa: E402

BEGIN_MARKER = "###  ---- BEGIN GENERATED LABELS DE (scripts/authoring/generate_labels_de.py -- do not hand-edit) ----"
END_MARKER = "###  ---- END GENERATED LABELS DE ----"
_BLOCK_RE = re.compile(r"\n*" + re.escape(BEGIN_MARKER) + r".*?" + re.escape(END_MARKER) + r"\n*", re.DOTALL)
CHAR_FMT = "Charakterisierung {n}"


def strip_block(text: str) -> str:
    return _BLOCK_RE.sub("\n", text)


def read_csv(path: Path) -> dict[str, str]:
    with open(path, newline="", encoding="utf-8") as f:
        return {r["sdco_name"]: r["label_de"] for r in csv.DictReader(f)}


def compose_de(g: Graph, cls: URIRef, base: dict[str, str]) -> str:
    def fillers(g_, c):
        out = [base[local_name(g_.value(r, OWL.someValuesFrom))]
               for r in g_.objects(c, RDFS.subClassOf)
               if g_.value(r, OWL.someValuesFrom) is not None and g_.value(r, OWL.onProperty) != URIRef(SDCO_NS + "hasQuantification")]
        return "; ".join(out) if out else None

    if list(g.objects(cls, OWL.equivalentClass)):
        return compose(g, cls, char_fmt=CHAR_FMT, filler_of=fillers)
    return base[local_name(cls)]


def terms(g: Graph) -> list[URIRef]:
    types = (OWL.Class, OWL.ObjectProperty, OWL.DatatypeProperty, OWL.AnnotationProperty)
    found = {s for t in types for s in g.subjects(RDF.type, t)
             if isinstance(s, URIRef) and str(s).startswith(SDCO_NS) and label_en(g, s) is not None}
    return sorted(found, key=local_name)


def build_block(g: Graph, base: dict[str, str]) -> tuple[str, int]:
    ts = terms(g)
    code = {local_name(t) for t in ts if list(g.objects(t, OWL.equivalentClass))}
    names = {local_name(t) for t in ts} - code
    missing, extra = sorted(names - base.keys()), sorted(base.keys() - names)
    if missing or extra:
        raise SystemExit(f"labels_de.csv out of sync: missing {missing[:10]}, unknown {extra[:10]}")
    lines = [f':{local_name(t)} rdfs:label "{_esc(compose_de(g, t, base))}"@de .' for t in ts]
    return BEGIN_MARKER + "\n" + "\n".join(lines) + "\n" + END_MARKER, len(lines)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", default=str(REPO_ROOT / "SDCO.rdf"))
    parser.add_argument("--csv", default=str(REPO_ROOT / "scripts" / "authoring" / "labels_de.csv"))
    parser.add_argument("--dry-run", action="store_true", help="Print the block; write nothing.")
    args = parser.parse_args()

    source = Path(args.source)
    base_text = strip_block(source.read_text(encoding="utf-8"))
    g = Graph()
    g.parse(data=base_text, format="turtle")
    block, n = build_block(g, read_csv(Path(args.csv)))
    if args.dry_run:
        print(block)
        print(f"[dry-run] {n} German label(s)")
        return 0
    source.write_text(base_text, encoding="utf-8", newline="\n")
    insert_before_footer(source, block)
    print(f"[done] wrote {n} German label(s) to {source}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
