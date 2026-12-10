"""CQ11 on reports that do record cross-section reductions (the synthetic example has none), and CQ10.

Expected values are written by hand from the quantification rows of DIN EN 13508-2 Tables 4, 5 and 10.
"""

from competency_questions import TBOX_CQS, answer_data_cqs, run

DATA = """
@prefix m150: <https://w3id.org/m150-onto#> .
@prefix ex: <http://example.org/> .
ex:bba_15 a m150:ConditionReport ; m150:hasConditionCode "BBA" ; m150:hasCharacterization1 "A" ; m150:hasQuantification1 15.0 .
ex:bak_a_10 a m150:ConditionReport ; m150:hasConditionCode "BAK" ; m150:hasCharacterization1 "A" ; m150:hasQuantification1 10.0 .
ex:bba_5 a m150:ConditionReport ; m150:hasConditionCode "BBA" ; m150:hasCharacterization1 "A" ; m150:hasQuantification1 5.0 .
ex:bak_j_15mm a m150:ConditionReport ; m150:hasConditionCode "BAK" ; m150:hasCharacterization1 "J" ; m150:hasQuantification1 15.0 .
ex:bab_12mm a m150:ConditionReport ; m150:hasConditionCode "BAB" ; m150:hasCharacterization1 "B" ; m150:hasQuantification1 12.0 .
"""


def test_cq11_returns_reductions_but_no_lengths(sdco_graph, tmp_path):
    data = tmp_path / "reports.ttl"
    data.write_text(DATA, encoding="utf-8")
    assert answer_data_cqs(data, sdco_graph)["CQ11"] == [("bak_a_10",), ("bba_15",)]  # also asserts SDCO == baseline


def test_cq10_codes_whose_quantity_depends_on_characterization_1(sdco_graph):
    rows = run(sdco_graph, TBOX_CQS["CQ10"])
    assert {r[0] for r in rows} == {"BAD", "BAI", "BAJ", "BAK", "BAL", "DAI", "DAJ", "DAK", "DAL", "DAR"}
    assert {r[1:] for r in rows if r[0] == "BAJ"} == {
        ("A", "DisplacementLength", "MilliM"), ("B", "DisplacementLength", "MilliM"), ("C", "DisplacementAngle", "DEG")}
