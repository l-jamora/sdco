"""Issue #16: what a condition report's quantification measures, in which unit.

TABLE is written by hand from the approved design (.claude/plans/2026-12-10_quantification-design.md),
not read from quantifications.csv, SDCO.rdf or the output of the generator. Tier 1 except the last test
(HermiT, marker `reasoner`).
"""

import shutil
import tempfile
from decimal import Decimal
from pathlib import Path

import pytest
from rdflib import OWL, RDF, RDFS, SH, XSD, BNode, Graph, Literal, Namespace, URIRef

from generate_shapes import build_shapes, validate
from materialize_object_properties import (
    CONSTRUCT_QUERY,
    QUANTIFICATION_QUERY,
    classify_individuals,
    convert_to_owlxml,
    load_catalog,
    run_reasoner,
    stage_imports,
)

M150 = Namespace("https://w3id.org/m150-onto#")
SDCO = Namespace("https://w3id.org/sdco#")
QUDT = Namespace("http://qudt.org/schema/qudt/")
UNIT = Namespace("http://qudt.org/vocab/unit/")
EX = "http://example.org/"
REPO = Path(__file__).resolve().parent.parent

# quantity class -> (unit or None, field, [(code, characterization 1 letters; "" = the main code class)])
TABLE = {
    "CrackWidth": ("MilliM", 1, [("BAB", ""), ("DAB", ""), ("BAK", "I"), ("DAK", "I"), ("BAL", "G"), ("DAL", "G")]),
    "CrossSectionReduction": ("PERCENT", 1, [("BAI", "Z"), ("DAI", "Z"), ("BAK", "ADEZ"), ("DAK", "ADEZ"), ("BAL", "CEZ"),
                                             ("DAL", "CEZ"), ("BBA", ""), ("BBB", ""), ("BBD", ""), ("BBE", "")]),
    "DimensionReduction": ("PERCENT", 1, [("BAA", ""), ("DAA", "")]),
    "BreakLength": ("MilliM", 1, [("BAC", ""), ("DAC", "")]),
    "InvertDropDepth": ("MilliM", 1, [("BAD", "C")]),
    "MissingMortarDepth": ("MilliM", 1, [("BAE", ""), ("DAE", "")]),
    "RelativeIntrusionLength": ("PERCENT", 1, [("BAG", "")]),
    "IntrusionLength": ("MilliM", 1, [("DAG", "")]),
    "DisplacementLength": ("MilliM", 1, [("BAJ", "AB"), ("DAJ", "ABC")]),
    "DisplacementAngle": ("DEG", 1, [("BAJ", "C")]),
    "BulgeDepth": ("MilliM", 1, [("BAK", "F"), ("DAK", "F")]),
    "HoleLength": ("MilliM", 1, [("BAK", "J"), ("DAK", "J"), ("BAL", "ABDF"), ("DAL", "ABDF")]),
    "DefectiveStepCount": ("NUM", 1, [("DAQ", "")]),
    "CoverLevelDifference": ("MilliM", 1, [("DAR", "GH")]),
    "RelativeDepositDepth": ("PERCENT", 1, [("BBC", "")]),
    "DepositDepth": ("MilliM", 1, [("DBC", "")]),
    "DepositThickness": ("MilliM", 1, [("DBB", "")]),
    "ObstacleDimension": ("MilliM", 1, [("DBE", "")]),
    "AnimalCount": ("NUM", 1, [("BBH", ""), ("DBH", "")]),
    "ConnectionHeight": ("MilliM", 1, [("BCA", ""), ("DCG", "")]),
    "ConnectionWidth": ("MilliM", 2, [("BCA", ""), ("DCG", "")]),
    "DeviationAngle": ("DEG", 1, [("BCC", "")]),
    "ChannelWidth": (None, 1, [("DCI", "")]),
    "ChannelHeight": (None, 2, [("DCI", "")]),
    "CrossSectionLength": ("MilliM", 1, [("DCO", "")]),
    "CrossSectionWidth": ("MilliM", 2, [("DCO", "")]),
    "RelativeWaterLevel": ("PERCENT", 1, [("BDD", ""), ("BDE", ""), ("DDE", "")]),
    "GasPercentage": ("PERCENT", 1, [("BDF", ""), ("DDF", "")]),
    "GasConcentration": ("PPM", 2, [("BDF", ""), ("DDF", "")]),
}


def add_report(g, name, code, char1=None, q1=None, q2=None):
    r = URIRef(EX + name)
    g.add((r, RDF.type, M150.ConditionReport))
    g.add((r, M150.hasConditionCode, Literal(code)))
    if char1:
        g.add((r, M150.hasCharacterization1, Literal(char1)))
    for prop, v in ((M150.hasQuantification1, q1), (M150.hasQuantification2, q2)):
        if v is not None:
            g.add((r, prop, Literal(Decimal(str(v)), datatype=XSD.decimal)))


def quantities(sdco_graph, data):
    """report local name -> sorted [(class, unit, lower, upper)] from the quantification query over SDCO + data."""
    g = Graph()
    for t in (*sdco_graph, *data):
        g.add(t)
    classify_individuals(g)
    out = g.query(QUANTIFICATION_QUERY).graph
    found = {}
    for ind, _, node in out.triples((None, SDCO.hasQuantification, None)):
        (cls,) = [str(c).rsplit("#", 1)[1] for c in out.objects(node, RDF.type)]
        unit = out.value(node, QUDT.hasUnit)
        found.setdefault(str(ind).removeprefix(EX), []).append(
            (cls, str(unit).rsplit("/", 1)[1] if unit else None,
             out.value(node, SDCO.hasLowerValue).toPython(), out.value(node, SDCO.hasUpperValue).toPython()))
    return {k: sorted(v) for k, v in found.items()}


def test_every_row_and_letter_of_the_table(sdco_graph):
    data, expected = Graph(), {}
    for q, (unit, field, rows) in TABLE.items():
        for code, letters in rows:
            for letter in letters or [None]:
                name = f"{q}_{code}_{letter}"
                add_report(data, name, code, letter, **{f"q{field}": 7.5})
                expected[name] = [(q, unit, Decimal("7.5"), Decimal("7.5"))]
    assert len(expected) == 78  # counted by hand from the table
    assert quantities(sdco_graph, data) == expected


def test_ranges_second_values_and_no_quantity(sdco_graph):
    d = Graph()
    add_report(d, "range", "BAB", q1=2, q2=5)                       # quantification 2 = upper limit
    add_report(d, "range_letter", "BAK", "I", q1=1.5, q2=2.5)
    add_report(d, "bca", "BCA", q1=100, q2=60)                      # BCA: 2 is the width, no range
    add_report(d, "bca_width_only", "BCA", q2=60)
    add_report(d, "bdf_ppm_only", "BDF", q2=300)
    add_report(d, "bdf_both", "BDF", q1=5, q2=300)
    add_report(d, "dci", "DCI", q1=3, q2=4)                         # no unit
    add_report(d, "yy", "BAK", "YY", q1=5)                          # meaning unknown
    add_report(d, "no_quantity_letter", "BAK", "B", q1=5)           # BAK B: SDCO defines none
    add_report(d, "no_quantity_code", "BAF", q1=5)
    add_report(d, "no_value", "BAB")
    add_report(d, "no_value_letter", "BAK", "I")
    add_report(d, "bak_i_second_only", "BAK", "I", q2=9)            # no value in the recorded field, no node
    D = Decimal
    assert quantities(sdco_graph, d) == {
        "range": [("CrackWidth", "MilliM", D("2"), D("5"))],
        "range_letter": [("CrackWidth", "MilliM", D("1.5"), D("2.5"))],
        "bca": [("ConnectionHeight", "MilliM", D("100"), D("100")), ("ConnectionWidth", "MilliM", D("60"), D("60"))],
        "bca_width_only": [("ConnectionWidth", "MilliM", D("60"), D("60"))],
        "bdf_ppm_only": [("GasConcentration", "PPM", D("300"), D("300"))],
        "bdf_both": [("GasConcentration", "PPM", D("300"), D("300")), ("GasPercentage", "PERCENT", D("5"), D("5"))],
        "dci": [("ChannelHeight", None, D("4"), D("4")), ("ChannelWidth", None, D("3"), D("3"))],
    }


def test_findings_do_not_change(sdco_graph):
    d = Graph()
    add_report(d, "r", "BAK", "I", q1=2)
    g = Graph()
    for t in (*sdco_graph, *d):
        g.add(t)
    classify_individuals(g)
    out = g.query(CONSTRUCT_QUERY).graph
    assert (URIRef(EX + "r"), SDCO.hasPipeFabricDamage, None) in out
    assert not list(out.triples((None, SDCO.hasQuantification, None)))
    assert not list(out.triples((None, SDCO.hasLowerValue, None)))


# (severity, path) of every result on a quantification path (or the BDF/DDF alternative path), by hand.
Q1, Q2, ALT = "hasQuantification1", "hasQuantification2", "alt"
SHAPE_CASES = {
    "pct_high": (("BBA", None, 150, None), [("Warning", Q1)]),
    "pct_neg": (("BBA", None, -1, None), [("Warning", Q1)]),
    "pct_zero": (("BBA", None, 0, None), []),
    "pct_hundred": (("BBA", None, 100, None), []),
    "pct_upper": (("BBA", None, 50, 120), [("Warning", Q2)]),
    "neg": (("BAB", None, -2, None), [("Warning", Q1)]),
    "count_fraction": (("DAQ", None, 2.5, None), [("Warning", Q1)]),
    "count_whole": (("DAQ", None, 3, None), []),
    "count_upper": (("DAQ", None, 2, 3.5), [("Warning", Q2)]),
    "range_inverted": (("BAB", None, 5, 2), [("Warning", Q2)]),
    "range_ok": (("BAB", None, 2, 5), []),
    "range_equal": (("BAB", None, 3, 3), []),
    "width_neg": (("BCA", None, 100, -5), [("Warning", Q2)]),
    "width_smaller_than_height": (("BCA", None, 100, 60), []),       # field 2 is a width, not a limit
    "gas_pct_high": (("BDF", None, 150, None), [("Warning", Q1)]),
    "gas_ppm_neg": (("BDF", None, None, -1), [("Warning", Q2)]),
    "gas_ok": (("BDF", None, 5, 300), []),
    "gas_ppm_only": (("BDF", None, None, 300), []),                   # was a false alarm
    "gas_missing": (("BDF", None, None, None), [("Info", ALT)]),      # still recommended
    "ddf_ppm_only": (("DDF", None, None, 300), []),
    "channel_neg": (("DCI", None, -1, 2), [("Warning", Q1)]),
    "channel_ok": (("DCI", None, 3, 4), []),
    "none_defined_code": (("BAF", None, 5, None), [("Info", Q1)]),
    "none_defined_code_2": (("BAF", None, None, 5), [("Info", Q2)]),
    "none_defined_letter": (("BAK", "B", 5, None), [("Info", Q1)]),
    "none_defined_letter_bad": (("BAD", "A", 5, None), [("Info", Q1)]),
    "yy_no_info": (("BAK", "YY", 5, None), []),
    "no_char1_no_info": (("BAK", None, 5, None), []),
    "defined_letter": (("BAK", "I", 2, None), []),
    "defined_letter_bad": (("BAD", "C", 2, None), []),
    "reference_bcd": (("BCD", None, 3, None), []),
    "reference_dca": (("DCA", None, 3, None), []),
}


def test_plausibility_checks(sdco_graph):
    data = Graph()
    for name, ((code, c1, q1, q2), _) in SHAPE_CASES.items():
        add_report(data, name, code, c1, q1, q2)
    _, results, _ = validate(sdco_graph, build_shapes(sdco_graph), data)
    got = {name: [] for name in SHAPE_CASES}
    for r in results.subjects(RDF.type, SH.ValidationResult):
        path = results.value(r, SH.resultPath)
        label = "alt" if isinstance(path, BNode) else str(path).rsplit("#", 1)[-1]
        if label in (Q1, Q2, ALT):
            got[str(results.value(r, SH.focusNode)).removeprefix(EX)].append((str(results.value(r, SH.resultSeverity)).rsplit("#", 1)[-1], label))
    assert {k: sorted(v) for k, v in got.items()} == {k: v for k, (_, v) in SHAPE_CASES.items()}


def test_sdco_matches_the_table(sdco_graph, defined_classes):
    def code_class(code, letter):
        main = [r["cls"] for r in defined_classes if r["kind"] == "plain" and str(r["val"]) == code]
        assert len(main) == 1, code
        if letter is None:
            return main[0]
        (c,) = [r["cls"] for r in defined_classes if r["kind"] == "intersection" and r["base"] == main[0]
                and r["prop"] == M150.hasCharacterization1 and str(r["val"]) == letter]
        return c

    def some_quantity(cls):
        return {sdco_graph.value(r, OWL.someValuesFrom) for r in sdco_graph.objects(cls, RDFS.subClassOf)
                if sdco_graph.value(r, OWL.onProperty) == SDCO.hasQuantification}

    expected = {}
    for q, (unit, field, rows) in TABLE.items():
        quantity = SDCO[q]
        assert (quantity, RDFS.subClassOf, SDCO.Quantification) in sdco_graph, q
        assert sdco_graph.value(quantity, SDCO.recordedInField) == M150[f"hasQuantification{field}"], q
        units = {sdco_graph.value(r, OWL.hasValue) for r in sdco_graph.objects(quantity, RDFS.subClassOf)
                 if sdco_graph.value(r, OWL.onProperty) == QUDT.hasUnit}
        assert units == ({UNIT[unit]} if unit else set()), q
        assert (UNIT[unit], RDF.type, OWL.NamedIndividual) in sdco_graph if unit else True
        if not unit:  # DIN states no unit for the channel: SDCO says so instead of assuming one
            assert sdco_graph.value(quantity, URIRef("http://www.w3.org/2004/02/skos/core#scopeNote")) is not None
        for code, letters in rows:
            for letter in letters or [None]:
                expected.setdefault(code_class(code, letter), set()).add(quantity)
    assert set(sdco_graph.subjects(RDFS.subClassOf, SDCO.Quantification)) == {SDCO[q] for q in TABLE}
    actual = {c: some_quantity(c) for c in set(sdco_graph.subjects(RDFS.subClassOf, None)) if some_quantity(c)}
    assert actual == expected
    assert (QUDT.hasUnit, RDF.type, OWL.ObjectProperty) in sdco_graph
    for p in (SDCO.hasLowerValue, SDCO.hasUpperValue):
        assert sdco_graph.value(p, RDFS.domain) == SDCO.Quantification and sdco_graph.value(p, RDFS.range) == XSD.decimal


@pytest.mark.reasoner
def test_hermit_classifies_reports_with_quantifications(sdco_graph):
    import owlready2

    pytest.importorskip("owlready2")
    if shutil.which("java") is None or not (REPO.parent / "m150-onto" / "m150-onto.rdf").exists():
        pytest.skip("needs java and the sibling m150-onto repo")
    d = Graph()
    add_report(d, "hq_crack", "BAK", "I", q1=2)
    add_report(d, "hq_gas", "BDF", q1=5, q2=300)
    add_report(d, "hq_channel", "DCI", q1=3, q2=4)
    merged = Graph()
    for t in (*sdco_graph, *d):
        merged.add(t)
    tmp = Path(tempfile.mkdtemp(prefix="sdco_test_quantification_"))
    try:
        src = tmp / "merged.ttl"
        merged.serialize(destination=str(src), format="turtle")
        source_graph = convert_to_owlxml(src, tmp / "merged.owl")
        stage_imports(source_graph, load_catalog(REPO / "catalog-v001.xml"), tmp, visited=set())
        run_reasoner(tmp, "merged.owl", "hermit")  # raises if the ontology is inconsistent
        assert list(owlready2.default_world.inconsistent_classes()) == []

        def types(name):
            ind = owlready2.default_world[EX + name]
            return {c.name for c in ind.INDIRECT_is_a if isinstance(c, owlready2.ThingClass)}

        assert {"BAK", "BAK1_I", "PipeFabric"} <= types("hq_crack")
        assert {"BDF"} <= types("hq_gas")
        assert {"DCI"} <= types("hq_channel")
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
