"""Tier 1 structural invariants over SDCO.rdf -- no reasoner, seconds.

Guards the two defects in docs/handover/plans/SDCO_Testing_Suite.md:
(1) classify_individuals()'s hardcoded 2-pass assumption that every
    owl:equivalentClass is plain-hasValue or one-level intersection (hasValue or xsd:pattern).
(2) owl:AllDisjointClasses / owl:disjointWith groups mixing characterization
    dimensions (a report can legitimately be both char1 "A" and char2 "A").
"""

from rdflib import DCTERMS, OWL, RDF, RDFS, Literal, Namespace, URIRef

M150 = Namespace("https://w3id.org/m150-onto#")
VANN = Namespace("http://purl.org/vocab/vann/")
SDCO = Namespace("https://w3id.org/sdco#")

CATEGORY_ROOTS = [
    SDCO.PipeFabric,
    SDCO.PipeInventory,
    SDCO.PipeOperation,
    SDCO.PipeOther,
    SDCO.NodeFabric,
    SDCO.NodeInventory,
    SDCO.NodeOperation,
    SDCO.NodeOther,
]

ALL_EQUIVALENT_CLASS_QUERY = """
PREFIX owl: <http://www.w3.org/2002/07/owl#>
SELECT ?cls ?def WHERE { ?cls owl:equivalentClass ?def . }
"""

PLAIN_DEF_QUERY = """
PREFIX owl: <http://www.w3.org/2002/07/owl#>
SELECT ?cls ?def WHERE {
  ?cls owl:equivalentClass ?def .
  ?def a owl:Restriction ; owl:onProperty ?p ; owl:hasValue ?v .
}
"""

INTERSECTION_DEF_QUERY = """
PREFIX rdf: <http://www.w3.org/1999/02/22-rdf-syntax-ns#>
PREFIX owl: <http://www.w3.org/2002/07/owl#>
SELECT ?cls ?def WHERE {
  ?cls owl:equivalentClass ?def .
  ?def owl:intersectionOf ?list .
  ?list rdf:rest*/rdf:first ?base .
  ?list rdf:rest*/rdf:first ?restr .
  ?restr a owl:Restriction ; owl:onProperty ?p ; owl:hasValue ?v .
  FILTER (?base != ?restr)
}
"""

PATTERN_DEF_QUERY = """
PREFIX rdf: <http://www.w3.org/1999/02/22-rdf-syntax-ns#>
PREFIX owl: <http://www.w3.org/2002/07/owl#>
PREFIX xsd: <http://www.w3.org/2001/XMLSchema#>
SELECT ?cls ?def WHERE {
  ?cls owl:equivalentClass ?def .
  ?def owl:intersectionOf ?list .
  ?list rdf:rest*/rdf:first ?base .
  ?list rdf:rest*/rdf:first ?restr .
  ?restr a owl:Restriction ; owl:onProperty ?p ;
         owl:someValuesFrom/owl:withRestrictions/rdf:rest*/rdf:first/xsd:pattern ?pat .
  FILTER (?base != ?restr)
}
"""

ALL_DISJOINT_GROUPS_QUERY = """
PREFIX rdf: <http://www.w3.org/1999/02/22-rdf-syntax-ns#>
PREFIX owl: <http://www.w3.org/2002/07/owl#>
SELECT ?grp ?member WHERE {
  ?grp a owl:AllDisjointClasses ;
       owl:members/rdf:rest*/rdf:first ?member .
}
"""

DISJOINT_WITH_QUERY = """
PREFIX owl: <http://www.w3.org/2002/07/owl#>
SELECT ?a ?b WHERE { ?a owl:disjointWith ?b . }
"""

SOME_VALUES_FROM_QUERY = """
PREFIX owl: <http://www.w3.org/2002/07/owl#>
SELECT ?prop ?filler WHERE {
  ?restr owl:onProperty ?prop ; owl:someValuesFrom ?filler .
  FILTER isIRI(?filler)  # a datatype filler (xsd:pattern slot) is a blank node
}
"""


def disjoint_groups(sdco_graph):
    """List of member-sets: one per AllDisjointClasses block, plus one 2-member
    set per inline owl:disjointWith pair."""
    groups: dict = {}
    for grp, member in sdco_graph.query(ALL_DISJOINT_GROUPS_QUERY):
        groups.setdefault(grp, set()).add(member)
    result = list(groups.values())
    for a, b in sdco_graph.query(DISJOINT_WITH_QUERY):
        result.append({a, b})
    return result


def characterization_props(defined_classes):
    """cls -> its hasCharacterization* property, for intersection-defined
    classes keyed on one. Plain-defined base codes have none."""
    props = {}
    for rec in defined_classes:
        if rec["kind"] == "intersection" and str(rec["prop"]).startswith(str(M150.hasCharacterization)):
            props[rec["cls"]] = rec["prop"]
    return props


def test_equivalentclass_shape_is_exhaustive(sdco_graph):
    all_defs = set(sdco_graph.query(ALL_EQUIVALENT_CLASS_QUERY))
    plain_defs = set(sdco_graph.query(PLAIN_DEF_QUERY))
    intersection_defs = set(sdco_graph.query(INTERSECTION_DEF_QUERY))
    pattern_defs = set(sdco_graph.query(PATTERN_DEF_QUERY))

    assert not (plain_defs & intersection_defs or plain_defs & pattern_defs or intersection_defs & pattern_defs), \
        "a definition matched two shapes"
    assert all_defs == plain_defs | intersection_defs | pattern_defs, (
        f"equivalentClass definitions outside plain/intersection/pattern shape: "
        f"{all_defs - (plain_defs | intersection_defs | pattern_defs)}"
    )


def test_two_passes_suffice(defined_classes):
    intersection_defined = {rec["cls"] for rec in defined_classes if rec["kind"] == "intersection"}
    offenders = [
        rec["cls"] for rec in defined_classes
        if rec["kind"] == "intersection" and rec["base"] in intersection_defined
    ]
    assert not offenders, f"intersection classes whose base is itself intersection-defined: {offenders}"


def test_no_mixed_disjoint_groups(sdco_graph, defined_classes):
    char_prop = characterization_props(defined_classes)
    offenders = []
    for group in disjoint_groups(sdco_graph):
        props = {char_prop[m] for m in group if m in char_prop}
        if len(props) > 1:
            offenders.append((group, props))
    assert not offenders, f"disjoint groups mixing characterization dimensions: {offenders}"


def test_sibling_characterizations_are_pairwise_disjoint(sdco_graph, defined_classes):
    """Positive counterpart: within one (base, characterization property) family,
    every pair of sibling codes must be disjoint somewhere in the file."""
    disjoint_pairs = set()
    for group in disjoint_groups(sdco_graph):
        members = list(group)
        for i, a in enumerate(members):
            for b in members[i + 1:]:
                disjoint_pairs.add(frozenset((a, b)))

    families: dict = {}
    for rec in defined_classes:
        if rec["kind"] == "intersection" and str(rec["prop"]).startswith(str(M150.hasCharacterization)):
            families.setdefault((rec["base"], rec["prop"]), set()).add(rec["cls"])

    missing = []
    for (base, prop), members in families.items():
        members = list(members)
        for i, a in enumerate(members):
            for b in members[i + 1:]:
                if frozenset((a, b)) not in disjoint_pairs:
                    missing.append((base, prop, a, b))
    assert not missing, f"sibling characterization classes missing a disjointness axiom: {missing}"


def test_sibling_characterizations_share_one_property(sdco_graph, defined_classes):
    """Within one (base, characterization property) family, every sibling's
    someValuesFrom restriction must use the same object property -- all BAF
    char2 codes are causes, so all use hasDamageCause. No range on the
    hasDamage chain means a wrong property here is not a DL contradiction,
    so HermiT's coherence check can't catch it."""
    families: dict = {}
    for rec in defined_classes:
        if rec["kind"] == "intersection" and str(rec["prop"]).startswith(str(M150.hasCharacterization)):
            restriction_props = {
                sdco_graph.value(sup, OWL.onProperty)
                for sup in sdco_graph.objects(rec["cls"], RDFS.subClassOf)
                if sdco_graph.value(sup, OWL.someValuesFrom) is not None
                and sdco_graph.value(sup, OWL.onProperty) != SDCO.hasQuantification  # a quantity, not damage (#16)
            }
            families.setdefault((rec["base"], rec["prop"]), {})[rec["cls"]] = restriction_props

    mixed = []
    for (base, prop), members in families.items():
        used = set().union(*members.values())
        if len(used) > 1:
            mixed.append((base, prop, {cls: props for cls, props in members.items()}))
    assert not mixed, f"characterization families whose siblings use different object properties: {mixed}"


def test_no_duplicate_definitions(defined_classes):
    seen: dict = {}
    dupes = []
    for rec in defined_classes:
        sig = (rec["kind"], rec["base"], rec["prop"], rec["val"])
        if sig in seen and seen[sig] != rec["cls"]:
            dupes.append((sig, seen[sig], rec["cls"]))
        seen.setdefault(sig, rec["cls"])
    assert not dupes, f"two classes share the same defining (base, prop, val) signature: {dupes}"


def test_no_two_observation_classes_share_a_din_characterization_value(sdco_graph):
    # OOPS! scan of 0.7.2: OtherConnectionRepair and OtherRepairOfConnection both modelled BCB char1 (G).
    # Grouped citations such as "char2 (C)/(D)/(E)" mark a parent filler, not a duplicate, and are skipped.
    import re
    tok = re.compile(r"\b([A-Z]{3}) char([12])? \(([A-Z0-9]+)\)(?!/)")
    coded = set(sdco_graph.subjects(OWL.equivalentClass, None))
    owner: dict = {}
    for cls, text in sdco_graph.subject_objects(RDFS.isDefinedBy):
        if cls in coded or not str(cls).startswith(str(SDCO)):
            continue
        for code, idx, val in tok.findall(str(text)):
            owner.setdefault((code, idx or "1", val), set()).add(cls)
    dupes = {k: sorted(map(str, v)) for k, v in owner.items() if len(v) > 1}
    assert not dupes, f"DIN characterization values traced to more than one observation class: {dupes}"


def test_codes_are_plain_literals(defined_classes):
    offenders = [
        rec["cls"] for rec in defined_classes
        if rec["val"].datatype is not None or rec["val"].language is not None
    ]
    assert not offenders, f"code definitions using a non-plain literal: {offenders}"


def test_no_dangling_object_property_references(sdco_graph):
    declared_object_props = set(sdco_graph.subjects(RDF.type, OWL.ObjectProperty))
    declared_classes = set(sdco_graph.subjects(RDF.type, OWL.Class))

    missing_props = set()
    missing_fillers = set()
    for prop, filler in sdco_graph.query(SOME_VALUES_FROM_QUERY):
        if prop not in declared_object_props:
            missing_props.add(prop)
        if filler not in declared_classes:
            missing_fillers.add(filler)

    assert not missing_props, f"someValuesFrom onProperty not declared as owl:ObjectProperty in-file: {missing_props}"
    assert not missing_fillers, f"someValuesFrom filler not declared as owl:Class in-file: {missing_fillers}"


def test_every_code_reaches_a_category(sdco_graph, defined_classes):
    defined = {rec["cls"] for rec in defined_classes}
    reachable = set()
    for root in CATEGORY_ROOTS:
        q = f"""
        PREFIX rdfs: <http://www.w3.org/2000/01/rdf-schema#>
        SELECT ?cls WHERE {{ ?cls rdfs:subClassOf* <{root}> . }}
        """
        reachable |= {row[0] for row in sdco_graph.query(q)}

    orphans = defined - reachable
    assert not orphans, f"defined classes with no path to a category root: {orphans}"


def test_every_sdco_class_has_a_label(sdco_graph):
    missing = sorted(
        str(s) for s in sdco_graph.subjects(RDF.type, OWL.Class)
        if isinstance(s, URIRef)
        and str(s).startswith(str(SDCO))
        and all(l.language == "de" for l in sdco_graph.objects(s, RDFS.label))  # a German label does not count
    )
    assert not missing, f"SDCO classes with no English rdfs:label ({len(missing)}): {missing[:10]}"


def test_every_sdco_term_has_a_description(sdco_graph):
    skos_definition = URIRef("http://www.w3.org/2004/02/skos/core#definition")
    missing = sorted(
        str(s) for t in (OWL.Class, OWL.ObjectProperty, OWL.DatatypeProperty, OWL.AnnotationProperty)
        for s in sdco_graph.subjects(RDF.type, t)
        if isinstance(s, URIRef)
        and str(s).startswith(str(SDCO))
        and sdco_graph.value(s, RDFS.comment) is None
        and sdco_graph.value(s, skos_definition) is None
    )
    assert not missing, f"SDCO terms with no rdfs:comment or skos:definition ({len(missing)}): {missing[:10]}"


def test_every_property_has_a_label(sdco_graph):
    missing = sorted(
        str(s) for t in (OWL.ObjectProperty, OWL.DatatypeProperty, OWL.AnnotationProperty)
        for s in sdco_graph.subjects(RDF.type, t)
        if isinstance(s, URIRef)
        and all(l.language == "de" for l in sdco_graph.objects(s, RDFS.label))  # a German label does not count
    )
    assert not missing, f"properties with no English rdfs:label ({len(missing)}): {missing[:10]}"


def test_ontology_has_fair_metadata(sdco_graph):
    onto = URIRef("https://w3id.org/sdco")
    for p in ("title", "description", "creator", "license", "created", "modified",
              "issued", "publisher", "contributor", "source", "bibliographicCitation"):
        assert (onto, DCTERMS[p], None) in sdco_graph, f"owl:Ontology lacks dcterms:{p}"
    assert (onto, VANN.preferredNamespacePrefix, Literal("sdco")) in sdco_graph
    assert (onto, URIRef("http://purl.org/ontology/bibo/doi"), None) in sdco_graph, "owl:Ontology lacks bibo:doi"


def test_every_code_class_is_traced_to_the_standard(sdco_graph):
    # Code classes are exactly those with an owl:equivalentClass definition.
    missing = sorted(
        str(s) for s in sdco_graph.subjects(OWL.equivalentClass, None)
        if isinstance(s, URIRef)
        and str(s).startswith(str(SDCO))
        and not str(sdco_graph.value(s, RDFS.isDefinedBy) or "").startswith("DIN EN 13508-2, main code ")
    )
    assert not missing, f"code classes with no DIN EN 13508-2 rdfs:isDefinedBy ({len(missing)}): {missing[:10]}"



# SDCO's own groupings (no DIN concept behind them).
UNTRACED_OBSERVATION_CLASSES = {
    "Cause", "Location", "OtherObservation", "ConnectingPipelineDischargeDirection",
}


def test_every_observation_class_is_traced_to_the_standard(sdco_graph):
    seen, todo = set(), [SDCO.Observation, SDCO.Quantification]  # quantity classes are traced too (#16)
    while todo:
        for s in sdco_graph.subjects(RDFS.subClassOf, todo.pop()):
            if isinstance(s, URIRef) and s not in seen:
                seen.add(s)
                todo.append(s)
    traced = {s.split("#")[1] for s in seen if str(sdco_graph.value(s, RDFS.isDefinedBy) or "").startswith("DIN EN 13508-2, ")}
    names = {s.split("#")[1] for s in seen}
    assert names - traced == UNTRACED_OBSERVATION_CLASSES, (
        f"untraced: {sorted(names - traced - UNTRACED_OBSERVATION_CLASSES)}; "
        f"stale exceptions: {sorted(UNTRACED_OBSERVATION_CLASSES & traced)}")

def test_din_clause_rows_are_traced_to_the_standard(sdco_graph):
    from pathlib import Path
    from generate_isdefinedby import read_clauses

    clauses = read_clauses(Path(__file__).resolve().parent.parent / "scripts" / "authoring" / "observation_comments.csv")
    wrong = sorted(
        name for name, clause in clauses.items()
        if str(sdco_graph.value(SDCO[name], RDFS.isDefinedBy)) != f"DIN EN 13508-2, {clause}"
    )
    assert not wrong, f"din_clause rows not reflected in rdfs:isDefinedBy ({len(wrong)}): {wrong[:10]}"


def test_characterization_class_name_matches_its_value(defined_classes):
    # Naming: main codes are named after their code (BAB); characterizations CODE[N]_V
    # (digit optional, e.g. BDD_A), where V and N must match the axiom.
    bad = []
    for r in defined_classes:
        name = str(r["cls"]).rsplit("#", 1)[-1]
        if r["kind"] == "plain":
            if name != str(r["val"]):
                bad.append(f"{name}: code={r['val']}")
            continue
        digit, _, suffix = name.partition("_")
        n = str(r["prop"])[-1]
        if suffix != str(r["val"]) or (digit[3:] and digit[3:] != n):
            bad.append(f"{name}: char{n}={r['val']}")
    assert not bad, f"class name disagrees with its defining axiom: {bad}"


def test_every_object_property_has_domain_and_range(sdco_graph):
    props = [
        p for p in sdco_graph.subjects(RDF.type, OWL.ObjectProperty)
        if isinstance(p, URIRef) and str(p).startswith(str(SDCO))
    ]
    assert props

    def inherited(p, pred):
        return any(
            sdco_graph.value(a, pred) is not None
            for a in sdco_graph.transitive_objects(p, RDFS.subPropertyOf)
        )

    missing = sorted(
        f"{p} ({pred.split('#')[-1]})"
        for p in props for pred in (RDFS.domain, RDFS.range)
        if not inherited(p, pred)
    )
    assert not missing, f"object properties without domain/range (own or inherited): {missing}"


def test_observation_subclasses_are_pairwise_disjoint(sdco_graph):
    subs = {s for s in sdco_graph.subjects(RDFS.subClassOf, SDCO.Observation) if isinstance(s, URIRef)}
    assert len(subs) == 6, f"expected six Observation subclasses, found {sorted(subs)}"

    def disjoint(a, b):
        if (a, OWL.disjointWith, b) in sdco_graph or (b, OWL.disjointWith, a) in sdco_graph:
            return True
        return any(
            a in members and b in members
            for g in sdco_graph.subjects(RDF.type, OWL.AllDisjointClasses)
            for members in [set(sdco_graph.items(sdco_graph.value(g, OWL.members)))]
        )

    ordered = sorted(subs)
    bad = [(a, b) for i, a in enumerate(ordered) for b in ordered[i + 1:] if not disjoint(a, b)]
    assert not bad, f"Observation subclasses not disjoint: {bad}"
    # Families that must be fully disjoint. Until 2026-12-10 single members were missing from their group
    # (PipeInventory; BAA, BAB, BAC; MissingWallSurface; UnableToLiftCover; OtherBenching).
    pairs = {frozenset((a, b)) for group in disjoint_groups(sdco_graph) for a in group for b in group if a != b}
    families = [set(CATEGORY_ROOTS)] + [
        {s for s in sdco_graph.subjects(RDFS.subClassOf, p) if isinstance(s, URIRef)}
        for p in [*CATEGORY_ROOTS, SDCO.Surface, SDCO.Cause]
    ]
    # DIN EN 13508-2 Table 12, DCA characterization 2 = A, B, C, D, Z (by hand from the standard)
    families.append({SDCO[n] for n in ("ChannelInBenching", "ConnectionDischargeBenching", "RampChannelBenching",
                                       "PipeUnderBenching", "OtherBenching")})
    assert sum(map(len, families[1:9])) == 80, "expected the 80 main codes under the eight categories"
    open_pairs = [(a, b) for f in families for a in f for b in f if a < b and frozenset((a, b)) not in pairs]
    assert not open_pairs, f"not disjoint: {open_pairs}"
    # The three roots too, so that a quantity on a damage property (or damage on hasQuantification) is unsatisfiable.
    assert disjoint(SDCO.Observation, SDCO.Quantification)
    assert disjoint(SDCO.Observation, SDCO.Reference)
    assert disjoint(SDCO.Quantification, SDCO.Reference)
    assert (SDCO.StructuralDefect, OWL.disjointWith, SDCO.OperationalDefect) in sdco_graph or (
        SDCO.OperationalDefect, OWL.disjointWith, SDCO.StructuralDefect) in sdco_graph


def test_every_sdco_term_has_a_german_label(sdco_graph):
    bad = {}
    for t in (OWL.Class, OWL.ObjectProperty, OWL.DatatypeProperty, OWL.AnnotationProperty):
        for s in sdco_graph.subjects(RDF.type, t):
            if not (isinstance(s, URIRef) and str(s).startswith(str(SDCO))):
                continue
            labels = list(sdco_graph.objects(s, RDFS.label))
            if not any(getattr(l, "language", None) == "en" for l in labels):
                continue
            n_de = sum(1 for l in labels if getattr(l, "language", None) == "de")
            if n_de != 1:
                bad[str(s)] = n_de
    assert not bad, f"SDCO terms without exactly one @de rdfs:label ({len(bad)}): {list(bad.items())[:10]}"


# Hand-written from DIN EN 13508-2 (Table 12 DCH/DCM, Table 13 DDE; same values as Table 7 BDE char2),
# not read from SDCO.rdf. Regression for the letter defects fixed in 0.6.0 (DCH, DCM, DDE2, DAE, the E values).
DIN_LETTER_FILLERS = {
    # DCH: A = benching defective, B = benching not defective, C = no benching
    "DCH_A": "DefectiveBenching", "DCH_B": "WorkingBenching", "DCH_C": "NoBenching",
    # DCM: A = trap present with no defects, B = trap missing, C = trap defective
    "DCM_A": "WorkingGritTrap", "DCM_B": "MissingGritTrap", "DCM_C": "DefectiveGritTrap",
    # DDE char2: A = wastewater discharging into a surface-water drain, B = surface water into a wastewater drain, C = not wrongly connected
    "DDE2_A": "WronglyConnectedIncomingWastewaterPipe", "DDE2_B": "WronglyConnectedIncomingSurfaceWaterPipe",
    "DDE2_C": "CorrectConnection",
    # DAE (Table 10): mortar missing, as BAE (Table 4)
    "DAE": "MissingMortar", "BAE": "MissingMortar",
    # BDD / BDE char1 / DDE char1 E (Tables 7, 13): turbid and coloured, so both fillers
    "BDD_E": {"TurbidWastewater", "ColouredWastewater"},
    "BDE1_E": {"TurbidWastewater", "ColouredWastewater"},
    "DDE1_E": {"TurbidWastewater", "ColouredWastewater"},
}


def test_code_letters_match_din(sdco_graph):
    for cls, expected in DIN_LETTER_FILLERS.items():
        fillers = {
            str(sdco_graph.value(r, OWL.someValuesFrom)).rsplit("#", 1)[1]
            for r in sdco_graph.objects(SDCO[cls], RDFS.subClassOf)
            if sdco_graph.value(r, OWL.someValuesFrom) is not None
            and sdco_graph.value(r, OWL.onProperty) != SDCO.hasQuantification  # quantities are tested in test_quantifications.py
        }
        expected = expected if isinstance(expected, set) else {expected}
        assert fillers == expected, f"{cls}: {fillers}, DIN says {expected}"


def test_injection_repairs_are_subclasses_of_the_node_injection_repair(sdco_graph):
    # Issue #26: DCB C (injection of sealing material) is the general class; BCB C and BCB D are its pipe-specific subclasses.
    for sub in (SDCO.InjectedMortarRepair, SDCO.OtherInjectedSealingMaterialRepair):
        assert (sub, RDFS.subClassOf, SDCO.InjectedSealingMaterialRepair) in sdco_graph
