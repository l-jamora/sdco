"""Self-check for generate_labels_de.py: German composition of code classes from base terms,
CSV lookup for plain classes and properties, the English-only skip in generate_labels, the sync
guard and block-strip idempotency, against a tiny in-memory graph.

Run: python tests/test_generate_labels_de.py
"""

from rdflib import OWL, RDF, RDFS, BNode, Graph, Literal, Namespace
from rdflib.collection import Collection

from generate_labels import build_block as build_block_en
from generate_labels_de import BEGIN_MARKER, build_block, strip_block

S = Namespace("https://l-jamora.github.io/sdco#")
M = Namespace("https://l-jamora.github.io/m150-onto#")


def _restriction(g, prop, *, has_value=None, some_values_from=None):
    b = BNode()
    g.add((b, RDF.type, OWL.Restriction))
    g.add((b, OWL.onProperty, prop))
    if has_value is not None:
        g.add((b, OWL.hasValue, Literal(has_value)))
    if some_values_from is not None:
        g.add((b, OWL.someValuesFrom, some_values_from))
    return b


def _fixture() -> Graph:
    g = Graph()
    for c, en in ((S.BAB, "BAB (Fissure)"), (S.BAB2_A, "BAB char2=A (Longitudinal)"),
                  (S.Fissure, "Fissure"), (S.Longitudinal, "Longitudinal")):
        g.add((c, RDF.type, OWL.Class))
        g.add((c, RDFS.label, Literal(en, lang="en")))
    g.add((S.BAB, OWL.equivalentClass, _restriction(g, M.hasConditionCode, has_value="BAB")))
    g.add((S.BAB, RDFS.subClassOf, _restriction(g, S.hasPipeFabricDamage, some_values_from=S.Fissure)))
    inter, lst = BNode(), BNode()
    Collection(g, lst, [S.BAB, _restriction(g, M.hasCharacterization2, has_value="A")])
    g.add((inter, OWL.intersectionOf, lst))
    g.add((S.BAB2_A, OWL.equivalentClass, inter))
    g.add((S.BAB2_A, RDFS.subClassOf, _restriction(g, S.hasDamageOrientation, some_values_from=S.Longitudinal)))
    g.add((S.hasPipeFabricDamage, RDF.type, OWL.ObjectProperty))
    g.add((S.hasPipeFabricDamage, RDFS.label, Literal("has pipe fabric damage", lang="en")))
    # Class that only has a German label: not "labelled" for the English generator, not in the German set.
    g.add((S.OnlyDe, RDF.type, OWL.Class))
    g.add((S.OnlyDe, RDFS.label, Literal("nur deutsch", lang="de")))
    return g


BASE = {"Fissure": "Rissbildung", "Longitudinal": "In Längsrichtung",
        "hasPipeFabricDamage": "hat Strukturschaden am Rohr"}


def test_demo() -> None:
    g = _fixture()
    block, n = build_block(g, BASE)
    assert n == 5, n
    assert ':BAB rdfs:label "BAB (Rissbildung)"@de .' in block
    assert ':BAB2_A rdfs:label "BAB Charakterisierung 2=A (In Längsrichtung)"@de .' in block
    assert ':Fissure rdfs:label "Rissbildung"@de .' in block
    assert ':hasPipeFabricDamage rdfs:label "hat Strukturschaden am Rohr"@de .' in block
    assert ":OnlyDe " not in block

    # Out-of-sync CSV is an error, both directions.
    for bad in ({k: v for k, v in BASE.items() if k != "Fissure"}, {**BASE, "Gone": "weg"}):
        try:
            build_block(g, bad)
        except SystemExit:
            pass
        else:
            raise AssertionError("out-of-sync CSV was accepted")

    # The English generator must not treat a German label as an existing English one.
    g.add((S.Longitudinal, RDFS.label, Literal("In Längsrichtung", lang="de")))
    g.add((S.OnlyDe, RDFS.label, Literal("OnlyDe", lang="de")))
    _, labeled, skipped = build_block_en(g)
    assert (labeled, skipped) == (1, 5), (labeled, skipped)  # OnlyDe gets its @en label

    once = "x\n\n\n" + block + "\n\n\n### footer\n"
    assert strip_block(strip_block(once)) == strip_block(once)
    assert BEGIN_MARKER not in strip_block(once)
    print("[ok] generate_labels_de: composition, CSV sync guard, English skip is language-aware, strip")


if __name__ == "__main__":
    test_demo()
