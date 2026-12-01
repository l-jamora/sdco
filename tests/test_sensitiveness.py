"""Tier 1 sensitiveness (Gomez-Perez) tests: mutation checks that the structural
tests actually detect small deliberate defects. Each case copies the SDCO graph,
applies one defect, and asserts the existing test passes on the real graph and
raises AssertionError on the mutated one. Test functions are called as-is."""

import inspect

import pytest
from rdflib import OWL, RDF, RDFS, XSD, Graph, Literal, Namespace, URIRef

import test_structure as ts
from conftest import get_defined_classes

SDCO = Namespace("https://l-jamora.github.io/sdco#")


def _copy(g):
    c = Graph()
    for t in g:
        c.add(t)
    return c


def _val_restriction(g, cls):
    """The hasValue restriction node inside cls's equivalentClass (plain or intersection)."""
    return next(r for r, _ in g.query(
        "SELECT ?r ?v WHERE { <%s> owl:equivalentClass ?e . ?e (owl:intersectionOf/rdf:rest*/rdf:first)? ?r . "
        "?r owl:hasValue ?v }" % cls, initNs={"owl": OWL, "rdf": RDF}))


def _first_intersection(g):
    return next(r["cls"] for r in get_defined_classes(g) if r["kind"] == "intersection")


def _drop_disjointness(g, classes):
    for a in classes:
        for s, o in list(g.subject_objects(OWL.disjointWith)):
            if a in (s, o):
                g.remove((s, OWL.disjointWith, o))
        for grp in list(g.subjects(RDF.type, OWL.AllDisjointClasses)):
            if a in set(g.items(g.value(grp, OWL.members))):
                g.remove((grp, RDF.type, OWL.AllDisjointClasses))


def m_bbc_points_to_bbb(g):
    g.set((_val_restriction(g, SDCO.BBC), OWL.hasValue, Literal("BBB")))


def m_char_value_vs_name(g):
    r = _val_restriction(g, _first_intersection(g))
    g.set((r, OWL.hasValue, Literal("ZZZ")))


def m_sibling_disjointness_removed(g):
    fam = next(r for r in get_defined_classes(g) if r["kind"] == "intersection")
    _drop_disjointness(g, [fam["cls"]])


def m_class_without_label(g):
    g.remove((SDCO.BAB, RDFS.label, None))


def m_property_without_domain_range(g):
    p = next(p for p in g.subjects(RDF.type, OWL.ObjectProperty)
             if str(p).startswith(str(SDCO)) and g.value(p, RDFS.domain) is not None
             and not list(g.objects(p, RDFS.subPropertyOf)))
    g.remove((p, RDFS.domain, None))
    g.remove((p, RDFS.range, None))


def m_observation_subclass_not_disjoint(g):
    sub = next(s for s in g.subjects(RDFS.subClassOf, SDCO.Observation) if isinstance(s, URIRef))
    _drop_disjointness(g, [sub])


def m_typed_code_literal(g):
    r = _val_restriction(g, SDCO.BAB)
    g.set((r, OWL.hasValue, Literal("BAB", datatype=XSD.string)))


def m_code_loses_category(g):
    g.remove((SDCO.BAB, RDFS.subClassOf, None))


def m_dangling_filler(g):
    filler = next(f for _, f in g.query(ts.SOME_VALUES_FROM_QUERY) if str(f).startswith(str(SDCO)))
    g.remove((filler, RDF.type, OWL.Class))


CASES = [
    ("test_no_duplicate_definitions", m_bbc_points_to_bbb),                        # BBC->"BBB" defect
    ("test_characterization_class_name_matches_its_value", m_char_value_vs_name),  # BAI1_Z/BBB_Z defect
    ("test_sibling_characterizations_are_pairwise_disjoint", m_sibling_disjointness_removed),  # BCA1 defect
    ("test_every_sdco_class_has_a_label", m_class_without_label),
    ("test_every_object_property_has_domain_and_range", m_property_without_domain_range),
    ("test_observation_subclasses_are_pairwise_disjoint", m_observation_subclass_not_disjoint),
    ("test_codes_are_plain_literals", m_typed_code_literal),
    ("test_every_code_reaches_a_category", m_code_loses_category),
    ("test_no_dangling_object_property_references", m_dangling_filler),
]


def _run(name, graph):
    fn = getattr(ts, name)
    args = {"sdco_graph": graph, "defined_classes": get_defined_classes(graph)}
    fn(**{k: args[k] for k in inspect.signature(fn).parameters})


@pytest.mark.parametrize("name,mutate", CASES, ids=[c[1].__name__ for c in CASES])
def test_mutation_is_detected(sdco_graph, name, mutate):
    _run(name, sdco_graph)  # passes on the real graph
    mutated = _copy(sdco_graph)
    mutate(mutated)
    assert set(mutated) != set(sdco_graph), "mutation was a no-op"
    with pytest.raises(AssertionError):
        _run(name, mutated)
