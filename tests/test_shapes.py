"""Tier 1: generated SHACL shapes flag invalid code/characterization combinations.

Expected results are written by hand from the code tables in SDCO.rdf (see the
fixture header), not produced by generate_shapes.py.
"""

from rdflib import RDF, SH, BNode, Graph, Literal, URIRef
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
    assert len(list(shapes.subjects(RDF.type, SH.NodeShape))) == 208  # 94 (80 main codes + ConditionReport + 13 char1-conditional DIN requirement shapes) + 72 quantity shapes (31 main codes + 41 char1 classes) + 42 quantity Info shapes
    conforms, results, _ = validate(sdco_graph, shapes, parse_any(FIXTURE))

    got = {}
    for r in results.subjects(SH.resultSeverity, SH.Violation):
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
@prefix m150: <https://w3id.org/m150-onto#> .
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
           for r in results.subjects(SH.resultSeverity, SH.Violation)}
    assert not conforms
    assert got == {"bad_missing_char2": "hasCharacterization2", "bad_forbidden_char2": "hasCharacterization2"}, got


# Expected by hand from DIN EN 13508-2 8.1.3/8.2: BAH and BBC define characterization 1, BDB (general remark) has none.
WARN_DATA = """
@prefix m150: <https://w3id.org/m150-onto#> .
@prefix ex: <http://example.org/> .
ex:warn_bah a m150:ConditionReport ; m150:hasConditionCode "BAH" .
ex:warn_bbc a m150:ConditionReport ; m150:hasConditionCode "BBC" .
ex:ok_bah a m150:ConditionReport ; m150:hasConditionCode "BAH" ; m150:hasCharacterization1 "A" .
ex:ok_bdb a m150:ConditionReport ; m150:hasConditionCode "BDB" .
"""


def test_missing_char1_is_a_warning_not_a_violation(sdco_graph):
    data = Graph().parse(data=WARN_DATA, format="turtle")
    conforms, results, _ = validate(sdco_graph, build_shapes(sdco_graph), data)
    got = {str(results.value(r, SH.focusNode)).removeprefix(EX): (results.value(r, SH.resultSeverity), str(results.value(r, SH.resultPath)).rsplit("#", 1)[-1])
           for r in results.subjects(SH.resultPath, M150.hasCharacterization1)}
    assert conforms  # warnings only
    assert got == {"warn_bah": (SH.Warning, "hasCharacterization1"), "warn_bbc": (SH.Warning, "hasCharacterization1")}, got


# Expected by hand from DIN EN 13508-2 Tables 4, 7 and 10 (quantification / circumferential location rows):
# BAB quantification required, clock recommended; BAD quantification only for char1 C (dropped invert);
# BAM char1 A one position (shall), B/C start and finish; BAI quantification only when the seal is not a
# ring (Z), start/finish for a ring (A); DAR quantification only for char1 G/H; BDF quantification where
# available (recommended), no clock; BDB has neither. Clock "00" = no position (M150 placeholder).
REQ_DATA = """
@prefix m150: <https://w3id.org/m150-onto#> .
@prefix ex: <http://example.org/> .
ex:bab_complete a m150:ConditionReport ; m150:hasConditionCode "BAB" ; m150:hasCharacterization1 "B" ; m150:hasQuantification1 2.0 ; m150:hasPositionFrom "03" .
ex:bab_bare a m150:ConditionReport ; m150:hasConditionCode "BAB" ; m150:hasCharacterization1 "B" .
ex:bab_clock00 a m150:ConditionReport ; m150:hasConditionCode "BAB" ; m150:hasCharacterization1 "B" ; m150:hasQuantification1 2.0 ; m150:hasPositionFrom "00" .
ex:bad_c a m150:ConditionReport ; m150:hasConditionCode "BAD" ; m150:hasCharacterization1 "C" ; m150:hasPositionFrom "06" .
ex:bad_a a m150:ConditionReport ; m150:hasConditionCode "BAD" ; m150:hasCharacterization1 "A" ; m150:hasPositionFrom "06" .
ex:bam_a a m150:ConditionReport ; m150:hasConditionCode "BAM" ; m150:hasCharacterization1 "A" ; m150:hasPositionFrom "12" .
ex:bam_b a m150:ConditionReport ; m150:hasConditionCode "BAM" ; m150:hasCharacterization1 "B" ; m150:hasPositionFrom "12" ; m150:hasPositionTo "00" .
ex:bai_ring a m150:ConditionReport ; m150:hasConditionCode "BAI" ; m150:hasCharacterization1 "A" ; m150:hasCharacterization2 "D" ; m150:hasPositionFrom "04" ; m150:hasPositionTo "08" .
ex:bai_other a m150:ConditionReport ; m150:hasConditionCode "BAI" ; m150:hasCharacterization1 "Z" ; m150:hasPositionFrom "06" .
ex:dar_g a m150:ConditionReport ; m150:hasConditionCode "DAR" ; m150:hasCharacterization1 "G" .
ex:dar_c a m150:ConditionReport ; m150:hasConditionCode "DAR" ; m150:hasCharacterization1 "C" .
ex:bdf a m150:ConditionReport ; m150:hasConditionCode "BDF" ; m150:hasCharacterization1 "A" .
ex:bdb a m150:ConditionReport ; m150:hasConditionCode "BDB" .
"""


def test_din_quantification_and_clock_requirements(sdco_graph):
    data = Graph().parse(data=REQ_DATA, format="turtle")
    conforms, results, _ = validate(sdco_graph, build_shapes(sdco_graph), data)
    def path(r):  # BDF/DDF: either quantification is enough, so the path is an sh:alternativePath (blank node)
        p = results.value(r, SH.resultPath)
        return "either quantification" if isinstance(p, BNode) else str(p).rsplit("#", 1)[-1]

    got = {(str(results.value(r, SH.focusNode)).removeprefix(EX), path(r),
            str(results.value(r, SH.resultSeverity)).rsplit("#", 1)[-1]) for r in results.subjects(RDF.type, SH.ValidationResult)}
    assert conforms  # warnings and infos only
    assert got == {
        ("bab_bare", "hasQuantification1", "Warning"), ("bab_bare", "hasPositionFrom", "Info"),
        ("bab_clock00", "hasPositionFrom", "Info"),
        ("bad_c", "hasQuantification1", "Warning"),
        ("bam_b", "hasPositionTo", "Warning"),
        ("bai_other", "hasQuantification1", "Warning"),
        ("dar_g", "hasQuantification1", "Warning"),
        ("bdf", "either quantification", "Info"),
    }, got


def test_code_requirements_csv_is_well_formed(sdco_graph):
    import csv
    from generate_shapes import MAIN_CODES, REQUIREMENTS_CSV
    codes = {str(v) for _, v in sdco_graph.query(MAIN_CODES)}
    with open(REQUIREMENTS_CSV, encoding="utf-8", newline="") as f:
        rows = list(csv.DictReader(f))
    for r in rows:
        assert r["code"] in codes, r
        assert r["field"] in ("quantification", "quantification_any", "clock", "clock_start_finish") and r["level"] in ("required", "recommended"), r
        assert r["din_clause"].startswith(("Table 4,", "Table 5,", "Table 6,", "Table 7,", "Table 1")), r
    assert len({(r["code"], r["field"], r["char1"]) for r in rows}) == len(rows), "duplicate row"


# Expected by hand from DIN EN 13508-2: only BCD, BCE, DCG, DCO let the employing authority define X-prefixed values
# in characterization 1; YY (cannot be observed) is allowed wherever characterization 1 exists (BDE already has a YY
# class of its own, BDB has no characterization 1). Authority values and YY are Infos, anything else a Violation.
OPEN_DATA = """
@prefix m150: <https://w3id.org/m150-onto#> .
@prefix ex: <http://example.org/> .
ex:xp_bcd a m150:ConditionReport ; m150:hasConditionCode "BCD" ; m150:hasCharacterization1 "XP" .
ex:xp_bce a m150:ConditionReport ; m150:hasConditionCode "BCE" ; m150:hasCharacterization1 "XP" .
ex:xa_dcg a m150:ConditionReport ; m150:hasConditionCode "DCG" ; m150:hasCharacterization1 "XA" .
ex:xa_dco a m150:ConditionReport ; m150:hasConditionCode "DCO" ; m150:hasCharacterization1 "XA" .
ex:xa_bab a m150:ConditionReport ; m150:hasConditionCode "BAB" ; m150:hasCharacterization1 "XA" .
ex:y_bdc a m150:ConditionReport ; m150:hasConditionCode "BDC" ; m150:hasCharacterization1 "Y" .
ex:yy_bab a m150:ConditionReport ; m150:hasConditionCode "BAB" ; m150:hasCharacterization1 "YY" .
ex:yy_bde a m150:ConditionReport ; m150:hasConditionCode "BDE" ; m150:hasCharacterization1 "YY" .
ex:yy_bdb a m150:ConditionReport ; m150:hasConditionCode "BDB" ; m150:hasCharacterization1 "YY" .
ex:ax_bcd a m150:ConditionReport ; m150:hasConditionCode "BCD" ; m150:hasCharacterization1 "AX" .
ex:x_char2_dcg a m150:ConditionReport ; m150:hasConditionCode "DCG" ; m150:hasCharacterization1 "A" ; m150:hasCharacterization2 "X" .
"""


def test_authority_defined_values_and_yy_in_characterization_1(sdco_graph):
    data = Graph().parse(data=OPEN_DATA, format="turtle")
    conforms, results, _ = validate(sdco_graph, build_shapes(sdco_graph), data)
    got = {(str(results.value(r, SH.focusNode)).removeprefix(EX), str(results.value(r, SH.resultPath)).rsplit("#", 1)[-1],
            str(results.value(r, SH.resultSeverity)).rsplit("#", 1)[-1])
           for r in results.subjects(RDF.type, SH.ValidationResult)
           if str(results.value(r, SH.resultPath)).rsplit("#", 1)[-1].startswith("hasCharacterization")}  # not the quantification/clock hints
    assert got == {
        ("xp_bcd", "hasCharacterization1", "Info"), ("xp_bce", "hasCharacterization1", "Info"),
        ("xa_dcg", "hasCharacterization1", "Info"), ("xa_dco", "hasCharacterization1", "Info"),
        ("xa_bab", "hasCharacterization1", "Violation"),
        ("y_bdc", "hasCharacterization1", "Violation"),
        ("yy_bab", "hasCharacterization1", "Info"),
        ("ax_bcd", "hasCharacterization1", "Violation"),  # the pattern is anchored: X must come first
        ("yy_bdb", "hasCharacterization1", "Violation"),
        ("x_char2_dcg", "hasCharacterization2", "Violation"),
    }, got
    assert not conforms
