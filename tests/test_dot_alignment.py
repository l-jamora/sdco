"""Tier 1 checks of the optional DOT alignment module sdco-dot.ttl (rdflib only)."""

from pathlib import Path

from rdflib import OWL, RDF, RDFS, Graph, URIRef

REPO = Path(__file__).resolve().parent.parent
SDCO_NS = "https://w3id.org/sdco#"
DOT_NS = "https://w3id.org/dot#"

# from https://w3id.org/dot 0.8, checked 2026-12-08
DOT_08_CLASSES = {
    URIRef(DOT_NS + n)
    for n in (
        "Causation ClassifiedDamage Damage DamageArea DamageElement DamagePattern Defect "
        "Description Documentation ExternalResource Inspection Inspector StructuralDamage "
        "UnclassifiedDamage"
    ).split()
}


def _module() -> Graph:
    return Graph().parse(REPO / "sdco-dot.ttl", format="turtle")


def test_every_sdco_subject_is_a_declared_sdco_class(sdco_graph):
    for s in set(_module().subjects()):
        if str(s).startswith(SDCO_NS):
            assert (s, RDF.type, OWL.Class) in sdco_graph, s


def test_only_known_dot_08_classes_are_used():
    used = {t for t in _module().all_nodes() if isinstance(t, URIRef) and str(t).startswith(DOT_NS)}
    assert used and used <= DOT_08_CLASSES, used - DOT_08_CLASSES


def test_sdco_to_dot_links_are_only_subclass_of():
    g = _module()
    preds = {p for s, p, o in g if str(s).startswith(SDCO_NS) and str(o).startswith(DOT_NS)}
    assert preds == {RDFS.subClassOf}, preds
