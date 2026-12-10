"""Give every SDCO term (class or property) that has no description a
skos:definition@en, composed only from SDCO's own data: names, rdfs:labels,
equivalentClass / subClassOf / someValuesFrom axioms, domain, range and
subPropertyOf. Appended to SDCO.rdf as one marker-delimited block after the
generated label and isDefinedBy blocks. Never reads the standard and never
reuses rdfs:comment text, so no DIN EN 13508-2 wording can leak in.

Write policy and idempotency as in generate_labels.py: fill gaps, never
overwrite. A term that already has rdfs:comment, skos:definition or
dcterms:description outside the block is skipped; the prior block is stripped
before parsing; output is sorted. Only terms in the sdco# namespace are
defined. Do NOT round-trip SDCO.rdf through rdflib. Adds the skos: prefix
declaration to the header if missing.

Templates (first match wins): main code class, characterization class,
observation class (target of a someValuesFrom restriction), category class
(has subclasses), other class, property.

Usage:
    python scripts/authoring/generate_definitions.py --dry-run
    python scripts/authoring/generate_definitions.py
"""

import argparse
import re
import sys
from pathlib import Path

from rdflib import OWL, RDF, RDFS, Graph
from rdflib.collection import Collection
from rdflib.namespace import DCTERMS, SKOS
from rdflib.term import URIRef

sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "pipeline"))
from build_explainer import label_en, humanize, local_name  # noqa: E402
from generate_labels import SDCO_NS, _char_restriction, _esc  # noqa: E402
from generate_node_codes import insert_before_footer  # noqa: E402

REPO_ROOT = Path(__file__).resolve().parent.parent.parent

BEGIN_MARKER = "###  ---- BEGIN GENERATED DEFINITIONS (scripts/generate_definitions.py -- do not hand-edit) ----"
END_MARKER = "###  ---- END GENERATED DEFINITIONS ----"
_BLOCK_RE = re.compile(
    r"\n*" + re.escape(BEGIN_MARKER) + r".*?" + re.escape(END_MARKER) + r"\n*",
    re.DOTALL,
)
SKOS_PREFIX = "@prefix skos: <http://www.w3.org/2004/02/skos/core#> ."
ORDINAL = {"1": "first", "2": "second", "3": "third"}
MAX_LIST = 6


def strip_block(text: str) -> str:
    """Remove a previously generated definitions block; no-op if none present."""
    return _BLOCK_RE.sub("\n", text)


def ensure_skos_prefix(text: str) -> str:
    """Add the skos: prefix after the dcterms: prefix line if the file lacks it."""
    if re.search(r"^@prefix skos:", text, re.M):
        return text
    return re.sub(r"^(@prefix dcterms:.*\n)", r"\1" + SKOS_PREFIX + "\n", text, count=1, flags=re.M)


def _label(g: Graph, x) -> str:
    return str(label_en(g, x) or humanize(local_name(x)))


def _lc(text: str) -> str:
    """Lowercase each word's first letter unless it is an abbreviation (2+ capitals)."""
    return " ".join(w if sum(c.isupper() for c in w) > 1 else w[:1].lower() + w[1:] for w in text.split(" "))


def _a(text: str) -> str:
    t = _lc(text)
    if t.endswith("s") and not t.endswith("ss"):  # plural or mass noun ("roots")
        return t
    return ("an " if t[:1] in "aeiou" else "a ") + t


def _join(items: list[str]) -> str:
    return items[0] if len(items) == 1 else ", ".join(items[:-1]) + " and " + items[-1]


def _capped(items: list[str]) -> str:
    if len(items) > MAX_LIST:
        return ", ".join(items[:MAX_LIST]) + f" and {len(items) - MAX_LIST} more"
    return _join(items)


def code_of(g: Graph, cls) -> str | None:
    """The hasConditionCode value of cls's plain equivalentClass restriction."""
    for eq in g.objects(cls, OWL.equivalentClass):
        if (eq, RDF.type, OWL.Restriction) in g:
            prop, val = g.value(eq, OWL.onProperty), g.value(eq, OWL.hasValue)
            if prop is not None and str(prop).endswith("hasConditionCode") and val is not None:
                return str(val)
    return None


def _records(g: Graph, cls) -> str | None:
    """'the class Fissure (fissure) through the property hasPipeFabricDamage', one part per direct someValuesFrom restriction."""
    parts = []
    for r in g.objects(cls, RDFS.subClassOf):
        filler, prop = g.value(r, OWL.someValuesFrom), g.value(r, OWL.onProperty)
        if filler is not None and prop is not None:
            parts.append(f"the class {local_name(filler)} ({_lc(_label(g, filler))}) through the property {local_name(prop)}")
    return _join(sorted(parts)) if parts else None


def _parents(g: Graph, cls) -> list:
    return sorted((p for p in g.objects(cls, RDFS.subClassOf) if isinstance(p, URIRef)), key=local_name)


def _pointers(g: Graph, cls) -> list[str]:
    """Local names of classes with a direct someValuesFrom restriction on cls."""
    return sorted(
        {local_name(c) for r in g.subjects(OWL.someValuesFrom, cls)
         for c in g.subjects(RDFS.subClassOf, r) if isinstance(c, URIRef)}
    )


SDCO_NS_Q = URIRef(SDCO_NS + "Quantification")


def compose_quantity(g: Graph, cls: URIRef, codes: list[str]) -> str:
    """'Quantity of a condition report: the crack width, unit millimetre, recorded in hasQuantification1. Recorded for the codes BAB, ...'"""
    unit = next((g.value(r, OWL.hasValue) for r in g.objects(cls, RDFS.subClassOf)
                 if (r, RDF.type, OWL.Restriction) in g and g.value(r, OWL.onProperty) is not None
                 and str(g.value(r, OWL.onProperty)).endswith("hasUnit")), None)
    field = str(g.value(cls, URIRef(SDCO_NS + "recordedInField"))).rsplit("#", 1)[-1]
    text = f"Quantity of a condition report: the {_lc(_label(g, cls))}, " + (
        f"unit {_lc(_label(g, unit))}" if unit is not None else "with no unit stated by the standard") + f", recorded in {field}."
    return text + (f" Recorded for the {'code' if len(codes) == 1 else 'codes'} {_capped(codes)}." if codes else "")


def compose_class(g: Graph, cls: URIRef) -> str:
    code = code_of(g, cls)
    if code is not None:  # main code class
        text = f"Condition report recorded with the main code {code} of DIN EN 13508-2."
        parents = _parents(g, cls)
        rec = _records(g, cls)
        if parents:
            text += f" It belongs to the category {_join([_lc(_label(g, p)) for p in parents])}"
            text += f" and is linked to {rec}." if rec else "."
        elif rec:
            text += f" It is linked to {rec}."
        return text

    for eq in g.objects(cls, OWL.equivalentClass):  # characterization class
        inter = g.value(eq, OWL.intersectionOf)
        if inter is None:
            continue
        members = list(Collection(g, inter))
        base = next((m for m in members if isinstance(m, URIRef)), None)
        char = next((c for c in (_char_restriction(g, m) for m in members) if c), None)
        if base is not None and char is not None:
            n, v = char
            is_open = any((m, OWL.someValuesFrom, None) in g for m in members)  # pattern slot: any value starting with v
            text = (f"Condition report with the main code {code_of(g, base) or local_name(base)} "
                    f"whose {ORDINAL.get(n, n + 'th')} characterization {'starts with' if is_open else 'is'} {v}.")
            rec = _records(g, cls)
            return text + (f" It is linked to {rec}." if rec else "")

    pointers = _pointers(g, cls)
    parents = _parents(g, cls)
    if (cls, RDFS.subClassOf, SDCO_NS_Q) in g:  # quantity class: what it measures, unit, codes
        return compose_quantity(g, cls, pointers)
    subs = sorted((s for s in g.subjects(RDFS.subClassOf, cls) if isinstance(s, URIRef)), key=local_name)
    if pointers:  # observation class
        noun = "code" if len(pointers) == 1 else "codes"
        return f"Observation recorded by the {noun} {_capped(pointers)}."
    if subs:  # category class
        coded = [s for s in subs if code_of(g, s)]
        if len(coded) == len(subs):
            names = [code_of(g, s) for s in subs]
            ex = next((s for s in subs if _records(g, s)), None)
            text = f"Category of SDCO grouping the main codes {_capped(names)}"
            if ex is not None:
                text += f", e.g. {code_of(g, ex)} for {_a(_label(g, g.value(next(r for r in g.objects(ex, RDFS.subClassOf) if g.value(r, OWL.someValuesFrom) is not None), OWL.someValuesFrom)))}"
            return text + "."
        return f"Category of SDCO grouping {_capped([_lc(_label(g, s)) for s in subs])}."
    if parents:
        return f"Class of SDCO that refines {_join([_lc(_label(g, p)) for p in parents])}."
    return "Class of the SDCO vocabulary."


def compose_property(g: Graph, prop: URIRef) -> str:
    dom, rng = g.value(prop, RDFS.domain), g.value(prop, RDFS.range)
    fillers = sorted({_label(g, f) for r in g.subjects(OWL.onProperty, prop)
                      for f in g.objects(r, OWL.someValuesFrom) if isinstance(f, URIRef)})
    left = _a(_label(g, dom)) if dom is not None else "a condition report"
    right = (_a(_label(g, rng)) if rng is not None
             else f"observation classes such as {_join([_lc(x) for x in fillers[:3]])}" if fillers
             else "a related individual")
    text = f"Property linking {left} to {right}."
    parents = sorted((p for p in g.objects(prop, RDFS.subPropertyOf)
                      if isinstance(p, URIRef) and (p, RDF.type, None) in g), key=local_name)
    if parents:
        text += f" Subproperty of {_join([_lc(_label(g, p)) for p in parents])}."
    return text


def build_block(g: Graph) -> tuple[str, int, int]:
    def has_desc(s):
        return any(g.value(s, p) is not None for p in (RDFS.comment, SKOS.definition, DCTERMS.description))

    def declared(types):
        return {s for t in types for s in g.subjects(RDF.type, t)
                if isinstance(s, URIRef) and str(s).startswith(SDCO_NS)}

    classes = declared([OWL.Class])
    props = declared([OWL.ObjectProperty, OWL.DatatypeProperty, OWL.AnnotationProperty])
    lines, skipped = [], 0
    for term in sorted(classes | props, key=local_name):
        if has_desc(term):
            skipped += 1
            continue
        text = compose_property(g, term) if term in props else compose_class(g, term)
        lines.append(f':{local_name(term)} skos:definition "{_esc(text)}"@en .')
    block = BEGIN_MARKER + "\n" + "\n".join(lines) + "\n" + END_MARKER
    return block, len(lines), skipped


def count_foreign_undescribed(g: Graph) -> int:
    types = (OWL.Class, OWL.ObjectProperty, OWL.DatatypeProperty, OWL.AnnotationProperty)
    return sum(
        1 for s in {s for t in types for s in g.subjects(RDF.type, t)}
        if isinstance(s, URIRef) and not str(s).startswith(SDCO_NS)
        and not any(g.value(s, p) is not None for p in (RDFS.comment, SKOS.definition, DCTERMS.description))
    )


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", default=str(REPO_ROOT / "SDCO.rdf"), help="Ontology file to update.")
    parser.add_argument("--dry-run", action="store_true", help="Print the block; write nothing.")
    args = parser.parse_args()

    source = Path(args.source)
    base_text = strip_block(source.read_text(encoding="utf-8"))
    g = Graph()
    g.parse(data=base_text, format="turtle")
    block, n_added, n_skipped = build_block(g)
    foreign = count_foreign_undescribed(g)

    if args.dry_run:
        print(block)
        print(f"[dry-run] {n_added} definition(s) to add, {n_skipped} term(s) already described, "
              f"{foreign} foreign declared term(s) left undescribed")
        return 0

    source.write_text(ensure_skos_prefix(base_text), encoding="utf-8", newline="\n")
    insert_before_footer(source, block)
    print(f"[done] wrote {n_added} definition(s) to {source}; {n_skipped} term(s) already described; "
          f"{foreign} foreign declared term(s) left undescribed")
    return 0


if __name__ == "__main__":
    sys.exit(main())
