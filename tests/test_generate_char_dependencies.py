"""Self-check for generate_char_dependencies.py against a tiny in-memory graph.

Run: python tests/test_generate_char_dependencies.py
"""

from rdflib import OWL, RDF, RDFS, Graph, Namespace

from generate_char_dependencies import BEGIN_MARKER, build_block, strip_block

S = Namespace("https://l-jamora.github.io/sdco#")


def _fixture() -> Graph:
    g = Graph()
    for c in (S.BAD, S.BAD1_A, S.BAD1_B, S.BAD2_A, S.BAD2_B, S.BAK, S.BAK2_A):
        g.add((c, RDF.type, OWL.Class))
    for c in (S.BAD1_A, S.BAD1_B, S.BAD2_A, S.BAD2_B):
        g.add((c, RDFS.subClassOf, S.BAD))
    g.add((S.BAK2_A, RDFS.subClassOf, S.BAK))
    return g


def main() -> None:
    g = _fixture()
    block, n = build_block(g, [{"code": "BAD", "char1": "B", "char2_rule": "required", "din_clause": ""}])
    assert n == 2 and ":BAD2_A rdfs:subClassOf :BAD1_B ." in block and ":BAD2_B rdfs:subClassOf :BAD1_B ." in block
    assert "BAK" not in block  # unconditional codes get no rule
    for bad in ({"code": "BAD", "char1": "C", "char2_rule": "required"},
                {"code": "BAD", "char1": "B", "char2_rule": "maybe"},
                {"code": "BAK", "char1": "A", "char2_rule": "required"}):
        try:
            build_block(g, [bad])
        except ValueError:
            continue
        raise AssertionError(f"expected ValueError for {bad}")
    text = "@prefix : <x#> .\n:A a owl:Class .\n"
    with_block = text + "\n" + block + "\n"
    assert BEGIN_MARKER in with_block and strip_block(with_block).strip() == text.strip()
    print("ok")


def test_generate_char_dependencies():
    main()


if __name__ == "__main__":
    main()
