"""Materialize object-property findings (Skolemized individuals) from an SDCO source ontology's
someValuesFrom restrictions.

SDCO ontologies model damage codes via owl:equivalentClass (matching literal
condition-report codes) plus rdfs:subClassOf restrictions using owl:someValuesFrom
on object properties. someValuesFrom is an existential restriction: HermiT correctly
classifies individuals into the right damage-code classes, but never invents a
concrete filler individual, so no queryable triple for the filler is ever produced.

By default this script realizes each individual's named damage-code classes via a bounded
SPARQL forward-chaining pass (classify_individuals: every damage code's owl:equivalentClass
axiom is a plain hasValue restriction or a one-level intersection of a base code and one more
restriction -- hasValue, or for the authority-defined X codes an xsd:pattern datatype -- so no DL
reasoner is actually needed to classify them). It then runs a SPARQL CONSTRUCT query that walks from
those named classes through the (already-asserted, untouched) someValuesFrom restrictions to
emit Skolemized triples -- per finding `:ind :hasPipeFabricDamage :ind_hasPipeFabricDamage_CrackFissure`
plus `:ind_hasPipeFabricDamage_CrackFissure a :CrackFissure` (the existential's unnamed individual, given a
deterministic name; the class is never used as an object, which would pun it) -- keeping only the
most-specific filler per (individual, property) pair.
A second query (QUANTIFICATION_QUERY) turns the bare values m150-onto:hasQuantification1/2 into
Quantification nodes (class, unit, lower and upper value) where the code class defines one; the finding
query skips hasQuantification, so the finding counts do not change.
Output goes to a separate derived file; the source ontology file is never modified (checked
via hash before/after).

Pass --reason to use full DL realization (via owlready2) instead, kept only as a correctness
oracle to validate the fast path against. --reasoner picks the reasoner: pellet (default) or
hermit. Pellet 2.3.1 cannot read xsd:pattern, so for it the pattern datatypes are first swapped
for enumerations of the values present in the data (pattern_datatypes_to_enumerations). Pellet is the oracle for full datasets: on the m150-onto example (108 condition reports,
parsed file of 2026-12-03, re-timed 2026-12-05) it realized in 82 s (105 s total) with output
identical to the fast path (0.2 s classification, 23 s total, 159 findings = 318 triples). HermiT is for the small test
fixtures only (tests/test_reasoning.py).

Usage: python scripts/pipeline/materialize_object_properties.py [data.rdf]
(or `make materialize DATA=...`). `data` is a parsed M150-Onto file; it defaults to
../m150-onto/m150-onto-parsed.rdf. The work graph is SDCO.rdf + the data file, with
owl:imports (m150-onto) resolved via the repo's catalog-v001.xml. Output goes to
derived/<data stem>_materialized.rdf. SDCO.rdf and the data file are hash-checked and
never modified.
"""

import argparse
import hashlib
import re
import shutil
import sys
import tempfile
import time
from pathlib import Path
from urllib.parse import unquote, urlparse

from rdflib import OWL, RDF, RDFS, XSD, BNode, Graph, Literal, Namespace, URIRef
from rdflib.collection import Collection

REPO_ROOT = Path(__file__).resolve().parent.parent.parent
DEFAULT_DATA = REPO_ROOT.parent / "m150-onto" / "m150-onto-parsed.rdf"
SDCO = Namespace("https://w3id.org/sdco#")

# Skolemization: someValuesFrom says "there is SOME individual of class ?filler", so the
# materialized triple is `?ind ?prop ?node . ?node a ?filler` with ?node a deterministic IRI
# (not a blank node, so output is reproducible). Using the class itself as object
# (`?ind ?prop ?filler`) would pun the class as an individual and make the property range
# axiom infer `?filler a <range class>`.
#
# NOTE: does *not* require `?ind a owl:NamedIndividual` -- owlready2's RDF/XML
# export drops that explicit triple for individuals on round-trip, which made
# this query silently match nothing against the reasoner-exported graph. The
# type-walk below already anchors ?ind to real individuals (only they carry a
# damage-code rdf:type reachable to a Restriction).
CONSTRUCT_QUERY = """
PREFIX rdf:  <http://www.w3.org/1999/02/22-rdf-syntax-ns#>
PREFIX rdfs: <http://www.w3.org/2000/01/rdf-schema#>
PREFIX owl:  <http://www.w3.org/2002/07/owl#>

CONSTRUCT { ?ind ?prop ?node . ?node a ?filler . }
WHERE {
  # Quantities are QUANTIFICATION_QUERY's, not findings. Subselect: filters them before the slow NOT EXISTS below.
  { SELECT * WHERE {
      ?ind rdf:type/rdfs:subClassOf* ?restr .
      ?restr a owl:Restriction ; owl:onProperty ?prop ; owl:someValuesFrom ?filler .
      FILTER (?prop != <https://w3id.org/sdco#hasQuantification>)
  } }

  FILTER NOT EXISTS {
    ?ind rdf:type/rdfs:subClassOf* ?restr2 .
    ?restr2 a owl:Restriction ; owl:onProperty ?prop ; owl:someValuesFrom ?filler2 .
    ?filler2 rdfs:subClassOf+ ?filler .
    FILTER (?filler2 != ?filler)
  }

  # Skolem IRI for the unnamed individual; the filler is part of the name because one
  # report can carry two fillers on the same property (e.g. BDC: hasTerminationReason).
  # Props and fillers all live in sdco#, so the local name is whatever follows the '#'.
  BIND (IRI(CONCAT(STR(?ind), "_", STRAFTER(STR(?prop), "#"), "_", STRAFTER(STR(?filler), "#"))) AS ?node)
}
"""

# Quantities (issue #16): a code class says `hasQuantification some CrackWidth`; the quantity class says in
# which M150 field it is recorded (recordedInField) and its unit. A node is created only if the report has
# a value in that field. Lower value = that value. Upper value = quantification 2 for a class recorded in
# field 1 when quantification 2 is present and no class recorded in field 2 applies to the report (then it
# is the upper limit of a range); otherwise equal to the lower value. Node IRI as for findings.
QUANTIFICATION_QUERY = """
PREFIX rdf:  <http://www.w3.org/1999/02/22-rdf-syntax-ns#>
PREFIX rdfs: <http://www.w3.org/2000/01/rdf-schema#>
PREFIX owl:  <http://www.w3.org/2002/07/owl#>
PREFIX xsd:  <http://www.w3.org/2001/XMLSchema#>
PREFIX sdco: <https://w3id.org/sdco#>
PREFIX m150: <https://w3id.org/m150-onto#>
PREFIX qudt: <http://qudt.org/schema/qudt/>

CONSTRUCT { ?ind sdco:hasQuantification ?node . ?node a ?q ; qudt:hasUnit ?unit ;
            sdco:hasLowerValue ?lower ; sdco:hasUpperValue ?upper . }
WHERE {
  ?ind rdf:type/rdfs:subClassOf* ?restr .
  ?restr a owl:Restriction ; owl:onProperty sdco:hasQuantification ; owl:someValuesFrom ?q .
  ?q sdco:recordedInField ?field .
  ?ind ?field ?v .
  OPTIONAL { ?q rdfs:subClassOf [ owl:onProperty qudt:hasUnit ; owl:hasValue ?unit ] }
  OPTIONAL {
    ?ind m150:hasQuantification2 ?v2 .
    FILTER (?field = m150:hasQuantification1)
    FILTER NOT EXISTS {
      ?ind rdf:type/rdfs:subClassOf* ?r2 .
      ?r2 a owl:Restriction ; owl:onProperty sdco:hasQuantification ; owl:someValuesFrom ?q2 .
      ?q2 sdco:recordedInField m150:hasQuantification2 .
    }
  }
  BIND (xsd:decimal(STR(?v)) AS ?lower)
  BIND (COALESCE(xsd:decimal(STR(?v2)), ?lower) AS ?upper)
  BIND (IRI(CONCAT(STR(?ind), "_hasQuantification_", STRAFTER(STR(?q), "#"))) AS ?node)
}
"""

# Forward-chaining classification: replaces HermiT for the common case where
# every damage-code class is defined by owl:equivalentClass as either a plain
# hasValue restriction, or an intersection of a base code class with one more
# hasValue restriction, or (authority-defined X codes) with one someValuesFrom
# restriction on an xsd:pattern datatype. All three are simple pattern matches --
# no DL realization needed. Two passes: first *_SIMPLE (data property -> value),
# then *_INTERSECTION and *_PATTERN (rely on rdf:type from pass 1 already being
# in the graph).
CLASSIFY_SIMPLE_UPDATE = """
PREFIX rdf:  <http://www.w3.org/1999/02/22-rdf-syntax-ns#>
PREFIX owl:  <http://www.w3.org/2002/07/owl#>

INSERT { ?ind rdf:type ?cls . }
WHERE {
  ?cls owl:equivalentClass ?restr .
  ?restr a owl:Restriction ; owl:onProperty ?prop ; owl:hasValue ?val .
  ?ind ?prop ?val .
}
"""

CLASSIFY_INTERSECTION_UPDATE = """
PREFIX rdf:  <http://www.w3.org/1999/02/22-rdf-syntax-ns#>
PREFIX owl:  <http://www.w3.org/2002/07/owl#>

INSERT { ?ind rdf:type ?cls . }
WHERE {
  ?cls owl:equivalentClass ?inter .
  ?inter owl:intersectionOf ?list .
  ?list rdf:rest*/rdf:first ?base .
  ?list rdf:rest*/rdf:first ?restr .
  ?restr a owl:Restriction ; owl:onProperty ?prop ; owl:hasValue ?val .
  FILTER (?base != ?restr)
  ?ind rdf:type ?base .
  ?ind ?prop ?val .
}
"""


# XSD patterns are implicitly anchored, so the value must match the whole pattern.
CLASSIFY_PATTERN_UPDATE = """
PREFIX rdf:  <http://www.w3.org/1999/02/22-rdf-syntax-ns#>
PREFIX owl:  <http://www.w3.org/2002/07/owl#>
PREFIX xsd:  <http://www.w3.org/2001/XMLSchema#>

INSERT { ?ind rdf:type ?cls . }
WHERE {
  ?cls owl:equivalentClass ?inter .
  ?inter owl:intersectionOf ?list .
  ?list rdf:rest*/rdf:first ?base .
  ?list rdf:rest*/rdf:first ?restr .
  ?restr a owl:Restriction ; owl:onProperty ?prop ;
         owl:someValuesFrom/owl:withRestrictions/rdf:rest*/rdf:first/xsd:pattern ?pat .
  FILTER (?base != ?restr)
  ?ind rdf:type ?base .
  ?ind ?prop ?val .
  FILTER REGEX(STR(?val), CONCAT("^(?:", ?pat, ")$"))
}
"""

PATTERN_DATATYPES = """
PREFIX rdf:  <http://www.w3.org/1999/02/22-rdf-syntax-ns#>
PREFIX owl:  <http://www.w3.org/2002/07/owl#>
PREFIX xsd:  <http://www.w3.org/2001/XMLSchema#>
SELECT ?dt ?prop ?pat WHERE {
  ?restr a owl:Restriction ; owl:onProperty ?prop ; owl:someValuesFrom ?dt .
  ?dt owl:withRestrictions/rdf:rest*/rdf:first/xsd:pattern ?pat .
}
"""


def classify_individuals(g: Graph) -> None:
    """Forward-chaining replacement for HermiT realization: adds rdf:type
    triples for every equivalentClass hasValue / intersection / pattern
    shape, in-place. Bounded fixpoint (2 passes: simple, then the intersection
    and pattern rules, since those read the base type a simple rule just added)."""
    g.update(CLASSIFY_SIMPLE_UPDATE)
    g.update(CLASSIFY_INTERSECTION_UPDATE)
    g.update(CLASSIFY_PATTERN_UPDATE)


def pattern_datatypes_to_enumerations(g: Graph) -> None:
    """In place: replace each xsd:pattern datatype in a someValuesFrom restriction by an
    owl:oneOf datatype of the values of that property in g matching the pattern, plus "X" so
    the list is never empty. Pellet 2.3.1 throws on xsd:pattern; the enumeration classifies
    the individuals at hand identically."""
    for dt, prop, pat in list(g.query(PATTERN_DATATYPES)):
        vals = {str(v) for v in g.objects(None, prop) if re.fullmatch(str(pat), str(v))} | {"X"}
        node = g.value(dt, OWL.withRestrictions)
        while node != RDF.nil:  # drop the facet list and its facet nodes
            g.remove((g.value(node, RDF.first), None, None))
            nxt = g.value(node, RDF.rest)
            g.remove((node, None, None))
            node = nxt
        g.remove((dt, OWL.onDatatype, None))
        g.remove((dt, OWL.withRestrictions, None))
        head = BNode()
        Collection(g, head, [Literal(v) for v in sorted(vals)])
        g.add((dt, OWL.oneOf, head))


def sha256_of(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def parse_any(path: Path) -> Graph:
    """Parse an ontology file whose serialization (turtle vs RDF/XML) may not match
    its .rdf extension -- some files in this project are Protege turtle exports
    saved with a .rdf extension, others are genuine RDF/XML."""
    g = Graph()
    try:
        g.parse(str(path), format="xml")
    except Exception:
        g = Graph()
        g.parse(str(path), format="turtle")
    # RDF 1.1: "x" and "x"^^xsd:string are the same term, but rdflib treats them as
    # distinct, so an xsd:string-typed hasConditionCode never joins against SDCO's
    # plain-literal owl:hasValue restrictions. Normalize on load.
    for s, p, o in list(g.triples((None, None, None))):
        if isinstance(o, Literal) and o.datatype == XSD.string:
            g.remove((s, p, o))
            g.add((s, p, Literal(str(o), lang=o.language)))
    return g


def convert_to_owlxml(src: Path, dst_owl: Path) -> Graph:
    g = parse_any(src)
    g.serialize(destination=str(dst_owl), format="xml")
    return g


def file_uri_to_path(uri: str) -> Path:
    parsed = urlparse(uri)
    path = unquote(parsed.path)
    if len(path) > 2 and path[0] == "/" and path[2] == ":":
        path = path[1:]  # strip leading slash before a Windows drive letter
    return Path(path)


def load_catalog(catalog_path: Path) -> dict:
    import xml.etree.ElementTree as ET

    if not catalog_path.exists():
        return {}
    ns = {"c": "urn:oasis:names:tc:entity:xmlns:xml:catalog"}
    root = ET.parse(catalog_path).getroot()
    mapping = {}
    for uri_el in root.findall("c:uri", ns):
        name, uri = uri_el.get("name"), uri_el.get("uri")
        if name and uri and name not in mapping:
            path = file_uri_to_path(uri)
            mapping[name] = path if path.is_absolute() else catalog_path.parent / path
    return mapping


def stage_imports(graph: Graph, catalog_map: dict, tmp_dir: Path, visited: set) -> None:
    """Copy owl:imports targets into tmp_dir under a filename matching their IRI's
    last path segment, so owlready2's own import resolution finds them locally
    instead of trying to fetch them over the network. Recurses into each staged
    ontology's own imports."""
    for imp in graph.objects(None, OWL.imports):
        imp_iri = str(imp)
        if imp_iri in visited:
            continue
        visited.add(imp_iri)

        local_file = catalog_map.get(imp_iri)
        if not local_file or not local_file.exists():
            print(
                f"[warn] cannot resolve import <{imp_iri}> via catalog; "
                "owlready2 will try to fetch it over the network",
                file=sys.stderr,
            )
            continue

        basename = imp_iri.rstrip("/#").rsplit("/", 1)[-1]
        dst = tmp_dir / f"{basename}.owl"
        imp_graph = parse_any(local_file)
        imp_graph.serialize(destination=str(dst), format="xml")

        stage_imports(imp_graph, catalog_map, tmp_dir, visited)


def run_reasoner(tmp_dir: Path, owl_filename: str, reasoner: str = "pellet"):
    import owlready2

    owlready2.onto_path.append(str(tmp_dir))
    onto = owlready2.get_ontology(owl_filename).load()
    sync = {"pellet": owlready2.sync_reasoner_pellet, "hermit": owlready2.sync_reasoner_hermit}[reasoner]
    with onto:
        sync(infer_property_values=True)
    inconsistent = list(owlready2.default_world.inconsistent_classes())
    if inconsistent:
        raise RuntimeError(f"Ontology inconsistent after reasoning: {inconsistent}")
    return onto


def export_and_reload(onto, dst_owl: Path) -> Graph:
    onto.save(file=str(dst_owl), format="rdfxml")
    g = Graph()
    g.parse(str(dst_owl), format="xml")
    return g


def build_merged_graph(source: Path, catalog_map: dict) -> Graph:
    """Parse source plus every owl:imports target (recursively, via the
    catalog) into one merged rdflib Graph -- the input classify_individuals
    and the CONSTRUCT query need, without invoking owlready2/HermiT at all."""
    merged = parse_any(source)
    visited: set = set()

    def recurse(g: Graph) -> None:
        for imp in list(g.objects(None, OWL.imports)):
            imp_iri = str(imp)
            if imp_iri in visited:
                continue
            visited.add(imp_iri)
            local_file = catalog_map.get(imp_iri)
            if not local_file or not local_file.exists():
                print(
                    f"[warn] cannot resolve import <{imp_iri}> via catalog; skipping",
                    file=sys.stderr,
                )
                continue
            imp_graph = parse_any(local_file)
            for t in imp_graph:
                merged.add(t)
            recurse(imp_graph)

    recurse(merged)
    return merged


def named_types_persisted(source_graph: Graph, reasoned_graph: Graph) -> bool:
    """True if HermiT's inferred rdf:type triples for named individuals survived
    the owlready2 export/reload round-trip: checks generically for any inferred
    rdf:type triple (on a named individual) that wasn't already asserted in the
    source."""
    asserted = {(s, o) for s, _, o in source_graph.triples((None, RDF.type, None)) if isinstance(o, URIRef)}
    reasoned = {(s, o) for s, _, o in reasoned_graph.triples((None, RDF.type, None)) if isinstance(o, URIRef)}
    return len(reasoned - asserted) > 0


def build_fallback_graph(onto, src: Path) -> Graph:
    import owlready2

    g = parse_any(src)

    for ind in onto.individuals():
        ind_uri = URIRef(ind.iri)
        for t in ind.INDIRECT_is_a:
            if isinstance(t, owlready2.Restriction):
                continue
            if isinstance(t, owlready2.ThingClass):
                g.add((ind_uri, RDF.type, URIRef(t.iri)))
    return g


def warn_functional_property_conflicts(triples, source_graph: Graph) -> None:
    functional_props = {s for s in source_graph.subjects(RDF.type, OWL.FunctionalProperty)}

    by_ind_prop = {}
    for s, p, o in triples:
        if p in functional_props:
            by_ind_prop.setdefault((s, p), set()).add(o)

    for (ind, prop), fillers in by_ind_prop.items():
        if len(fillers) > 1:
            print(
                f"[warn] functional property {prop} has multiple fillers for {ind}: "
                f"{sorted(str(f) for f in fillers)}",
                file=sys.stderr,
            )


def build_output_graph(triples, data: Path, output_iri: str, reasoner_used: str) -> Graph:
    out = Graph()
    out.bind("", SDCO)
    out.bind("owl", OWL)
    out.bind("qudt", Namespace("http://qudt.org/schema/qudt/"))

    output_node = URIRef(output_iri)
    out.add((output_node, RDF.type, OWL.Ontology))
    out.add((output_node, OWL.imports, URIRef("https://w3id.org/sdco")))
    out.add((output_node, RDFS.label, Literal("SDCO materialized object-property triples (DERIVED)")))
    out.add(
        (
            output_node,
            RDFS.comment,
            Literal(
                f"Auto-generated by scripts/pipeline/materialize_object_properties.py via {reasoner_used} "
                "+ SPARQL CONSTRUCT. DO NOT HAND-EDIT -- regenerate with: "
                f"make materialize DATA={data.name}. "
                f"Source: SDCO.rdf + {data.name}."
            ),
        )
    )

    for s, p, o in triples:
        out.add((s, p, o))
    return out


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "data",
        nargs="?",
        default=str(DEFAULT_DATA),
        help="Parsed M150-Onto file whose individuals are materialized (default: %(default)s).",
    )
    parser.add_argument(
        "--output",
        default=None,
        help="Output path. Defaults to derived/<data stem>_materialized.rdf",
    )
    parser.add_argument(
        "--format",
        choices=["xml", "turtle"],
        default="xml",
        help="Output serialization (default: xml / RDF-XML).",
    )
    parser.add_argument("--tmp-dir", default=None)
    parser.add_argument("--keep-tmp", action="store_true")
    parser.add_argument("--force-fallback", action="store_true")
    parser.add_argument(
        "--reason",
        action="store_true",
        help="Use full DL realization instead of the default forward-chaining "
        "classifier. Slower; kept as a correctness oracle to validate the fast path.",
    )
    parser.add_argument(
        "--reasoner",
        choices=("pellet", "hermit"),
        default="pellet",
        help="DL reasoner for --reason (default: pellet, the oracle for full datasets; "
        "hermit is for the small test fixtures only).",
    )
    args = parser.parse_args()

    sdco = REPO_ROOT / "SDCO.rdf"
    data = Path(args.data)
    ext = "rdf" if args.format == "xml" else "ttl"
    output = Path(args.output) if args.output else REPO_ROOT / "derived" / f"{data.stem}_materialized.{ext}"
    output.parent.mkdir(parents=True, exist_ok=True)

    catalog_map = load_catalog(REPO_ROOT / "catalog-v001.xml")

    hashes_before = {p: sha256_of(p) for p in (sdco, data)}

    tmp_dir = Path(args.tmp_dir) if args.tmp_dir else Path(tempfile.mkdtemp(prefix="sdco_materialize_"))
    tmp_dir.mkdir(parents=True, exist_ok=True)

    try:
        merged = build_merged_graph(sdco, catalog_map)
        for t in build_merged_graph(data, catalog_map):
            merged.add(t)

        if args.reason:
            # One self-contained file for the reasoner: imports are already merged in.
            merged.remove((None, OWL.imports, None))
            if args.reasoner == "pellet":
                pattern_datatypes_to_enumerations(merged)
            t0 = time.perf_counter()
            merged_src = tmp_dir / "merged.ttl"
            merged.serialize(destination=str(merged_src), format="turtle")
            owl_path = tmp_dir / f"{data.stem}.owl"
            source_graph = convert_to_owlxml(merged_src, owl_path)
            print(f"[phase] convert: {time.perf_counter() - t0:.1f}s")

            t0 = time.perf_counter()
            onto = run_reasoner(tmp_dir, owl_path.name, args.reasoner)
            print(f"[phase] {args.reasoner} reason: {time.perf_counter() - t0:.1f}s")

            t0 = time.perf_counter()
            reasoned_owl_path = tmp_dir / "reasoned.owl"
            reasoned_graph = export_and_reload(onto, reasoned_owl_path)
            print(f"[phase] export+reload: {time.perf_counter() - t0:.1f}s")

            use_fallback = args.force_fallback or not named_types_persisted(source_graph, reasoned_graph)
            if use_fallback:
                print("[verify] path B (fallback: Python-synthesized named-class rdf:type triples)")
                work_graph = build_fallback_graph(onto, merged_src)
            else:
                print("[verify] path A (reasoner-exported graph)")
                work_graph = reasoned_graph
        else:
            t0 = time.perf_counter()
            work_graph = merged
            classify_individuals(work_graph)
            print(f"[phase] classify: {time.perf_counter() - t0:.1f}s")
            source_graph = work_graph

        t0 = time.perf_counter()
        result = work_graph.query(CONSTRUCT_QUERY)
        triples = sorted(result, key=lambda t: (str(t[0]), str(t[1]), str(t[2])))
        print(f"[phase] construct: {time.perf_counter() - t0:.1f}s")

        t0 = time.perf_counter()
        q_triples = sorted(work_graph.query(QUANTIFICATION_QUERY), key=lambda t: (str(t[0]), str(t[1]), str(t[2])))
        print(f"[phase] quantifications: {time.perf_counter() - t0:.1f}s")

        warn_functional_property_conflicts(triples, source_graph)

        reasoner_used = f"{args.reasoner} (owlready2)" if args.reason else "forward-chaining classify_individuals()"
        output_iri = f"https://w3id.org/sdco/materialized/{data.stem}"
        out = build_output_graph(triples + q_triples, data, output_iri, reasoner_used)
        out.serialize(destination=str(output), format=args.format)

        print(f"[done] {len(triples) // 2} findings = {len(triples)} triples")  # two triples per finding
        print(f"[done] {len(set(out.subjects(SDCO.hasLowerValue, None)))} quantifications = {len(q_triples)} triples")
        print(f"[done] wrote {len(triples) + len(q_triples)} triples to {output}")
    finally:
        if not args.keep_tmp:
            shutil.rmtree(tmp_dir, ignore_errors=True)

    for p, h in hashes_before.items():
        if sha256_of(p) != h:
            raise RuntimeError(f"{p} was modified by this script -- this must never happen")

    return 0


if __name__ == "__main__":
    sys.exit(main())
