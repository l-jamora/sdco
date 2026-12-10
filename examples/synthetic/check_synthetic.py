"""Self-check for the synthetic example. Run from the repo root: uv run python examples/synthetic/check_synthetic.py

All expected values below were written BY HAND from DESIGN.md, SDCO.rdf (axioms read as text) and
severity/rules_illustrative.csv (CQ_ANSWERS: from the per-report table in EXPECTED.md) BEFORE the pipeline was run on sdco-synthetic.xml. They are not copied from output.
Needs examples/synthetic/sdco-synthetic-parsed.rdf (parser output, see README of the parser) and runs the
pipeline stages in-process: classify_individuals + CONSTRUCT (materialize), SHACL validation, severity rules, map payload.
"""
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent.parent
sys.path.insert(0, str(ROOT / "scripts" / "pipeline"))
sys.path.insert(0, str(ROOT / "severity"))
from materialize_object_properties import CONSTRUCT_QUERY, REPO_ROOT, classify_individuals, parse_any  # noqa: E402
from rdflib import RDF, Literal, Namespace  # noqa: E402

M = Namespace("https://w3id.org/m150-onto#")
SDCO = Namespace("https://w3id.org/sdco#")
SEV = Namespace("https://w3id.org/sdco/severity#")
DATA = HERE / "sdco-synthetic-parsed.rdf"
P = "PARSED_Condition_SYN_"
C, N = "CBC", "NOCLASS"

# id -> (SDCO types asserted by classification, materialized fillers "prop=Filler,Filler;prop=Filler")
# id = <pipe or node>_<station or depth, '.' as '_'>_<code>
EXPECTED = {
    # ---- pipe SYN-H01
    "H01_0_0_BDB": ("BDB", "hasPipeFeature=GeneralRemark"),
    "H01_2_5_BCA": ("BCA BCA1_A BCA2_A", "hasPipeInventoryFeature=Junction,OpenConnection"),
    "H01_4_0_BAB": ("BAB BAB1_A BAB2_A", "hasPipeFabricDamage=SurfaceCrackFissure;hasDamageOrientation=Longitudinal"),
    "H01_6_0_BAB": ("BAB BAB1_B BAB2_A", "hasPipeFabricDamage=CrackFissure;hasDamageOrientation=Longitudinal"),
    "H01_8_0_BAB": ("BAB BAB1_B BAB2_A", "hasPipeFabricDamage=CrackFissure;hasDamageOrientation=Longitudinal"),
    "H01_12_0_BAB": ("BAB BAB1_B BAB2_A", "hasPipeFabricDamage=CrackFissure;hasDamageOrientation=Longitudinal"),
    "H01_15_0_BBA": ("BBA BBA_B", "hasPipeOperationDamage=IndependentFineRoots"),
    "H01_18_0_BBC": ("BBC BBC_A", "hasPipeOperationDamage=FineSettledDeposit"),
    "H01_19_0_BDD": ("BDD BDD_C", "hasPipeFeature=WaterLevel;hasWater=TurbidWastewater"),
    # ---- pipe SYN-H02
    "H02_0_0_BDB": ("BDB", "hasPipeFeature=GeneralRemark"),
    "H02_3_0_BAB": ("BAB BAB1_C BAB2_A", "hasPipeFabricDamage=FractureFissure;hasDamageOrientation=Longitudinal"),
    "H02_5_5_BAB": ("BAB BAB1_C BAB2_A", "hasPipeFabricDamage=FractureFissure;hasDamageOrientation=Longitudinal"),
    "H02_9_0_BAB": ("BAB BAB1_B BAB2_A", "hasPipeFabricDamage=CrackFissure;hasDamageOrientation=Longitudinal"),
    "H02_12_0_BAB": ("BAB BAB1_B BAB2_A", "hasPipeFabricDamage=CrackFissure;hasDamageOrientation=Longitudinal"),
    "H02_14_0_BAB": ("BAB BAB1_B BAB2_B", "hasPipeFabricDamage=CrackFissure;hasDamageOrientation=Circumferential"),
    "H02_16_0_BAB": ("BAB BAB1_C BAB2_C", "hasPipeFabricDamage=FractureFissure;hasDamageOrientation=Complex"),
    "H02_18_0_BAB": ("BAB BAB1_B BAB2_D", "hasPipeFabricDamage=CrackFissure;hasDamageOrientation=Helical"),
    "H02_20_0_BAB": ("BAB BAB1_C", "hasPipeFabricDamage=FractureFissure"),
    "H02_22_0_BAA": ("BAA BAA_A", "hasPipeFabricDamage=Deformation;hasDamageOrientation=Vertical"),
    "H02_24_0_BAC": ("BAC BAC_B", "hasPipeFabricDamage=MissingWallBreakOrCollapse"),
    # ---- pipe SYN-H03
    "H03_1_0_BAD": ("BAD BAD1_A BAD2_B", "hasPipeFabricDamage=DisplacedBrickworkOrMasonry,NothingVisible"),
    "H03_2_0_BAD": ("BAD BAD1_B BAD2_B", "hasPipeFabricDamage=NothingVisible"),  # valid counterpart of H03_1_0_BAD
    "H03_3_0_BAF": ("BAF BAF1_C BAF2_A", "hasPipeFabricDamage=VisibleAggregate;hasDamageCause=Mechanical"),
    "H03_5_0_BAH": ("BAH BAH_A", "hasPipeFabricDamage=IncorrectPositionConnection"),
    "H03_7_0_BAJ": ("BAJ BAJ_B", "hasPipeFabricDamage=DisplacedJoint;hasDamageOrientation=Radial"),
    "H03_9_0_BAK": ("BAK BAK1_A BAK2_B", "hasPipeFabricDamage=DetachedLining;hasDamageOrientation=Circumferential"),
    "H03_10_0_BAN": ("BAN", "hasPipeFabricDamage=PorousPipe"),
    "H03_11_0_BAB": ("BAB BAB1_A BAB2_E", "hasPipeFabricDamage=SurfaceCrackFissure;hasDamageOrientation=StarFissure"),
    "H03_12_0_BBH": ("BBH BBH1_A BBH2_B", "hasPipeOperationDamage=RatVermin;hasLocation=InConnection"),
    "H03_13_0_BBG": ("BBG", "hasPipeOperationDamage=Exfiltration"),
    "H03_14_0_BBF": ("BBF BBF_B", "hasPipeOperationDamage=DrippingInfiltration"),
    "H03_15_0_BCC": ("BCC BCC1_A BCC2_B", "hasPipeInventoryFeature=SewerCurvature;hasHorizontalCurvatureDirection=Left;hasVerticalCurvatureDirection=Down"),
    "H03_16_0_BCB": ("BCB BCB_B", "hasPipeInventoryFeature=LocalisedLiningOfPipeRepair"),
    "H03_17_0_BDC": ("BDC BDC1_A BDC2_B", "hasPipeFeature=InspectionTermination;hasTerminationReason=Obstruction,AuthorityInstruction"),
    # ---- pipe SYN-H04 (deliberate violations)
    "H04_2_0_BAB": ("BAB", "hasPipeFabricDamage=Fissure"),  # characterization 1 "Q" is not a BAB value
    "H04_4_0_BBG": ("BBG", "hasPipeOperationDamage=Exfiltration"),  # BBG has no characterization at all
    "H04_6_0_XYZ": ("", ""),  # code not in the standard: no class, nothing to materialize
    "H04_8_0_BAB": ("BAB BAB1_B BAB2_A", "hasPipeFabricDamage=CrackFissure;hasDamageOrientation=Longitudinal"),
    # ---- node SYN-N01
    "N01_0_0_DDB": ("DDB", "hasNodeFeature=GeneralRemark"),
    "N01_0_5_DAF": ("DAF DAF1_A", "hasNodeFabricDamage=IncreasedRoughness"),
    "N01_0_9_DAF": ("DAF DAF1_B", "hasNodeFabricDamage=Spalling"),
    "N01_1_2_DAF": ("DAF DAF1_D", "hasNodeFabricDamage=AggregateProjectingFromSurface"),
    "N01_1_5_DAF": ("DAF DAF1_E", "hasNodeFabricDamage=MissingAggregate"),
    "N01_1_8_DAF": ("DAF DAF1_H", "hasNodeFabricDamage=CorrodedReinforcement"),
    "N01_2_1_DAF": ("DAF DAF1_I", "hasNodeFabricDamage=MissingWallSurface"),
    # ---- node SYN-N02
    "N02_0_0_DDB": ("DDB", "hasNodeFeature=GeneralRemark"),
    "N02_0_6_DAF": ("DAF DAF1_I", "hasNodeFabricDamage=MissingWallSurface"),
    "N02_0_9_DAF": ("DAF DAF1_Z", "hasNodeFabricDamage=OtherSurfaceDamage"),
    "N02_1_2_DAF": ("DAF DAF1_K DAF2_A", "hasNodeFabricDamage=Blistering;hasDamageCause=Mechanical"),
    "N02_1_5_DAF": ("DAF DAF1_K DAF2_C", "hasNodeFabricDamage=Blistering;hasDamageCause=ChemicalUpperPart"),
    "N02_1_8_DAF": ("DAF DAF1_K DAF2_B", "hasNodeFabricDamage=Blistering;hasDamageCause=Chemical"),
    "N02_2_1_DAF": ("DAF DAF1_J", "hasNodeFabricDamage=CorrosionProductsOnSurface"),
    "N02_2_4_DAF": ("DAF DAF1_J", "hasNodeFabricDamage=CorrosionProductsOnSurface"),
    "N02_2_7_DAF": ("DAF DAF1_C", "hasNodeFabricDamage=VisibleAggregate"),
    "N02_3_0_DAF": ("DAF DAF1_F", "hasNodeFabricDamage=VisibleReinforcement"),
    "N02_3_3_DAF": ("DAF DAF1_G", "hasNodeFabricDamage=ReinforcementProjectingFromSurface"),
    # ---- node SYN-N03
    "N03_0_0_DDA": ("DDA", "hasNodeFeature=GeneralPhotograph"),
    "N03_0_3_DAF": ("DAF DAF1_B", "hasNodeFabricDamage=Spalling"),
    "N03_0_6_DAB": ("DAB DAB1_B DAB2_A", "hasNodeFabricDamage=CrackFissure;hasDamageOrientation=Vertical"),
    "N03_0_9_DAC": ("DAC DAC_A", "hasNodeFabricDamage=Break"),
    "N03_1_2_DAQ": ("DAQ DAQ_B", "hasNodeFabricDamage=MissingStep"),
    "N03_1_5_DAR": ("DAR DAR_C", "hasNodeFabricDamage=MissingCover"),
    "N03_1_8_DAN": ("DAN", "hasNodeFabricDamage=PorousWall"),
    # ---- node SYN-N04
    "N04_0_0_DBA": ("DBA DBA_A", "hasNodeOperationDamage=TapRoot"),
    "N04_0_4_DBC": ("DBC DBC_B", "hasNodeOperationDamage=CoarseSettledDeposit"),
    "N04_0_8_DBF": ("DBF DBF1_A DBF2_B", "hasNodeOperationDamage=SweatingInfiltration,InvertConnectionInfiltration"),
    "N04_1_2_DCA": ("DCA DCA1_A DCA2_B", "hasNodeInventoryFeature=BenchingConnection,ConnectionDischargeBenching"),
    "N04_1_6_DCG": ("DCG DCG1_B DCG2_A", "hasNodeInventoryFeature=RectangularConnectingPipeline;hasConnectionDischargeDirection=ConnectionDischargeIntoNode"),
    "N04_2_0_DCH": ("DCH DCH_B", "hasNodeInventoryFeature=WorkingBenching"),
    "N04_2_4_DCI": ("DCI DCI1_A DCI2_B", "hasNodeInventoryFeature=DefectiveChannel,WidensChannel"),
    "N04_2_8_DCN": ("DCN DCN_A", "hasNodeInventoryFeature=WorkingSiltPit"),
    "N04_3_2_DDC": ("DDC DDC1_A", "hasNodeFeature=InspectionTermination;hasTerminationReason=UnableToLiftCover"),
    "N04_3_6_DDD": ("DDD", "hasNodeFeature=WaterLevel"),
}

# id -> {requirement: (value, rule id)}; value = class, CBC or NOCLASS. Ids absent here get no assessment.
SEVERITY = {
    "H01_4_0_BAB": {"S": (3, "ILL-BAB-01")},
    "H01_6_0_BAB": {"D": (1, "ILL-BAB-02a"), "S": (1, "ILL-BAB-03a")},
    "H01_8_0_BAB": {"D": (1, "ILL-BAB-02a"), "S": (0, "ILL-BAB-04a")},
    "H01_12_0_BAB": {"D": (1, "ILL-BAB-02a"), "S": (0, "ILL-BAB-04a")},
    "H02_3_0_BAB": {"D": (3, "ILL-BAB-02b"), "S": (3, "ILL-BAB-03b")},
    "H02_5_5_BAB": {"D": (3, "ILL-BAB-02b"), "S": (3, "ILL-BAB-03b")},
    "H02_9_0_BAB": {"D": (3, "ILL-BAB-02b"), "S": (2, "ILL-BAB-04b")},
    "H02_12_0_BAB": {"D": (3, "ILL-BAB-02b"), "S": (2, "ILL-BAB-04b")},
    "H02_14_0_BAB": {"D": (3, "ILL-BAB-02b"), "S": (N, "ILL-BAB-05")},
    "H02_16_0_BAB": {"D": (1, "ILL-BAB-02a"), "S": (C, "ILL-BAB-06")},
    "H02_18_0_BAB": {"D": (1, "ILL-BAB-02a"), "S": (C, "ILL-BAB-06")},
    "H02_20_0_BAB": {"D": (3, "ILL-BAB-02b")},
    "H03_11_0_BAB": {"S": (3, "ILL-BAB-01")},
    "N01_0_5_DAF": {"S": (2, "ILL-DAF-01")},
    "N01_0_9_DAF": {"B": (3, "ILL-DAF-03")},
    "N01_1_2_DAF": {"S": (2, "ILL-DAF-01")},
    "N01_1_5_DAF": {"S": (1, "ILL-DAF-02")},
    "N01_1_8_DAF": {"B": (3, "ILL-DAF-03")},
    "N01_2_1_DAF": {"D": (2, "ILL-DAF-04")},
    "N02_0_9_DAF": {"S": (C, "ILL-DAF-05")},
    "N02_1_2_DAF": {"B": (N, "ILL-DAF-06")},
    "N02_2_1_DAF": {"B": (1, "ILL-DAF-07")},
    "N02_2_4_DAF": {"B": (1, "ILL-DAF-07")},
    "N02_3_3_DAF": {"S": (1, "ILL-DAF-02")},
}
CRACK_LENGTH = {"H01_8_0_BAB": 4.0, "H01_12_0_BAB": 4.0, "H02_3_0_BAB": 2.5, "H02_5_5_BAB": 2.5,
                "H02_9_0_BAB": 3.0, "H02_12_0_BAB": 3.0}
# make validate: (constraint component, path) per focus report
VIOLATIONS = {"H03_1_0_BAD": ("SPARQLConstraintComponent", "hasCharacterization2"),  # char2 B without char1 B
              "H04_2_0_BAB": ("InConstraintComponent", "hasCharacterization1"),
              "H04_4_0_BBG": ("MaxCountConstraintComponent", "hasCharacterization1"),
              "H04_6_0_XYZ": ("InConstraintComponent", "hasConditionCode")}
# make validate, DIN quantification/clock requirements (scripts/authoring/code_requirements.csv), worked out by hand
# per report from its code, char 1, HZ003 and HZ006 (00 = no position; all pipe reports have 00, node reports none)
QU, CL = "hasQuantification1", "hasPositionFrom"
WARNINGS = ({(k, QU) for k in ("H01_15_0_BBA H01_18_0_BBC H01_19_0_BDD H01_2_5_BCA H01_4_0_BAB H02_22_0_BAA H03_11_0_BAB "
                              "H03_12_0_BBH H03_15_0_BCC H03_7_0_BAJ H03_9_0_BAK H04_2_0_BAB H04_8_0_BAB "
                              "N03_0_6_DAB N03_1_2_DAQ N04_0_4_DBC N04_1_6_DCG N04_2_4_DCI").split()}
            | {("H03_7_0_BAJ", CL), ("N03_0_0_DDA", CL)})  # BAJ char 1 B needs the direction; DDA the camera direction
INFOS = ({(k, QU) for k in ("H02_24_0_BAC", "N03_0_9_DAC")}
         | {(k, CL) for k in ("H01_12_0_BAB H01_15_0_BBA H01_18_0_BBC H01_2_5_BCA H01_4_0_BAB H01_6_0_BAB H01_8_0_BAB "
                             "H02_12_0_BAB H02_14_0_BAB H02_16_0_BAB H02_18_0_BAB H02_20_0_BAB H02_3_0_BAB H02_5_5_BAB "
                             "H02_9_0_BAB H02_22_0_BAA H02_24_0_BAC H03_10_0_BAN H03_11_0_BAB H03_13_0_BBG H03_14_0_BBF "
                             "H03_16_0_BCB H03_1_0_BAD H03_2_0_BAD H03_3_0_BAF H03_5_0_BAH H03_9_0_BAK H04_2_0_BAB "
                             "H04_4_0_BBG H04_8_0_BAB N01_0_5_DAF N01_0_9_DAF N01_1_2_DAF N01_1_5_DAF N01_1_8_DAF "
                             "N01_2_1_DAF N02_0_6_DAF N02_0_9_DAF N02_1_2_DAF N02_1_5_DAF N02_1_8_DAF N02_2_1_DAF "
                             "N02_2_4_DAF N02_2_7_DAF N02_3_0_DAF N02_3_3_DAF N03_0_3_DAF N03_0_6_DAB N03_0_9_DAC "
                             "N03_1_8_DAN N04_0_0_DBA N04_0_4_DBC N04_0_8_DBF N04_1_2_DCA N04_1_6_DCG").split()})
assert len(WARNINGS) == 20 and len(INFOS) == 57
# severity input gaps (SHACL Core shapes in SDCO-severity-shapes.ttl): one message each
INPUT_GAPS = {"BAB with characterization 1 B/C needs the width/quantification (width-based rule rows).",
              "DAF other than characterization 1 J needs the manhole area (zone)."}
# map: hand-computed point for pipe reports, linear along top->bottom (SYN-H02: N02 (460120, 5400500) -> N03 (460120, 5400475), 25 m)
MAP_POINTS = {"H02_12_0_BAB": (460120.0, 5400488.0), "H01_6_0_BAB": (460106.0, 5400500.0),
              "H03_9_0_BAK": (460129.0, 5400475.0)}  # H03: N03 (460120, 5400475) -> N04 (460138, 5400475), 18 m
# competency questions CQ5-CQ9 and CQ11 (paper, Table "baseline"), derived by hand from the per-report table in EXPECTED.md
_INSP = {"H01": "12_03_2024_09_00_00", "H03": "13_03_2024_08_15_00", "H04": "14_03_2024_11_00_00"}
CQ_ANSWERS = {
    "CQ5": {f"PARSED_PipeSection_SYN_{h}" for h in ("H01", "H02", "H03", "H04")},  # any BAB
    "CQ6": {f"PARSED_PipeSection_SYN_{h}" for h in ("H01", "H02", "H04")},  # BAB char1 B (H03 has only A)
    "CQ7": {"PARSED_Node_SYN_N03"},  # DAB B/A
    "CQ8": {P + k for k in ("H01_15_0_BBA", "H01_18_0_BBC", "H03_12_0_BBH", "H03_13_0_BBG", "H03_14_0_BBF",
                            "H04_4_0_BBG", "N04_0_0_DBA", "N04_0_4_DBC", "N04_0_8_DBF")},
    "CQ9": {f"PARSED_Inspection_SYN_{h}_{t}" for h, t in _INSP.items()},  # BA* and BB* on one inspection; N04 has no DA*
    "CQ11": set(),  # every quantification in the file is a crack width in mm; non-empty case: tests/test_competency_questions.py
}


def local(u):
    return str(u).split("#")[-1]


def main():
    from rdflib import Graph, URIRef
    base = parse_any(REPO_ROOT / "SDCO.rdf")
    data = parse_any(DATA)
    g = base + data
    reports = {local(r) for r in g.subjects(RDF.type, M.ConditionReport)}
    assert len(set(g.subjects(RDF.type, M.PipeSection))) == 7 and len(set(g.subjects(RDF.type, M.Node))) == 8
    assert len(set(g.subjects(RDF.type, M.InspectionReport))) == 8
    assert reports == {P + k for k in EXPECTED} and len(reports) == 73, len(reports)

    # ---- classification + materialization
    classify_individuals(g)
    fill = g.query(CONSTRUCT_QUERY).graph
    for k, (types, fillers) in EXPECTED.items():
        r = URIRef(M + P + k)
        got = {local(t) for t in g.objects(r, RDF.type) if str(t).startswith(str(SDCO))}
        assert got == set(types.split()), (k, "types", got, types)
        want = {(p, f) for part in filter(None, fillers.split(";")) for p, fs in [part.split("=")] for f in fs.split(",")}
        gotf = {(local(p), local(o)) for p, n in fill.predicate_objects(r) for o in fill.objects(n, RDF.type)}
        assert gotf == want, (k, "fillers", gotf, want)
    n_triples = sum(len(f.split(",")) for _, fl in EXPECTED.values() for f in fl.split(";") if f)
    assert len(fill) == 2 * n_triples == 212, (len(fill), n_triples)  # 106 findings: link + type triple each

    # ---- make validate
    import importlib.util
    spec = importlib.util.spec_from_file_location("pipeline_shapes", ROOT / "scripts" / "pipeline" / "generate_shapes.py")  # severity/ has a module of the same name
    ps = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(ps)
    build_shapes, validate = ps.build_shapes, ps.validate
    conforms, res, _ = validate(base, build_shapes(base), data)
    from rdflib.namespace import SH
    got, other = {}, {"Warning": set(), "Info": set()}
    for v in res.subjects(RDF.type, SH.ValidationResult):
        k = local(res.value(v, SH.focusNode))[len(P):]
        sev = local(res.value(v, SH.resultSeverity))
        if sev != "Violation":
            assert (k, local(res.value(v, SH.resultPath))) not in other[sev], ("two results for", k)
            other[sev].add((k, local(res.value(v, SH.resultPath))))
            continue
        assert k not in got, ("two results for", k)
        got[k] = (local(res.value(v, SH.sourceConstraintComponent)), local(res.value(v, SH.resultPath)))
    assert not conforms and got == VIOLATIONS, got
    assert other["Warning"] == WARNINGS, other["Warning"] ^ WARNINGS
    assert other["Info"] == INFOS, other["Info"] ^ INFOS

    # ---- severity (illustrative rule set)
    import run_shacl
    from build_map import build
    sg = base + data
    conforms, report = run_shacl.apply_shacl(sg, "illustrative")
    gaps = {str(o) for o in report.objects(None, SH.resultMessage)}
    assert gaps == INPUT_GAPS, gaps
    seen = {}
    for r, a in sg.subject_objects(SEV.hasPreliminaryAssessment):
        k = local(r)[len(P):]
        req = str(sg.value(a, SEV.requirement))
        cls, cbc, nc = sg.value(a, SEV.conditionClass), sg.value(a, SEV.requiresCaseByCaseAssessment), sg.value(a, SEV.noClassDefined)
        assert [x is not None for x in (cls, cbc, nc)].count(True) == 1, a
        val = int(cls) if cls is not None else (C if cbc is not None else N)
        rid = local(a).split("__")[-1]
        assert str(sg.value(a, SEV.derivedFromRule)).startswith("ILLUSTRATIVE (not DWA-M 149-3): ")
        seen.setdefault(k, {})[req] = (val, rid)
    assert seen == SEVERITY, {k: (seen.get(k), SEVERITY.get(k)) for k in set(seen) | set(SEVERITY) if seen.get(k) != SEVERITY.get(k)}
    lengths = {local(r)[len(P):]: float(v) for r, v in sg.subject_objects(SEV.crackLength)}
    assert lengths == CRACK_LENGTH, lengths
    assert sum(len(v) for v in SEVERITY.values()) == 34

    # ---- map payload (severity output of run_shacl.py in a scratch dir)
    with tempfile.TemporaryDirectory() as tmp:
        out = run_shacl.run(DATA, "illustrative", Path(tmp), quiet=True)[1]
        assert len(out) == 34 * 5 + 6, len(out)
        pay = build(DATA, "illustrative", Path(tmp))
    assert pay["crs"] == "EPSG:25832" and pay["banner"] == "Illustrative thresholds, not DWA-M 149-3"
    assert len(pay["pipes"]) == 7 and len(pay["nodes"]) == 8
    by = {r["id"][len(P):]: r for p in pay["pipes"] for r in p["reports"]}
    for k, (e, n) in MAP_POINTS.items():
        assert abs(by[k]["coords"][0] - e) < 0.01 and abs(by[k]["coords"][1] - n) < 0.01, (k, by[k]["coords"])
    # ---- competency questions: SDCO answer == literal baseline (asserted inside) == hand-written answer
    from competency_questions import answer_data_cqs
    got = {cq: {r[0] for r in rows} for cq, rows in answer_data_cqs(DATA, base).items()}
    assert got == CQ_ANSWERS, {cq: (got[cq], CQ_ANSWERS[cq]) for cq in got if got[cq] != CQ_ANSWERS[cq]}

    print(f"OK: {len(EXPECTED)} reports, {n_triples} materialized triples, {len(VIOLATIONS)} validate violations, "
          f"{len(SEVERITY)} reports with severity ({sum(len(v) for v in SEVERITY.values())} assessments), map payload, "
          f"CQ5-CQ9 and CQ11 {'/'.join(str(len(v)) for v in CQ_ANSWERS.values())}")


if __name__ == "__main__":
    main()
