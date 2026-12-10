"""Derive SHACL shapes from SDCO.rdf and (optionally) validate parsed M150 data.

For every main code class (plain hasValue equivalentClass on m150-onto:hasConditionCode)
the allowed hasCharacterization1/2 values are collected from its characterization
subclasses (intersection axioms `( :CODE [hasCharacterizationN hasValue "V"] )`).
Each main code gets a NodeShape (sh:targetClass :CODE) with `sh:in` over those values,
or `sh:maxCount 0` if the code has no characterization N. Characterization 1 additionally
allows "YY" (DIN: cannot be observed) on every code that has characterization 1 values, and
on codes whose axioms have an open slot (`( :CODE [hasCharacterization1 someValuesFrom
string[pattern P]] )`, the authority-defined X codes of DIN) any value matching P (sh:or of
sh:in and sh:pattern); the open slots are read from SDCO.rdf, not listed here. Both get an
extra sh:Info property shape (authority-defined value, meaning not defined in SDCO; recorded
as not observable), so they are reported but never break conformance. YY gets no Info where the
axioms already have a YY class of their own. A code with characterization 1
values also gets an `sh:minCount 1` with severity sh:Warning: DIN EN 13508-2 (8.1.3, 11.1.3)
expects the characterizations to be recorded (YY if not observable), but a missing one is
incomplete data, not invalid data. One more shape on
m150-onto:ConditionReport requires exactly one hasConditionCode from the main codes.

For codes listed in scripts/authoring/char_dependencies.csv (char2 required when char1 has
the given value, forbidden otherwise) the code's NodeShape also gets two sh:sparql constraints.

scripts/authoring/code_requirements.csv (filled by hand from DIN EN 13508-2 Tables 4-7, 10-13) lists per
main code the quantification (hasQuantification1) and clock positions (hasPositionFrom, plus hasPositionTo
for start/finish) that DIN asks for: missing values are sh:Warning ("required") or sh:Info ("recommended").
Rows without char1 letters become sh:minCount 1 on the code's NodeShape; rows that apply only to some
characterization 1 letters get their own NodeShape (:<CODE><Field>Shape) with an sh:sparql constraint.
A clock value "00" (M150's placeholder for no position) counts as missing.

Plausibility of quantification values (issue #16), derived from the axioms `CODE-class subClassOf hasQuantification some
<quantity>` and the unit and recordedInField of the quantity class: per such class a NodeShape (:<class>QuantityShape) with
sh:Warning constraints for a negative value, a percentage outside 0-100, a count that is not a whole number, and (where
quantification 2 is the upper limit of a range, i.e. the code has no quantity of its own in field 2) a lower limit above the
upper; the checks of field 1 also run on field 2 then. A value on a code or characterization 1 for which SDCO defines no
quantity gets an sh:Info (:<CODE>QuantityInfoShape), except BCD, BCE, DCA (their value is a reference) and an unknown or
YY characterization 1. The requirement row field `quantification_any` (BDF, DDF) accepts quantification 1 or 2.

Literals are emitted plain (as in SDCO's hasValue restrictions). parse_any() normalizes
xsd:string data literals to plain on load, so validation sees matching RDF terms.

Usage:
    python scripts/pipeline/generate_shapes.py                    # write derived/sdco_shapes.ttl
    python scripts/pipeline/generate_shapes.py --validate DATA    # classify DATA, run pySHACL
"""

import argparse
import csv
import sys
from collections import Counter
from pathlib import Path

from rdflib import RDF, SH, BNode, Graph, Literal, Namespace, URIRef
from rdflib.collection import Collection

sys.path.insert(0, str(Path(__file__).resolve().parent))
from materialize_object_properties import classify_individuals, parse_any  # noqa: E402

REPO_ROOT = Path(__file__).resolve().parent.parent.parent
M150 = Namespace("https://w3id.org/m150-onto#")
SDCO = Namespace("https://w3id.org/sdco#")
DEPENDENCIES_CSV = REPO_ROOT / "scripts" / "authoring" / "char_dependencies.csv"
REQUIREMENTS_CSV = REPO_ROOT / "scripts" / "authoring" / "code_requirements.csv"
DEFAULT_DATA = REPO_ROOT.parent / "m150-onto" / "m150-onto-parsed.rdf"

MAIN_CODES = """
PREFIX owl: <http://www.w3.org/2002/07/owl#>
PREFIX m150: <https://w3id.org/m150-onto#>
SELECT ?cls ?val WHERE {
  ?cls owl:equivalentClass [ a owl:Restriction ; owl:onProperty m150:hasConditionCode ; owl:hasValue ?val ] .
}
"""

CHAR_VALUES = """
PREFIX rdf: <http://www.w3.org/1999/02/22-rdf-syntax-ns#>
PREFIX owl: <http://www.w3.org/2002/07/owl#>
SELECT ?base ?prop ?val WHERE {
  ?cls owl:equivalentClass ?inter .
  ?inter owl:intersectionOf ?list .
  ?list rdf:rest*/rdf:first ?base .
  ?list rdf:rest*/rdf:first ?restr .
  ?restr a owl:Restriction ; owl:onProperty ?prop ; owl:hasValue ?val .
  FILTER (?base != ?restr)
}
"""

OPEN_SLOTS = """
PREFIX rdf: <http://www.w3.org/1999/02/22-rdf-syntax-ns#>
PREFIX owl: <http://www.w3.org/2002/07/owl#>
PREFIX xsd: <http://www.w3.org/2001/XMLSchema#>
SELECT ?base ?prop ?pat WHERE {
  ?cls owl:equivalentClass/owl:intersectionOf ?list .
  ?list rdf:rest*/rdf:first ?base .
  ?list rdf:rest*/rdf:first ?restr .
  ?restr a owl:Restriction ; owl:onProperty ?prop ;
         owl:someValuesFrom/owl:withRestrictions/rdf:rest*/rdf:first/xsd:pattern ?pat .
  FILTER (isIRI(?base))
}
"""
NOT_OBSERVABLE = Literal("YY")

QUANTITY_AXIOMS = """
PREFIX owl: <http://www.w3.org/2002/07/owl#>
PREFIX rdfs: <http://www.w3.org/2000/01/rdf-schema#>
PREFIX sdco: <https://w3id.org/sdco#>
PREFIX qudt: <http://qudt.org/schema/qudt/>
SELECT ?cls ?field ?unit WHERE {
  ?cls rdfs:subClassOf [ owl:onProperty sdco:hasQuantification ; owl:someValuesFrom ?q ] .
  ?q sdco:recordedInField ?field .
  OPTIONAL { ?q rdfs:subClassOf [ owl:onProperty qudt:hasUnit ; owl:hasValue ?unit ] }
}
"""

CHAR1_CLASSES = """
PREFIX rdf: <http://www.w3.org/1999/02/22-rdf-syntax-ns#>
PREFIX owl: <http://www.w3.org/2002/07/owl#>
PREFIX m150: <https://w3id.org/m150-onto#>
SELECT ?cls ?base ?val WHERE {
  ?cls owl:equivalentClass/owl:intersectionOf ?list .
  ?list rdf:rest*/rdf:first ?base .
  ?list rdf:rest*/rdf:first ?restr .
  ?restr a owl:Restriction ; owl:onProperty m150:hasCharacterization1 ; owl:hasValue ?val .
  FILTER (?base != ?restr)
}
"""
REFERENCE_CODES = {"BCD", "BCE", "DCA"}  # their quantification identifies a node or pipeline, it is not a measurement


# {char1}/{rule} placeholders; STR() makes xsd:string and plain literals compare equal.
DEPENDENCY_PREFIXES = "PREFIX m150: <https://w3id.org/m150-onto#> "
MISSING_CHAR2 = DEPENDENCY_PREFIXES + (
    'SELECT $this ?path ?value WHERE { $this m150:hasCharacterization1 ?value . FILTER (STR(?value) = "%s") '
    "FILTER NOT EXISTS { $this m150:hasCharacterization2 ?c2 } BIND (m150:hasCharacterization2 AS ?path) }")
FORBIDDEN_CHAR2 = DEPENDENCY_PREFIXES + (
    'SELECT $this ?path ?value WHERE { $this m150:hasCharacterization2 ?value . '
    'FILTER NOT EXISTS { $this m150:hasCharacterization1 ?c1 . FILTER (STR(?c1) = "%s") } '
    "BIND (m150:hasCharacterization2 AS ?path) }")


def add_dependency_constraints(sh: Graph, codes: dict) -> None:
    with open(DEPENDENCIES_CSV, encoding="utf-8", newline="") as f:
        for row in csv.DictReader(f):
            cls = SDCO[row["code"]]
            assert cls in codes, f"{row['code']} in char_dependencies.csv is not a main code"
            shape = SDCO[f"{row['code']}Shape"]
            for query, msg in (
                (MISSING_CHAR2, f"{row['code']} with characterization 1 = {row['char1']} requires characterization 2"),
                (FORBIDDEN_CHAR2, f"{row['code']} allows characterization 2 only with characterization 1 = {row['char1']}"),
            ):
                c = BNode()
                sh.add((shape, SH.sparql, c))
                sh.add((c, SH.message, Literal(msg)))
                sh.add((c, SH.select, Literal(query % row["char1"])))


REQUIREMENT_PATHS = {"quantification": ("hasQuantification1",), "quantification_any": ("hasQuantification1", "hasQuantification2"), "clock": ("hasPositionFrom",),
                     "clock_start_finish": ("hasPositionFrom", "hasPositionTo")}
REQUIREMENT_LEVELS = {"required": SH.Warning, "recommended": SH.Info}
NO_CLOCK = "00"  # M150 files fill HZ/KZ006/007 with 00 when no position is given; DIN Table 3 uses 01-12
MISSING_FOR_CHAR1 = DEPENDENCY_PREFIXES + (
    "SELECT $this ?path WHERE { $this m150:hasCharacterization1 ?c1 . FILTER (STR(?c1) IN (%s)) "
    'FILTER NOT EXISTS { $this m150:%s ?v . FILTER (STR(?v) != "%s") } BIND (m150:%s AS ?path) }')


def add_requirement_constraints(sh: Graph, codes: dict, allowed: dict) -> None:
    with open(REQUIREMENTS_CSV, encoding="utf-8", newline="") as f:
        for row in csv.DictReader(f):
            code, letters = row["code"], row["char1"].split()
            cls = SDCO[code]
            assert cls in codes, f"{code} in code_requirements.csv is not a main code"
            assert set(letters) <= {str(v) for v in allowed[cls][1]}, f"{code}: char1 {letters} not all defined in SDCO"
            severity, verb = REQUIREMENT_LEVELS[row["level"]], row["level"].replace("ed", "s")
            when = f" when characterization 1 is {'/'.join(letters)}" if letters else ""
            if letters:
                shape = SDCO[f"{code}{''.join(w.title() for w in row['field'].split('_'))}Shape"]
                sh.add((shape, RDF.type, SH.NodeShape))
                sh.add((shape, SH.targetClass, cls))
                sh.add((shape, SH.severity, severity))
            any_of = row["field"] == "quantification_any"  # one of the paths is enough
            assert not (any_of and letters), f"{code}: quantification_any is only for rows without char1"
            for prop in (" or ".join(REQUIREMENT_PATHS[row["field"]]),) if any_of else REQUIREMENT_PATHS[row["field"]]:
                msg = Literal(f"{code} without {prop}{when}: DIN EN 13508-2 {row['din_clause']} ({verb} it)")
                if letters:
                    c = BNode()
                    sh.add((shape, SH.sparql, c))
                    sh.add((c, SH.message, msg))
                    sh.add((c, SH.select, Literal(MISSING_FOR_CHAR1 % (", ".join(f'"{x}"' for x in letters), prop, NO_CLOCK, prop))))
                else:
                    ps = BNode()
                    sh.add((SDCO[f"{code}Shape"], SH.property, ps))
                    if any_of:
                        alt, head = BNode(), BNode()
                        Collection(sh, head, [M150[p] for p in REQUIREMENT_PATHS[row["field"]]])
                        sh.add((ps, SH.path, alt))
                        sh.add((alt, SH.alternativePath, head))
                    else:
                        sh.add((ps, SH.path, M150[prop]))
                    if prop.startswith("hasPosition"):
                        q, n = BNode(), BNode()
                        sh.add((ps, SH.qualifiedValueShape, q))
                        sh.add((q, SH["not"], n))
                        sh.add((n, SH.hasValue, Literal(NO_CLOCK)))
                        sh.add((ps, SH.qualifiedMinCount, Literal(1)))
                    else:
                        sh.add((ps, SH.minCount, Literal(1)))
                    sh.add((ps, SH.severity, severity))
                    sh.add((ps, SH.message, msg))


VALUE_SELECT = DEPENDENCY_PREFIXES + "SELECT $this ?path ?value WHERE { $this m150:hasQuantification%d ?value . FILTER (%s) BIND (m150:hasQuantification%d AS ?path) }"
RANGE_SELECT = DEPENDENCY_PREFIXES + ("SELECT $this ?path ?value WHERE { $this m150:hasQuantification1 ?low ; m150:hasQuantification2 ?value . "
                                      "FILTER (?low > ?value) BIND (m150:hasQuantification2 AS ?path) }")
NO_QUANTITY_SELECT = DEPENDENCY_PREFIXES + ("SELECT $this ?path ?value WHERE { %s{ $this m150:hasQuantification1 ?value BIND (m150:hasQuantification1 AS ?path) } "
                                            "UNION { $this m150:hasQuantification2 ?value BIND (m150:hasQuantification2 AS ?path) } }")


def add_quantity_constraints(sh: Graph, sdco: Graph, codes: dict, own_values: dict) -> None:
    """Plausibility checks for quantification values, derived from the quantity axioms in SDCO (see module doc)."""
    fields_of = {}  # code class (main or characterization 1) -> {field: unit local name or None}
    for cls, field, unit in sdco.query(QUANTITY_AXIOMS):
        fields_of.setdefault(cls, {})[int(str(field)[-1])] = str(unit).rsplit("/", 1)[-1] if unit else None
    char1 = {cls: (base, str(val)) for cls, base, val in sdco.query(CHAR1_CLASSES)}

    def constrain(shape, msg, select):  # severity sits on the shape: pySHACL ignores it on the constraint
        c = BNode()
        sh.add((shape, SH.sparql, c))
        sh.add((c, SH.message, Literal(msg)))
        sh.add((c, SH.select, Literal(select)))

    for cls in sorted(fields_of, key=str):
        name, fields = str(cls).rsplit("#", 1)[-1], fields_of[cls]
        shape = SDCO[f"{name}QuantityShape"]
        sh.add((shape, RDF.type, SH.NodeShape))
        sh.add((shape, SH.targetClass, cls))
        sh.add((shape, SH.severity, SH.Warning))
        is_range = 1 in fields and 2 not in fields  # quantification 2 is then the upper limit
        for n in (1, 2):
            if n not in fields and not (n == 2 and is_range):
                continue
            unit = fields[n] if n in fields else fields[1]
            what = f"{name} quantification {n}" + (" (upper limit)" if n not in fields else "")
            if unit == "PERCENT":
                constrain(shape, f"{what} is a percentage outside 0-100", VALUE_SELECT % (n, "?value < 0 || ?value > 100", n))
            else:
                constrain(shape, f"{what} is negative", VALUE_SELECT % (n, "?value < 0", n))
            if unit == "NUM":
                constrain(shape, f"{what} is a count but not a whole number", VALUE_SELECT % (n, "?value != FLOOR(?value)", n))
        if is_range:
            constrain(shape, f"{name}: quantification 1 is above quantification 2 (the upper limit)", RANGE_SELECT)

    for cls, code in sorted(codes.items(), key=lambda kv: str(kv[0])):
        if str(code) in REFERENCE_CODES or cls in fields_of:
            continue
        letters = {val for c, (base, val) in char1.items() if base == cls and c in fields_of}
        others = {str(v) for v in own_values[cls]} - letters - {"YY"}  # YY or unknown: the meaning cannot be known
        if letters and not others:
            continue
        shape = SDCO[f"{code}QuantityInfoShape"]
        sh.add((shape, RDF.type, SH.NodeShape))
        sh.add((shape, SH.targetClass, cls))
        sh.add((shape, SH.severity, SH.Info))
        cond = f"$this m150:hasCharacterization1 ?c1 . FILTER (STR(?c1) IN ({', '.join(chr(34) + v + chr(34) for v in sorted(others))})) " if letters else ""
        when = f" with characterization 1 = {'/'.join(sorted(others))}" if letters else ""
        constrain(shape, f"{code}{when} has a quantification value but SDCO defines none for it", NO_QUANTITY_SELECT % cond)


def build_shapes(sdco: Graph) -> Graph:
    codes = {cls: val for cls, val in sdco.query(MAIN_CODES)}
    allowed = {cls: {1: set(), 2: set()} for cls in codes}
    for base, prop, val in sdco.query(CHAR_VALUES):
        if base in allowed and str(prop).startswith(str(M150) + "hasCharacterization"):
            allowed[base][int(str(prop)[-1])].add(val)

    open_slots = {}  # main code -> XSD pattern of its characterization 1 slot
    for base, prop, pat in sdco.query(OPEN_SLOTS):
        assert base in allowed and str(prop) == str(M150.hasCharacterization1), f"unexpected open slot {base} {prop}"
        open_slots[base] = str(pat)

    own_values = {cls: set(v[1]) for cls, v in allowed.items()}  # before YY is added
    sh = Graph()
    for p, ns in (("sh", SH), ("sdco", SDCO), ("m150", M150)):
        sh.bind(p, ns)

    for cls in sorted(codes, key=str):
        shape = SDCO[f"{str(cls).rsplit('#', 1)[-1]}Shape"]
        sh.add((shape, RDF.type, SH.NodeShape))
        sh.add((shape, SH.targetClass, cls))
        for n in (1, 2):
            ps = BNode()
            sh.add((shape, SH.property, ps))
            sh.add((ps, SH.path, M150[f"hasCharacterization{n}"]))
            if n == 1 and allowed[cls][1]:
                allowed[cls][1].add(NOT_OBSERVABLE)
            if allowed[cls][n]:
                head = BNode()
                Collection(sh, head, sorted(allowed[cls][n], key=str))
                if cls in open_slots and n == 1:  # letters or an authority-defined value
                    inner, alt, orhead = BNode(), BNode(), BNode()
                    sh.add((inner, SH["in"], head))
                    sh.add((alt, SH.pattern, Literal(f"^(?:{open_slots[cls]})$")))
                    Collection(sh, orhead, [inner, alt])
                    sh.add((ps, SH["or"], orhead))
                else:
                    sh.add((ps, SH["in"], head))
            else:
                sh.add((ps, SH.maxCount, Literal(0)))
        if allowed[cls][1]:
            ps = BNode()
            sh.add((shape, SH.property, ps))
            sh.add((ps, SH.path, M150.hasCharacterization1))
            sh.add((ps, SH.minCount, Literal(1)))
            sh.add((ps, SH.severity, SH.Warning))
            sh.add((ps, SH.message, Literal(f"{codes[cls]} without characterization 1 (incomplete record)")))
            infos = [(NOT_OBSERVABLE, "recorded as not observable")] if NOT_OBSERVABLE not in own_values[cls] else []
            if cls in open_slots:
                infos.append((None, "authority-defined value, its meaning is not defined in SDCO"))
            for yy, text in infos:  # sh:not fires when the value matches: an Info, never a Violation
                ps = BNode()
                inner = BNode()
                sh.add((shape, SH.property, ps))
                sh.add((ps, SH.path, M150.hasCharacterization1))
                sh.add((ps, SH["not"], inner))
                if yy is None:
                    sh.add((inner, SH.pattern, Literal(f"^(?:{open_slots[cls]})$")))
                else:
                    head = BNode()
                    Collection(sh, head, [yy])
                    sh.add((inner, SH["in"], head))
                sh.add((ps, SH.severity, SH.Info))
                sh.add((ps, SH.message, Literal(f"{codes[cls]} characterization 1: {text}")))

    add_dependency_constraints(sh, codes)
    add_requirement_constraints(sh, codes, allowed)
    add_quantity_constraints(sh, sdco, codes, own_values)

    shape = SDCO.ConditionReportCodeShape
    ps = BNode()
    sh.add((shape, RDF.type, SH.NodeShape))
    sh.add((shape, SH.targetClass, M150.ConditionReport))
    sh.add((shape, SH.property, ps))
    sh.add((ps, SH.path, M150.hasConditionCode))
    sh.add((ps, SH.minCount, Literal(1)))
    sh.add((ps, SH.maxCount, Literal(1)))
    head = BNode()
    Collection(sh, head, sorted(codes.values(), key=str))
    sh.add((ps, SH["in"], head))
    return sh


def validate(sdco: Graph, shapes: Graph, data: Graph):
    """Classify data (typing reports with their code class), run pySHACL.
    Returns (conforms, results_graph, data_graph); warnings do not break conformance."""
    from pyshacl import validate as shacl_validate
    g = Graph()
    for t in (*sdco, *data):
        g.add(t)
    classify_individuals(g)
    conforms, results, _ = shacl_validate(g, shacl_graph=shapes, inference="none", allow_warnings=True)
    return conforms, results, g


def summarize(results: Graph, data: Graph) -> str:
    n_reports = len(set(data.subjects(RDF.type, M150.ConditionReport)))
    rows = list(results.subjects(RDF.type, SH.ValidationResult))
    kinds = Counter()
    examples = {}
    for r in rows:
        key = (str(results.value(r, SH.resultSeverity)).rsplit("#", 1)[-1],
               str(results.value(r, SH.sourceConstraintComponent)).rsplit("#", 1)[-1],
               str(results.value(r, SH.resultPath)).rsplit("#", 1)[-1])
        kinds[key] += 1
        examples.setdefault(key, (str(results.value(r, SH.focusNode)).rsplit("#", 1)[-1], results.value(r, SH.value)))
    n = Counter()
    for k, c in kinds.items():
        n[k[0]] += c
    out = [f"{n_reports} condition reports checked, {n['Violation']} violation(s), {n['Warning']} warning(s), {n['Info']} info(s)"]
    order = {"Violation": 0, "Warning": 1, "Info": 2}
    for (sev, comp, path), n in sorted(kinds.items(), key=lambda kv: (order.get(kv[0][0], 0), -kv[1])):
        out.append(f"  {n:4d}  {sev}: {comp} on {path}  e.g. {examples[(sev, comp, path)]}")
    return "\n".join(out)


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--validate", metavar="DATA", nargs="?", const=str(DEFAULT_DATA), help="Validate a parsed M150 file instead of only writing shapes.")
    ap.add_argument("--output", default=str(REPO_ROOT / "derived" / "sdco_shapes.ttl"))
    args = ap.parse_args()

    sdco = parse_any(REPO_ROOT / "SDCO.rdf")
    shapes = build_shapes(sdco)
    out = Path(args.output)
    out.parent.mkdir(parents=True, exist_ok=True)
    shapes.serialize(out, format="turtle")
    print(f"[done] {len(list(shapes.subjects(RDF.type, SH.NodeShape)))} shapes -> {out}")
    if args.validate:
        conforms, results, g = validate(sdco, shapes, parse_any(Path(args.validate)))
        print(summarize(results, g))
    return 0


if __name__ == "__main__":
    sys.exit(main())
