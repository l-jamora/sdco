"""Self-check for classify_individuals()'s forward-chaining rules: one simple
hasValue pattern, one intersection pattern, one xsd:pattern intersection, run against a tiny toy graph.

Run: python tests/test_classify_individuals.py
"""

from rdflib import RDF, XSD, Graph, Literal, Namespace, OWL, URIRef

from materialize_object_properties import classify_individuals, pattern_datatypes_to_enumerations

EX = Namespace("http://example.org/ex#")


def test_demo() -> None:
    g = Graph()
    g.bind("ex", EX)

    # Simple: Code ≡ hasConditionCode value "BAB"
    restr = URIRef("http://example.org/ex#restr1")
    g.add((EX.Code, OWL.equivalentClass, restr))
    g.add((restr, RDF.type, OWL.Restriction))
    g.add((restr, OWL.onProperty, EX.hasConditionCode))
    g.add((restr, OWL.hasValue, Literal("BAB")))
    g.add((EX.ind1, EX.hasConditionCode, Literal("BAB")))

    # Intersection: SubCode ≡ (Code AND hasCharacterization1 value "A")
    restr2 = URIRef("http://example.org/ex#restr2")
    inter = URIRef("http://example.org/ex#inter")
    lst1 = URIRef("http://example.org/ex#lst1")
    lst2 = URIRef("http://example.org/ex#lst2")
    g.add((EX.SubCode, OWL.equivalentClass, inter))
    g.add((inter, OWL.intersectionOf, lst1))
    g.add((lst1, RDF.first, EX.Code))
    g.add((lst1, RDF.rest, lst2))
    g.add((lst2, RDF.first, restr2))
    g.add((lst2, RDF.rest, RDF.nil))
    g.add((restr2, RDF.type, OWL.Restriction))
    g.add((restr2, OWL.onProperty, EX.hasCharacterization1))
    g.add((restr2, OWL.hasValue, Literal("A")))
    g.add((EX.ind1, EX.hasCharacterization1, Literal("A")))

    # ind2 matches the simple rule only (no hasCharacterization1)
    g.add((EX.ind2, EX.hasConditionCode, Literal("BAB")))

    # Pattern: OpenCode ≡ (Code AND hasCharacterization1 some string[pattern "X.*"])
    restr3, dt, facets, facet = (URIRef(f"http://example.org/ex#{n}") for n in ("restr3", "dt", "facets", "facet"))
    inter3, lst3, lst4 = (URIRef(f"http://example.org/ex#{n}") for n in ("inter3", "lst3", "lst4"))
    g.add((EX.OpenCode, OWL.equivalentClass, inter3))
    g.add((inter3, OWL.intersectionOf, lst3))
    g.add((lst3, RDF.first, EX.Code))
    g.add((lst3, RDF.rest, lst4))
    g.add((lst4, RDF.first, restr3))
    g.add((lst4, RDF.rest, RDF.nil))
    g.add((restr3, RDF.type, OWL.Restriction))
    g.add((restr3, OWL.onProperty, EX.hasCharacterization1))
    g.add((restr3, OWL.someValuesFrom, dt))
    g.add((dt, OWL.onDatatype, XSD.string))
    g.add((dt, OWL.withRestrictions, facets))
    g.add((facets, RDF.first, facet))
    g.add((facets, RDF.rest, RDF.nil))
    g.add((facet, XSD.pattern, Literal("X.*")))
    for name, value in (("xp", "XP"), ("x", "X"), ("ax", "AX")):  # AX: patterns are anchored
        g.add((EX[name], EX.hasConditionCode, Literal("BAB")))
        g.add((EX[name], EX.hasCharacterization1, Literal(value)))

    classify_individuals(g)

    assert (EX.ind1, RDF.type, EX.Code) in g, "simple rule failed"
    assert (EX.ind1, RDF.type, EX.SubCode) in g, "intersection rule failed"
    assert (EX.ind2, RDF.type, EX.Code) in g, "simple rule failed for ind2"
    assert (EX.ind2, RDF.type, EX.SubCode) not in g, "ind2 must not match intersection rule"

    assert (EX.xp, RDF.type, EX.OpenCode) in g and (EX.x, RDF.type, EX.OpenCode) in g, "pattern rule failed"
    assert (EX.ax, RDF.type, EX.OpenCode) not in g, "pattern rule must be anchored"
    assert (EX.ind1, RDF.type, EX.OpenCode) not in g, "ind1 (char1 A) must not match the pattern"

    print("[ok] classify_individuals: simple + intersection + pattern rules verified")


def test_pattern_datatypes_become_enumerations() -> None:
    """Pellet cannot read xsd:pattern: the datatype is swapped for the matching values plus "X"."""
    g = Graph().parse(format="turtle", data="""
        @prefix ex: <http://example.org/ex#> . @prefix owl: <http://www.w3.org/2002/07/owl#> .
        @prefix xsd: <http://www.w3.org/2001/XMLSchema#> . @prefix rdfs: <http://www.w3.org/2000/01/rdf-schema#> .
        ex:C owl:equivalentClass [ a owl:Restriction ; owl:onProperty ex:p ; owl:someValuesFrom
            [ a rdfs:Datatype ; owl:onDatatype xsd:string ; owl:withRestrictions ( [ xsd:pattern "X.*" ] ) ] ] .
        ex:a ex:p "XP" . ex:b ex:p "AX" . ex:c ex:p "A" .""")
    pattern_datatypes_to_enumerations(g)
    dt = g.value(next(g.objects(EX.C, OWL.equivalentClass)), OWL.someValuesFrom)
    assert {str(v) for v in g.items(g.value(dt, OWL.oneOf))} == {"XP", "X"}
    assert (None, OWL.withRestrictions, None) not in g and (None, XSD.pattern, None) not in g


if __name__ == "__main__":
    test_demo()
    test_pattern_datatypes_become_enumerations()
