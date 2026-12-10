"""Competency questions of the paper: CQ1-CQ4 and CQ10 over SDCO.rdf alone, CQ5-CQ9 and CQ11 over a parsed M150 file twice.

Each data CQ runs once over SDCO (taxonomy + materialized triples) and once as a baseline over the raw M150-Onto
literals only, as an application without SDCO would have to query them. The two answers must be identical (exit 1
otherwise). Also prints, per query, the SDCO classes it names, the code/characterization literals it must enumerate
and its triple patterns.

    uv run python scripts/pipeline/competency_questions.py [DATA]   # DATA default ../m150-onto/m150-onto-parsed.rdf
    make cq [DATA=...]
"""
import re
import sys
from pathlib import Path

from rdflib import XSD, Graph, Literal

sys.path.insert(0, str(Path(__file__).resolve().parent))
from materialize_object_properties import CONSTRUCT_QUERY, QUANTIFICATION_QUERY, REPO_ROOT, classify_individuals, parse_any  # noqa: E402

PFX = """PREFIX : <https://w3id.org/sdco#>
PREFIX m150: <https://w3id.org/m150-onto#>
PREFIX owl: <http://www.w3.org/2002/07/owl#>
PREFIX qudt: <http://qudt.org/schema/qudt/>
PREFIX rdf: <http://www.w3.org/1999/02/22-rdf-syntax-ns#>
PREFIX rdfs: <http://www.w3.org/2000/01/rdf-schema#>
"""

TBOX_CQS = {
    "CQ1": """SELECT ?kind ?code WHERE { ?kind rdfs:subClassOf+ :Fissure .
  OPTIONAL { ?code rdfs:subClassOf [ owl:someValuesFrom ?kind ] } }""",
    "CQ2": """SELECT ?char2 ?orientation WHERE {
  ?code owl:equivalentClass/owl:intersectionOf ?parts .
  ?parts rdf:first :BAB ; rdf:rest/rdf:first [ owl:hasValue ?char2 ] .
  ?code rdfs:subClassOf [ owl:onProperty :hasDamageOrientation ; owl:someValuesFrom ?orientation ] . }""",
    "CQ3": """SELECT ?category (COUNT(DISTINCT ?code) AS ?n) WHERE {
  VALUES ?category { :StructuralDefect :OperationalDefect }
  ?code rdfs:subClassOf [ owl:someValuesFrom ?d ] . ?d rdfs:subClassOf* ?category .
  FILTER NOT EXISTS { ?code owl:equivalentClass/owl:intersectionOf ?x } } GROUP BY ?category""",
    "CQ4": """SELECT ?code ?cause WHERE {
  ?code rdfs:subClassOf [ owl:onProperty :hasDamageCause ; owl:someValuesFrom ?cause ] }""",
    # codes where characterization 1 decides whether the quantification applies (e.g. BAD) or what it measures (e.g. BAK)
    "CQ10": """SELECT ?code ?char1 ?quantity ?unit WHERE {
  { SELECT ?cls ?quantity WHERE { ?cls rdfs:subClassOf [ owl:onProperty :hasQuantification ; owl:someValuesFrom ?quantity ] } }
  ?cls owl:equivalentClass/owl:intersectionOf ?parts . ?parts rdf:first ?code ; rdf:rest/rdf:first ?restr .
  ?restr owl:onProperty m150:hasCharacterization1 ; owl:hasValue ?char1 .
  ?quantity rdfs:subClassOf [ owl:onProperty qudt:hasUnit ; owl:hasValue ?unit ] . }""",
}

MAIN_CODES = """SELECT DISTINCT ?code WHERE { ?code rdfs:subClassOf [ owl:someValuesFrom ?d ] . ?d rdfs:subClassOf* :%s .
  FILTER NOT EXISTS { ?code owl:equivalentClass/owl:intersectionOf ?x } }"""
DMG = "?p rdfs:subPropertyOf* :hasDamage ."


def local(t):
    return re.sub(r".*[#/]", "", str(t))


def run(g, q):
    return sorted(tuple(local(x) for x in row) for row in g.query(PFX + q))


def data_cqs(tbox):
    """CQ id -> (question, SDCO query, baseline query). The baseline code lists are those of CQ3; CQ11's is written by
    hand from the quantification rows of DIN EN 13508-2 Tables 4, 5 and 10."""
    def codes(cat):
        return ", ".join(f'"{c}"' for c in sorted(local(r[0]) for r in tbox.query(PFX + MAIN_CODES % cat)))
    struct, oper = codes("StructuralDefect"), codes("OperationalDefect")
    via = "?cr m150:isChildOf ?i . ?i m150:inspects"
    return {
        "CQ5": ("Pipe sections with any fissure",
                f"SELECT DISTINCT ?ps WHERE {{ ?cr ?p ?d . ?d rdf:type/rdfs:subClassOf* :Fissure . {DMG}\n  {via} ?ps . ?ps a m150:PipeSection . }}",
                f'SELECT DISTINCT ?ps WHERE {{ ?cr m150:hasConditionCode "BAB" .\n  {via} ?ps . ?ps a m150:PipeSection . }}'),
        "CQ6": ("Pipe sections with a crack fissure",
                f"SELECT DISTINCT ?ps WHERE {{ ?cr ?p ?d . ?d a :CrackFissure . ?p rdfs:subPropertyOf* :hasPipeDamage .\n  {via} ?ps . ?ps a m150:PipeSection . }}",
                f'SELECT DISTINCT ?ps WHERE {{ ?cr m150:hasConditionCode "BAB" ; m150:hasCharacterization1 "B" .\n  {via} ?ps . ?ps a m150:PipeSection . }}'),
        "CQ7": ("Nodes with a vertical crack fissure",
                f"SELECT DISTINCT ?n WHERE {{ ?cr :hasNodeFabricDamage/a :CrackFissure ; :hasDamageOrientation/a :Vertical .\n  {via} ?n . ?n a m150:Node . }}",
                f'SELECT DISTINCT ?n WHERE {{ ?cr m150:hasConditionCode "DAB" ; m150:hasCharacterization1 "B" ; m150:hasCharacterization2 "A" .\n  {via} ?n . ?n a m150:Node . }}'),
        "CQ8": ("Condition reports with an operational defect",
                f"SELECT DISTINCT ?cr WHERE {{ ?cr ?p ?d . ?d rdf:type/rdfs:subClassOf* :OperationalDefect . {DMG} }}",
                f"SELECT DISTINCT ?cr WHERE {{ ?cr m150:hasConditionCode ?c . FILTER(?c IN ({oper})) }}"),
        "CQ9": ("Inspections with structural and operational defects",
                f"""SELECT DISTINCT ?i WHERE {{ ?i a m150:InspectionReport .
  FILTER EXISTS {{ ?a ?p ?d ; m150:isChildOf ?i . ?d rdf:type/rdfs:subClassOf* :StructuralDefect . {DMG} }}
  FILTER EXISTS {{ ?b ?p ?d ; m150:isChildOf ?i . ?d rdf:type/rdfs:subClassOf* :OperationalDefect . {DMG} }} }}""",
                f"""SELECT DISTINCT ?i WHERE {{ ?i a m150:InspectionReport .
  FILTER EXISTS {{ ?a m150:isChildOf ?i ; m150:hasConditionCode ?c . FILTER(?c IN ({struct})) }}
  FILTER EXISTS {{ ?b m150:isChildOf ?i ; m150:hasConditionCode ?c . FILTER(?c IN ({oper})) }} }}"""),
        "CQ11": ("Condition reports with a cross-section reduction of at least 10%",
                 "SELECT DISTINCT ?cr WHERE { ?cr :hasQuantification ?q . ?q a :CrossSectionReduction ; :hasLowerValue ?v . FILTER(?v >= 10) }",
                 """SELECT DISTINCT ?cr WHERE { ?cr m150:hasConditionCode ?c ; m150:hasQuantification1 ?v . FILTER(?v >= 10)
  OPTIONAL { ?cr m150:hasCharacterization1 ?c1 }
  FILTER(?c IN ("BBA", "BBB", "BBD", "BBE") || (?c IN ("BAI", "DAI") && ?c1 = "Z")
         || (?c IN ("BAK", "DAK") && ?c1 IN ("A", "D", "E", "Z")) || (?c IN ("BAL", "DAL") && ?c1 IN ("C", "E", "Z"))) }"""),
    }


def size(q):
    """SDCO classes named (`:Capitalized`, not m150:), code/characterization literals, triple patterns."""
    body = q[q.index("{"):]
    return (len(re.findall(r"(?<!\w):[A-Z]\w*", body)), len(re.findall(r'"[A-Z]+"', body)),
            body.count(" .") + body.count(" ;"))


def answer_data_cqs(data_path, tbox=None):
    """CQ id -> sorted answer rows. Asserts that each SDCO answer equals its baseline answer."""
    tbox = tbox if tbox is not None else parse_any(REPO_ROOT / "SDCO.rdf")
    data = parse_any(Path(data_path))
    g = tbox + data
    classify_individuals(g)
    sdco = tbox + data + g.query(CONSTRUCT_QUERY).graph + g.query(QUANTIFICATION_QUERY).graph  # taxonomy + materialized triples
    raw = Graph()  # baseline: only what M150-Onto stores; xsd:string -> plain literal (same in RDF 1.1, not in rdflib)
    for s, p, o in data:
        raw.add((s, p, Literal(str(o)) if isinstance(o, Literal) and o.datatype == XSD.string else o))
    answers = {}
    for cq, (_, qs, qb) in data_cqs(tbox).items():
        rs, rb = run(sdco, qs), run(raw, qb)
        assert rs == rb, (cq, "SDCO and baseline differ", rs, rb)
        answers[cq] = rs
    return answers


def main():
    data = sys.argv[1] if len(sys.argv) > 1 else str(REPO_ROOT.parent / "m150-onto" / "m150-onto-parsed.rdf")
    tbox = parse_any(REPO_ROOT / "SDCO.rdf")
    for cq, q in TBOX_CQS.items():
        rows = run(tbox, q)
        print(f"{cq}: {len(rows)} rows: {rows}")
    try:
        answers = answer_data_cqs(data, tbox)
    except AssertionError as e:
        print("FAIL:", e)
        return 1
    print(f"\nData: {data}\n{'CQ':4} {'answers':>7}  {'SDCO classes/literals/patterns':>30}  {'baseline':>9}  question")
    for cq, (question, qs, qb) in data_cqs(tbox).items():
        s, b = size(qs), size(qb)
        print(f"{cq:4} {len(answers[cq]):>7}  {'%d / %d / %d' % s:>30}  {'%d / %d / %d' % b:>9}  {question}")
    print("\nAll SDCO answers identical to the baseline.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
