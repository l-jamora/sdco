"""Self-check for generate_definitions.py: every template branch, the
gap-fill skip, foreign-term exclusion and block-strip idempotency -- against a
tiny in-memory graph, no fixture files.

Run: python tests/test_generate_definitions.py
"""

from rdflib import OWL, RDF, RDFS, BNode, Graph, Literal, Namespace, URIRef
from rdflib.collection import Collection
from rdflib.namespace import SKOS

from generate_definitions import BEGIN_MARKER, build_block, ensure_skos_prefix, strip_block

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
    for c in (S.PipeFabric, S.BAB, S.BAB2_A, S.Fissure, S.CrackFissure, S.Longitudinal, S.Described, S.Plain):
        g.add((c, RDF.type, OWL.Class))
    g.add((S.PipeFabric, RDFS.label, Literal("Pipe Fabric", lang="en")))
    g.add((S.Fissure, RDFS.label, Literal("Fissure", lang="en")))
    g.add((S.hasPipeFabricDamage, RDF.type, OWL.ObjectProperty))
    g.add((S.hasPipeFabricDamage, RDFS.label, Literal("has pipe fabric damage", lang="en")))
    g.add((S.hasDamageOrientation, RDF.type, OWL.ObjectProperty))
    g.add((S.hasDamageOrientation, RDFS.label, Literal("has damage orientation", lang="en")))

    # main code class under a category, with a filler
    g.add((S.BAB, OWL.equivalentClass, _restriction(g, M.hasConditionCode, has_value="BAB")))
    g.add((S.BAB, RDFS.subClassOf, S.PipeFabric))
    g.add((S.BAB, RDFS.subClassOf, _restriction(g, S.hasPipeFabricDamage, some_values_from=S.Fissure)))
    # characterization class
    lst = BNode()
    Collection(g, lst, [S.BAB, _restriction(g, M.hasCharacterization2, has_value="A")])
    inter = BNode()
    g.add((inter, RDF.type, OWL.Class))
    g.add((inter, OWL.intersectionOf, lst))
    g.add((S.BAB2_A, OWL.equivalentClass, inter))
    g.add((S.BAB2_A, RDFS.subClassOf, _restriction(g, S.hasDamageOrientation, some_values_from=S.Longitudinal)))
    # observation classes
    g.add((S.CrackFissure, RDFS.subClassOf, S.Fissure))
    g.add((S.BAB, RDFS.subClassOf, _restriction(g, S.hasPipeFabricDamage, some_values_from=S.CrackFissure)))
    # already described: must be skipped
    g.add((S.Described, RDFS.comment, Literal("hand written")))
    # plain class with a parent, property with parent and no range, foreign term
    g.add((S.Plain, RDFS.subClassOf, S.Described))
    g.add((S.hasSub, RDF.type, OWL.ObjectProperty))
    g.add((S.hasSub, RDFS.subPropertyOf, S.hasPipeFabricDamage))
    g.add((M.Foreign, RDF.type, OWL.Class))
    return g


def main() -> None:
    g = _fixture()
    block, n_added, n_skipped = build_block(g)
    lines = {ln.split(" ", 1)[0]: ln for ln in block.splitlines() if ln.startswith(":")}

    assert lines[":BAB"].count("main code BAB of DIN EN 13508-2") == 1, lines[":BAB"]
    assert "belongs to the category pipe fabric and is linked to" in lines[":BAB"], lines[":BAB"]
    assert "the class CrackFissure (crack fissure) through the property hasPipeFabricDamage" in lines[":BAB"], lines[":BAB"]
    assert "main code BAB whose second characterization is A" in lines[":BAB2_A"], lines[":BAB2_A"]
    assert "is linked to the class Longitudinal (longitudinal) through the property hasDamageOrientation" in lines[":BAB2_A"], lines[":BAB2_A"]
    assert "Observation recorded by the code BAB." in lines[":CrackFissure"], lines[":CrackFissure"]
    assert "Category of SDCO grouping the main codes BAB, e.g. BAB for" in lines[":PipeFabric"], lines[":PipeFabric"]
    assert "Class of SDCO that refines described." in lines[":Plain"], lines[":Plain"]
    assert "Property linking a condition report to a related individual. Subproperty of has pipe fabric damage." in lines[":hasSub"], lines[":hasSub"]
    assert ":Described" not in lines and ":Foreign" not in lines and ":Fissure" in lines
    assert n_skipped == 1, n_skipped
    assert all(" skos:definition " in ln and ln.endswith('"@en .') for ln in lines.values())

    # idempotent: strip removes exactly the block, re-adding it gives the same text
    base = "@prefix dcterms: <http://purl.org/dc/terms/> .\n:A a owl:Class .\n"
    with_block = base + "\n" + block + "\n"
    assert BEGIN_MARKER in with_block and strip_block(with_block).strip() == base.strip()
    assert strip_block(strip_block(with_block)) == strip_block(with_block)
    once = ensure_skos_prefix(base)
    assert "@prefix skos:" in once and ensure_skos_prefix(once) == once
    print("ok")


def test_generate_definitions():
    main()


if __name__ == "__main__":
    main()
