"""Tier 1: generated SHACL shapes flag invalid code/characterization combinations.

Expected results are written by hand from the code tables in SDCO.rdf (see the
fixture header), not produced by generate_shapes.py.
"""

from rdflib import RDF, SH, Graph, Literal, URIRef
from rdflib.namespace import XSD

from generate_shapes import M150, build_shapes, validate
from materialize_object_properties import parse_any

from conftest import FIXTURE_PATH

FIXTURE = FIXTURE_PATH.parent / "test_shape_reports.ttl"
EX = "http://example.org/"


def test_shapes_flag_exactly_the_invalid_reports(sdco_graph):
    raw = Graph().parse(FIXTURE, format="turtle")
    assert any(isinstance(o, Literal) and o.datatype == XSD.string for o in raw.objects()), \
        "fixture must contain xsd:string literals"

    shapes = build_shapes(sdco_graph)
    assert len(list(shapes.subjects(RDF.type, SH.NodeShape))) == 81  # 80 main codes + ConditionReport
    conforms, results, _ = validate(sdco_graph, shapes, parse_any(FIXTURE))

    got = {}
    for r in results.subjects(RDF.type, SH.ValidationResult):
        focus = str(results.value(r, SH.focusNode)).removeprefix(EX)
        got.setdefault(focus, []).append(str(results.value(r, SH.resultPath)).rsplit("#", 1)[-1])

    assert not conforms
    assert got == {
        "bad_char1_value": ["hasCharacterization1"],
        "bad_char2_not_allowed": ["hasCharacterization2"],
        "bad_unknown_code": ["hasConditionCode"],
        "bad_two_codes": ["hasConditionCode"],
    }, got


DEP_DATA = """
@prefix m150: <https://l-jamora.github.io/m150-onto#> .
@prefix ex: <http://example.org/> .
ex:ok_bad_b a m150:ConditionReport ; m150:hasConditionCode "BAD" ; m150:hasCharacterization1 "B" ; m150:hasCharacterization2 "A" .
ex:ok_bad_a a m150:ConditionReport ; m150:hasConditionCode "BAD" ; m150:hasCharacterization1 "A" .
ex:ok_bai_a a m150:ConditionReport ; m150:hasConditionCode "BAI" ; m150:hasCharacterization1 "A" ; m150:hasCharacterization2 "C" .
ex:ok_bak a m150:ConditionReport ; m150:hasConditionCode "BAK" ; m150:hasCharacterization1 "A" .
ex:bad_missing_char2 a m150:ConditionReport ; m150:hasConditionCode "DAD" ; m150:hasCharacterization1 "B" .
ex:bad_forbidden_char2 a m150:ConditionReport ; m150:hasConditionCode "BAD" ; m150:hasCharacterization1 "A" ; m150:hasCharacterization2 "A" .
"""


def test_char2_dependencies(sdco_graph):
    data = Graph().parse(data=DEP_DATA, format="turtle")
    conforms, results, _ = validate(sdco_graph, build_shapes(sdco_graph), data)
    got = {str(results.value(r, SH.focusNode)).removeprefix(EX): str(results.value(r, SH.resultPath)).rsplit("#", 1)[-1]
           for r in results.subjects(RDF.type, SH.ValidationResult)}
    assert not conforms
    assert got == {"bad_missing_char2": "hasCharacterization2", "bad_forbidden_char2": "hasCharacterization2"}, got
