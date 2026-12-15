# Changelog

## [Unreleased]

## [0.10.2] - 2026-12-15

Patch release: the competency questions are numbered as in the paper. The ontology's classes and axioms and all query results are unchanged.

### Changed

- Competency questions renumbered in `make cq`, the tests and the synthetic example: the former CQ10 (quantifications that depend on characterization 1) is now CQ5, and the former CQ5-CQ9 are now CQ6-CQ10. CQ1-CQ4 and CQ11 keep their numbers. CQ1-CQ5 run over `SDCO.rdf` alone, CQ6-CQ11 over inspection data. Entries below use the old numbers.

## [0.10.1] - 2026-12-10

Patch release: disjointness axioms completed after an audit of all classes against the code tables of DIN EN 13508-2. Classification, materialization and validation results are unchanged.

### Added

- `Observation`, `Quantification` and `Reference` are declared disjoint (`owl:AllDisjointClasses`), so that a class with a quantity on a damage property, or with damage on `hasQuantification`, is unsatisfiable.

### Fixed

- `PipeInventory` was missing from the disjointness axiom of the reference categories; all eight are now pairwise disjoint.
- Audit of all classes for the same kind of omission: `BAA`, `BAB` and `BAC` were missing from the disjointness axiom of the pipe fabric codes, `UnableToLiftCover` (DDC characterization 1 = A) from that of the causes, `OtherBenching` (DCA characterization 2 = Z) from that of the benching designs, and the axiom of the surface damage named `MissingWallBreakOrCollapse` (BAC) instead of `MissingWallSurface` (BAF, DAF). Each case was checked against the code tables of the standard, and a structural test now checks these families completely.
- Tests: `test_mutation_is_detected` failed at random when it picked one of the pattern-defined classes (`BCD_X`, `BCE_X`, `DCG1_X`, `DCO_X`); the two mutations now use the classes of the original defects (`BAI1_Z`, `BCA1_A`).
- Tests: the trace check also covers the 29 `Quantification` subclasses, and the label checks require an English label (a German one alone no longer passes). The ontology already met both.

## [0.10.0] - 2026-12-10

Minor release: SDCO states what quantifications measure and in which unit (#16), and authority-defined codes are classified and accepted by the shapes (#17). The findings on the synthetic example are unchanged; the materialized files additionally contain the quantifications.

### Added

- Two competency questions on quantifications in `make cq`: CQ10 (for which codes characterization 1 decides whether the quantification applies or what it measures, and in which unit: 10 main codes) and CQ11 (condition reports with a cross-section reduction of at least 10%: 9 on the DWA example, 0 on the synthetic example, same answer from the literal baseline). `tests/test_competency_questions.py` checks both.
- Issue #16: SDCO states what a condition report's quantification measures and in which unit. New class `Quantification` with 29 subclasses (`CrackWidth`, `CrossSectionReduction`, ..., `GasConcentration`), each with its unit (`qudt:hasUnit value unit:MilliM`, `PERCENT`, `DEG`, `NUM` or `PPM`; none for `ChannelWidth` and `ChannelHeight`, the standard states none) and the M150-Onto field it is recorded in (`recordedInField`). New properties `hasQuantification` (report to quantity), `hasLowerValue` and `hasUpperValue`; QUDT terms are referenced, not imported. The code classes carry `hasQuantification some <quantity>`, on the main code or on each characterization 1 class where the meaning depends on it (78 code-quantity pairs on 72 classes). Source: `scripts/authoring/quantifications.csv` and `generate_quantifications.py` (a block in `SDCO.rdf`, run by `make regen`). Labels, definitions, `isDefinedBy` and German labels (terms checked against the German edition of the standard) for the new terms come from the existing generators. The eight open-issue editorial notes (BAD, BAJ, BAK, BAL, DAJ, DAK, DAL, DAR) are removed.
- Materialization: a second query creates one node per quantity where the report has a value (`<report>_hasQuantification_<class>`, with type, unit, lower and upper value). Quantification 2 is the upper limit of a range unless the code has a quantity of its own in field 2 (BCA, DCG, DCI, DCO, BDF, DDF). The finding query skips `hasQuantification`: the finding counts are unchanged (DWA example 167 findings = 334 triples, plus 61 quantifications = 305 triples; synthetic example 106 findings = 212 triples, plus 11 quantifications = 55 triples). Works with `--reason`.
- SHACL shapes: plausibility checks for quantification values, derived from the axioms: warnings for a negative value, a percentage outside 0-100, a count that is not a whole number and a lower limit above the upper (also on the upper limit of a range and on field-2 quantities); info for a value where SDCO defines no quantity for the code and characterization 1 (not for BCD, BCE, DCA, whose values are references, and not for a missing or `YY` characterization 1). 208 shapes instead of 94. The DWA example still gives 1 violation, 0 warnings, 8 infos.
- Tests: `tests/test_quantifications.py` (5 Tier 1 and 1 reasoner test; 61 + 7 in total, 63 + 7 with the competency question tests), with the code table written by hand from the design.

### Fixed

- Issue #17: authority-defined characterization 1 values (X-prefixed, e.g. `XP` on BCD/BCE, `XA` on DCG/DCO) are now classified and accepted by the generated SHACL shapes. `BCD_X`, `BCE_X`, `DCG1_X` and `DCO_X` were defined by `hasCharacterization1 value "X"`; they now use `someValuesFrom` over an `xsd:string` pattern `X.*` (matches every X-prefixed value), each with a scope note that the meaning is defined by the employing authority. The "open issue" editorial notes on `BCD` and `BCE` are removed. On the M150 example the SHACL result goes from 9 violations to 1 (a real error, BDC with `Y`) plus 8 infos; the materialization gains 8 `SpecialNodeType` findings (334 instead of 318 triples).
- BDF and DDF with only quantification 2 (ppm) were reported as missing a quantification; either quantification is now enough (`quantification_any` in `code_requirements.csv`).

### Changed

- SHACL shapes: characterization 1 also accepts `YY` (cannot be observed) on every code that has characterization 1, and X-prefixed values on the four open codes (read from the axioms, not listed in the script). Both are reported as `sh:Info` (authority-defined value, meaning not defined in SDCO; recorded as not observable), so they do not break conformance; BDE has its own `YY` class and gets no Info for it. `XA` on BAB or `X` in characterization 2 stay violations.
- `classify_individuals()` has a third SPARQL rule for the pattern shape; the explainer and the label, definition and `isDefinedBy` generators read it (labels and traces unchanged; the definitions of `BCD_X`, `BCE_X`, `DCO_X` now say "starts with X").
- Pellet 2.3.1 does not support `xsd:pattern`: running Pellet directly on `SDCO.rdf` throws an exception (HermiT works). `materialize_object_properties.py --reason --reasoner pellet` therefore replaces each pattern datatype by an enumeration of the matching values in the data before reasoning (`pattern_datatypes_to_enumerations`).
- Tests: three fixture condition reports (BCD `XP`, DCG `XA`, DCO `XA`, expected types from HermiT), a shapes test for X and YY, pattern cases in the classify and conftest/structure queries (56 + 6 instead of 54 + 6).
- WIDOCO documentation in `docs/` rebuilt for 0.10.0.

## [0.9.3] - 2026-12-10

Patch release: fixes in the test suite. No change to classes, properties or axioms; the derived output is unchanged.

### Fixed

- Tests (count unchanged, 54 + 6): the HermiT comparison covers all 504 defined code classes instead of only those in the fixture; the name check also covers the 80 main codes; the `AllDisjointClasses` test reads the members of one group instead of all groups; the `apply_comments` test no longer contains an assertion that cannot fail.
- `apply_comments.py` escapes quotes and newlines in comments; a comment ending in a quote was written as invalid Turtle. `SDCO.rdf` is not affected.
- `tests/fixtures/test_individuals_materialized.rdf` regenerated in the Skolemized form used since 0.8.0.

### Changed

- WIDOCO documentation in `docs/` rebuilt for 0.9.3.

## [0.9.2] - 2026-12-09

Patch release: injection repair hierarchy (#26) and scope note on `Reference` (#25). The derived output is unchanged (the synthetic materialization is identical).

### Fixed

- Issue #26: `InjectedMortarRepair` (BCB char1 C) and `OtherInjectedSealingMaterialRepair` (BCB char1 D) are now subclasses of `InjectedSealingMaterialRepair` (DCB char C), which covers both. Their direct `PointRepair` parent is dropped as redundant (still a subclass through `InjectedSealingMaterialRepair`). The comments of the three classes state the hierarchy, `OtherInjectedSealingMaterialRepair` gets one, and the open-issue editorial notes are removed. Checked by `tests/test_structure.py::test_injection_repairs_are_subclasses_of_the_node_injection_repair`.

### Changed

- Issue #25: `sdco:Reference` keeps its IRI and labels and is deliberately not linked to `m150-onto:Reference`. A subclass or equivalence axiom makes 505 classes unsatisfiable (HermiT), because M150-Onto declares `Reference` and `Report` disjoint and the SDCO code classes are condition reports. The scope note on `Reference` now says so, and its open-issue editorial note is removed.
- WIDOCO documentation in `docs/` rebuilt for 0.9.2.

## [0.9.1] - 2026-12-08

Patch release: author and contributor metadata (requested by LOV before listing). No change to classes, properties or axioms; the derived output is unchanged.

### Changed

- `dcterms:creator` and `dcterms:contributor` of the ontology header carry ORCIDs, in the same "Name (ORCID URL)" form as M150-Onto: creator Luis Jamora, sole contributor Raquel Valles Gómez. Peter Gölzhäuser, Hendrik Morgenstern and Katharina Klemt-Albert are no longer listed as contributors. `sdco-dot.ttl` gives the creator's ORCID too.
- WIDOCO documentation in `docs/` rebuilt for 0.9.1.
- `make release-bundle` packs M150-Onto v0.10.1 by default.

## [0.9.0] - 2026-12-08

Minor release: optional DOT alignment module, pinned DIN edition, scope and editorial notes. No change to the logical axioms of SDCO.rdf; the derived output is unchanged.

### Added

- `sdco-dot.ttl`: optional alignment module to DOT 0.8 (`sdco:Defect` ⊑ `dot:ClassifiedDamage`, `sdco:StructuralDefect` ⊑ `dot:StructuralDamage`, `sdco:OperationalDefect` ⊑ `dot:Defect`), subclass axioms only; `SDCO.rdf` does not import it. Checked by `tests/test_dot_alignment.py`.
- `skos:scopeNote` on `Reference` and the eight category classes (`PipeFabric` ... `NodeOther`): their instances are condition reports, not pipes or nodes. No class was renamed.
- `skos:editorialNote` marking known gaps of the open issues #16 (quantification 1 depends on characterization 1: BAK, BAL, BAJ, BAD, DAK, DAL, DAJ, DAR), #17 (BCD, BCE), #18 (`hasTerminationReason`), #25 (`Reference`) and #26 (the three injection repair classes).

### Fixed

- German labels checked against the German edition DIN EN 13508-2:2011-08. The DCK classes were labeled "Durchflussregulierung durch ..."; the standard names the main code "Abflussregulierung" and uses "Durchflussregulierung" only for characterization 2 (A). Now `FlowControl` = "Abflussregulierung", its char1 classes "Abflussregulierung durch ...", `ContinuationFlowControl` = "Durchflussregulierung". Values defined by the employing authority (X) are labeled "Vom Auftraggeber definierte/r ..." as in the standard, `NodeType` "Art des Knotens".
- `StructuralDefect` is labeled "Baulicher Schaden" (was "Struktureller Schaden"), matching "bauliche/betriebliche Probleme" in the standard and the usual DWA wording; the four fabric/operation damage properties follow ("hat baulichen/betrieblichen Schaden am Rohr/Knoten").
- 32 labels of `labels_de.csv` moved from `check` to `sure` after the comparison (found verbatim, or composed from the code heading and "andere (Z)"); 45 remain `check`, all SDCO's own terms (properties and groupings).

### Changed

- `dcterms:source` of the ontology header now pins the edition: `DIN EN 13508-2:2011-08 (EN 13508-2:2003+A1:2011)`. README names the edition.
- `derived/m150-onto-parsed_materialized.rdf` is no longer tracked: it was derived from the copyrighted DWA-M 150 example dataset. `derived/*_materialized.*` is now git-ignored; `make materialize` still writes it locally. Earlier releases still contain the file.
- New local, git-ignored folders `examples/dwa/`, `examples/burgstr/` and `examples/wuerselen/` for the DWA-M 150 example and real municipal data, each with its own `.gitignore`; only that file is tracked.

## [0.8.0] - 2026-12-05

Minor release with a breaking change of the derived output format. No change to the SDCO axioms.

### Changed

- **Breaking change of the derived output format.** The materialization (`materialize_object_properties.py`, `CONSTRUCT_QUERY`) no longer emits class-valued triples such as `:Report :hasPipeFabricDamage :CrackFissure`, which punned the class as an individual and made the range axioms infer `:CrackFissure a :StructuralDefect`. Each finding now gives two triples: `:Report :hasPipeFabricDamage :Report_hasPipeFabricDamage_CrackFissure` and `:Report_hasPipeFabricDamage_CrackFissure a :CrackFissure` (Skolem IRI `<report>_<property>_<filler>`, deterministic, no blank nodes). Triple counts double (synthetic example 106 findings = 212 triples; DWA example 159 findings = 318 triples). Queries over the output read the filler through one more hop (`:hasPipeFabricDamage/a ?cls`); the competency queries, the severity map, the explainer and `check_synthetic.py` were adapted, answers are unchanged.

## [0.7.3] - 2026-12-05

Patch release. Fixes found by an OOPS! pitfall scan of 0.7.2 and the new test below, all checked against DIN EN 13508-2.

### Removed

- `OtherRepairOfConnection` (BCB char1 G) duplicated `OtherConnectionRepair` (DCB char F); the standard words both values identically. `BCB_G` now links to `OtherConnectionRepair` through `hasPipeInventoryFeature`. Data that used the removed IRI should use `OtherConnectionRepair`.

### Fixed

- `InjectedSealingMaterialRepair` was traced to BCB char1 D as well as DCB char C. BCB D is the narrower "other injected sealing material" (`OtherInjectedSealingMaterialRepair`), since BCB lists mortar separately; the class is now traced to DCB C only. Whether the hierarchy should state that DCB C covers BCB C and D is open in issue #26.
- `BAC` carried a stray `rdfs:comment` ("Break/Collapse"); it now has a generated `skos:definition` like every other code class.
- The comments of ten `PointRepair` subclasses claimed that the pipe-side BCB values had no `someValuesFrom` link and were not materialized; all BCB values have been linked for some time, so the false clauses are removed.

### Added

- Structural test: no two observation classes are traced to the same characterization value of the standard (grouped citations such as "(C)/(D)/(E)" are skipped).

## [0.7.2] - 2026-12-05

Patch release. No change to the SDCO axioms.

### Changed

- Requires m150-onto 0.10.0, which aligns its agents with FOAF and its components and geometry with GeoSPARQL 1.1 (declared, not imported, so SDCO's import closure, reasoning and counts are unchanged); the release bundle and `make verify` are pinned to v0.10.0.

## [0.7.1] - 2026-12-03

Patch release. No change to the ontology axioms.

### Changed

- Requires m150-onto 0.9.1, which removes the five leftover example individuals (`Manhole001`-`003`, `PipeSection001`-`002`); the release bundle and `make verify` are pinned to v0.9.1.

### Fixed

- The test fixture `tests/fixtures/test_individuals.rdf` referenced `m150-onto#PipeSection001` (one of the removed individuals); it now points to its own `test_individuals#0_PipeSection001`.

## [0.7.0] - 2026-12-03

Persistent identifiers: the ontology moves from GitHub Pages IRIs to w3id.org, so that IRIs stay stable independent of the hosting (motivated by the FOOPS! checks on persistent identifiers, version IRI, URI resolution and findability; issues #21 and #24). The class and property names are unchanged, only the namespace changes.

### Breaking

- The SDCO ontology IRI is now `https://w3id.org/sdco` and its namespace `https://w3id.org/sdco#` (was `https://l-jamora.github.io/sdco#`); the version IRI is `https://w3id.org/sdco/0.7.0` (`owl:priorVersion` points to the 0.6.0 version IRI on the old host).
- The imported M150-Onto moves the same way: `owl:imports <https://w3id.org/m150-onto>`, namespace `https://w3id.org/m150-onto#`. This requires m150-onto 0.9.0; the release bundle and `make verify` now use the tag v0.9.0.
- What users must change: prefixes and queries that use `https://l-jamora.github.io/sdco#` or `.../m150-onto#`; `owl:imports` statements; catalog entries (`catalog-v001.xml` now maps `https://w3id.org/m150-onto` to `../m150-onto/m150-onto.rdf`); and regenerate parsed and materialized data (parse again with m150-onto 0.9.0, then `make materialize`), because individuals and derived triples carry the old IRIs.
- The severity vocabulary namespace is now `https://w3id.org/sdco/severity#`.

### Added

- `rdfs:comment` in the ontology header (Linked Open Vocabularies metadata).

### Fixed

- The logo on the WIDOCO page is shown at a readable size (160 px high instead of WIDOCO's malformed `width="50/"`); `build_docs.py` applies the fix on every rebuild (issue #23).

## [0.6.0] - 2026-12-02

German labels, DIN letter fixes from a full audit of the code classes, and requirement checks for quantifications and clock positions in the SHACL shapes. As before, the severity layer ships only the `illustrative` rule set (invented thresholds, not DWA-M 149-3).

### Added

- SHACL: a missing characterization 1 is a `sh:Warning` (incomplete record), not a violation; the validation summary counts violations, warnings and infos.
- `scripts/authoring/code_requirements.csv`: per main code, the quantification and circumferential (clock) locations DIN EN 13508-2 asks for (Tables 4–7, 10–13; codes, letters and table references only), filled by hand. `generate_shapes.py` checks them: a missing required value is a `sh:Warning`, a missing recommended one a `sh:Info`; rows that depend on characterization 1 get their own SPARQL-based shape. A clock value `00` (M150 placeholder) counts as missing. Hand-written tests in `tests/test_shapes.py`; the synthetic example expects 20 warnings and 57 infos (`EXPECTED.md`, `check_synthetic.py`).
- German labels: an `@de` `rdfs:label` for every class and property (issue #14), generated by `scripts/authoring/generate_labels_de.py` from the reviewed `scripts/authoring/labels_de.csv` (terms of the German edition of DIN EN 13508-2, labels only, rows marked `check` await review); `make regen` runs it last, `tests/test_structure.py::test_every_sdco_term_has_a_german_label` guards it. The English generators now ignore `@de` labels.

### Changed

- The release bundle and `make verify` use the sibling `m150-onto` at tag v0.8.0 (was v0.6.1). Its schema change moves geometry records from the `*Data` grouping properties to `hasGeometryObject`/`hasGeometryPoint`; `severity/build_map.py` follows it, and the synthetic parsed file was regenerated (map unchanged).
- HermiT is no longer used or quoted for the full-dataset comparison: Pellet is the oracle for full datasets (108 reports, 207.5 s realize / 231 s total, output identical to the fast path); HermiT stays the reference for the test fixtures and the reasoning test tier.

### Fixed

- Typo in a class name: `ConnectionDischargeBneching` is now `ConnectionDischargeBenching` (DCA characterization 2 B). This changes the class IRI; queries using the old name must be updated.
- Characterization letters that disagreed with DIN EN 13508-2 (found by an audit of all 423 characterization classes against the English and German editions): `DCH` A/B/C now point to defective benching, working (not defective) benching and no benching (were no, defective, working); `DCM` A and C now point to working grit trap (present, no defects) and defective grit trap (were swapped); `DDE` characterization 2 A and B now point to the wrongly connected wastewater pipe and surface-water pipe (were swapped, so DDE disagreed with BDE). Labels, definitions, `rdfs:isDefinedBy` and the German labels follow; the synthetic example's `DCH` char B report now classifies as `WorkingBenching` (EXPECTED.md, `check_synthetic.py`, shipped materialized file and map updated). Regression test `tests/test_structure.py::test_code_letters_match_din`.
- `DAE` (node, missing mortar) now points to `MissingMortar`, as `BAE` does; it was mapped onto `MissingBrickworkOrMasonry`.
- The value E of `BDD`, `BDE` characterization 1 and `DDE` characterization 1 (turbid and coloured) is now two plain `someValuesFrom` restrictions, `TurbidWastewater` and `ColouredWastewater`. `BDD`/`BDE` had them inside one anonymous `owl:intersectionOf`, which the materialization query and the label/definition generators did not follow, so these reports got no `hasWater` triple; `DDE` E pointed to `TurbidWastewater` only.

## [0.5.1] - 2026-12-02

Reproducibility release for the journal paper: the competency-question queries behind its baseline comparison are now published and checked. The ontology content is unchanged apart from the version annotations. As in 0.4.0–0.5.0, the severity layer ships only the `illustrative` rule set (invented thresholds, not DWA-M 149-3), so its condition classes must not be read as DWA-M 149-3 assessments.

### Added

- `scripts/pipeline/competency_questions.py` (`make cq [DATA=<parsed file>]`): the competency questions CQ1–CQ4 over `SDCO.rdf`, and CQ5–CQ9 over a parsed DWA M 150 file twice, via SDCO (taxonomy and materialized triples) and via a baseline over the raw M150-Onto literals. Exits 1 if any answer differs; prints the SDCO classes, code literals and triple patterns of each query. On the DWA-M 150 example: 3, 3, 2, 8 and 5 answers, all identical to the baseline.
- Synthetic example: CQ5–CQ9 answers 4, 3, 1, 9 and 3, written by hand from the per-report table in `examples/synthetic/EXPECTED.md` before the run and asserted in `check_synthetic.py` (`CQ_ANSWERS`), so `make verify` covers them.

### Changed

- The release bundle and `make verify` use the sibling `m150-onto` at tag v0.6.1 (was v0.5.0).
- `owl:versionIRI`/`owl:versionInfo` bumped to `0.5.1`, `owl:priorVersion` to 0.5.0, `dcterms:modified` 2026-12-02; WIDOCO documentation regenerated.

## [0.5.0] - 2026-12-01

Axiomatization release. The object properties get domains, ranges and stricter characteristics, the disjointness of the observation categories is completed, and characterization 2 of BAD/DAD/BAI/DAI now depends on characterization 1 in both OWL and SHACL. This changes what a reasoner infers (reports are no longer inferred to be `Defect`s) and what validation reports, hence a minor release. Materialization of the DWA-M 150 example is unchanged (141 triples, fast path and Pellet identical). The documentation site is now generated with WIDOCO. As in 0.4.0–0.4.3, the severity layer ships only the `illustrative` rule set (invented thresholds, not DWA-M 149-3), so its condition classes must not be read as DWA-M 149-3 assessments.

### Added

- `rdfs:domain` and `rdfs:range` for every SDCO object property (own or inherited through `rdfs:subPropertyOf`): the reference category for the specific properties (e.g. `hasPipeFabricDamage` → `PipeFabric`), `m150-onto:ConditionReport` for the shared ones; ranges `StructuralDefect`, `OperationalDefect`, `OtherObservation`, `Orientation`, `Cause`, `Inventory`, `Location`.
- Disjointness: `Inventory` and `OtherObservation` join the `AllDisjointClasses` group of `Observation`'s subclasses (now all six pairwise disjoint); `StructuralDefect owl:disjointWith OperationalDefect`.
- `owl:FunctionalProperty` on `hasStartNodeType`, `hasFinishNodeType`, `hasHorizontalCurvatureDirection`, `hasVerticalCurvatureDirection`, `hasConnectionDischargeDirection`, `hasObstructionReason`; asymmetric/irreflexive on `hasLocation`, `hasNodeType`, `hasCurvatureDirection`. `hasTerminationReason` stays non-functional, since BDC uses it for both characterizations (#18).
- Characterization 2 depending on characterization 1: `scripts/authoring/char_dependencies.csv` (reviewed, letters and table references only) is the single source for `scripts/authoring/generate_char_dependencies.py`, which writes 11 `rdfs:subClassOf` axioms (`BAD2_*`/`DAD2_*` ⊑ char1 B, `BAI2_*`/`DAI2_*` ⊑ char1 A) as a regenerable block (first step of `make regen`), and for two new SHACL constraints per code in `scripts/pipeline/generate_shapes.py` (char2 required with that char1 value, forbidden with any other). A contradicting char1/char2 pair is now inconsistent under a reasoner and a violation under SHACL.
- Tests: domain/range and Observation disjointness checks (`tests/test_structure.py`), `tests/test_generate_char_dependencies.py`, `tests/test_shapes.py::test_char2_dependencies`, the HermiT negative test `test_char2_with_wrong_char1_is_inconsistent`, and `tests/test_sensitiveness.py`: 9 mutation cases showing that the structural tests detect small deliberate defects (including the earlier BBC, BAI1_Z/BBB_Z and BCA1 defects). 48 tests in total (42 + 6).
- Synthetic example: report `H03 2.0 BAD` (char1 B, char2 B). `H03 1.0 BAD` (char1 A with char2 B) is kept as a deliberate fourth SHACL violation; because of it, a DL reasoner (`--reason`) reports the synthetic file as inconsistent. Now 73 condition reports, 106 materialized triples, 4 violations (`examples/synthetic/EXPECTED.md`).
- WIDOCO documentation (`make docs`, `scripts/pipeline/build_docs.py`): `docs/index.html` with WebVOWL, provenance and the serializations `docs/ontology.{ttl,owl,nt,jsonld}`.

### Changed

- `hasDamageOrientation` and `hasDamageCause`: domain `m150-onto:ConditionReport` instead of `Defect`, which made a reasoner type every condition report carrying them as a `Defect`.
- The site root https://l-jamora.github.io/sdco/ is now the WIDOCO page. The interactive explainer is temporarily retired from the site: its source moved to `docs/explainer/` (`template.html`, `scripts/pipeline/build_explainer.py`), `make explainer` still builds it locally, but the generated `index.html`/`sdco_data.json` are git-ignored and not published until it is brought back.
- `owl:versionIRI`/`owl:versionInfo` bumped to `0.5.0`, `owl:priorVersion` to 0.4.3; labels, definitions (651) and `rdfs:isDefinedBy` regenerated.

### Removed

- The unused object properties `hasCondition` and `hasCost` (no use, no subproperties; costs are outside DIN EN 13508-2).

### Fixed

- CHANGELOG 0.4.3: `skos:definition@en` written inside the backticks.

## [0.4.3] - 2026-12-01

FAIR release. Raises the FOOPS! score by adding the metadata, definitions and logo it checks for, and removes one orphan class. Classification and the test results are unchanged except for the removed class. As in 0.4.0–0.4.2, the severity layer ships only the `illustrative` rule set (invented thresholds, not DWA-M 149-3), so its condition classes must not be read as DWA-M 149-3 assessments.

### Added

- `SDCO.rdf` header: `dcterms:publisher` (ICoM, RWTH Aachen University), `dcterms:contributor` (Raquel Valles, Peter Gölzhäuser, Hendrik Morgenstern, Katharina Klemt-Albert), `dcterms:source` (DIN EN 13508-2), `dcterms:issued` (2026-09-16, first public release), `dcterms:bibliographicCitation` and `bibo:doi` (Zenodo concept DOI 10.5281/zenodo.24705833), `bibo:status "stable"`, `foaf:logo`, `owl:priorVersion` (0.4.2).
- `scripts/authoring/generate_definitions.py`: a `skos:definition@en` for every SDCO class and property without a description (653), composed only from SDCO's own labels and axioms (no DIN text), as a regenerable marker-delimited block like the labels and `rdfs:isDefinedBy`. Wired into `make regen`; self-check `tests/test_generate_definitions.py`; `tests/test_structure.py::test_every_sdco_term_has_a_description` keeps the gap closed.
- `docs/logo.svg`, `docs/logo.png`: SDCO logo (cracked pipe cross-section with water as the O).
- `tests/test_structure.py::test_ontology_has_fair_metadata` checks the new header fields.
- The prefix `sdco` is registered on prefix.cc for `https://l-jamora.github.io/sdco#`.

### Removed

- `:BrickMasonryLayerVisible`: an unreferenced duplicate of `:LayerBrickworkOrMasonryVisible` (the class `BAD2_A`/`DAD2_A` point to) left over from the initial commit; also removed from `observation_comments.csv` and the untraced-class exemption list.

### Changed

- `owl:versionIRI`/`owl:versionInfo` bumped to `0.4.3`, `dcterms:modified` to 2026-12-01; explainer rebuilt.

## [0.4.2] - 2026-12-01

Copyright clean-up release. A comparison of all repository files against the English DIN EN 13508-2 (runs of eight or more identical words) found passages of the standard reproduced word for word in `rdfs:comment` annotations, in the explainer and in an analysis spreadsheet. These are replaced by own wording in this release. Classification, taxonomy, labels and `rdfs:isDefinedBy` traces are unchanged; the tests and `make verify` pass with identical results. As in 0.4.0/0.4.1, the severity layer ships only the `illustrative` rule set (invented thresholds, not DWA-M 149-3), so its condition classes must not be read as DWA-M 149-3 assessments. First release archived on Zenodo.

### Changed

- `SDCO.rdf`: 37 `rdfs:comment` values that reproduced text of DIN EN 13508-2 (code descriptions and characterization lists, e.g. on `BDC`, `BDE`, `SafetyChainBar`, `OtherPipelineThroughManhole`) rewritten in own words; meaning and code/characterization letters kept. `scripts/authoring/observation_comments.csv` and the explainer (`docs/index.html`, `docs/sdco_data.json`) updated accordingly.
- `owl:versionIRI`/`owl:versionInfo` bumped to `0.4.2`.

### Removed

- `docs/DIN13506-2_Analysis.xlsx` (working spreadsheet of the standard's codes containing text of the standard); now git-ignored.

## [0.4.1] - 2026-11-30

Patch release for the 0.4.0 bundle: the map was empty, and the bundle could only be run on the synthetic example. The ontology content is unchanged apart from the version annotations. As in 0.4.0, the severity layer ships only the `illustrative` rule set: invented round thresholds that demonstrate the mechanism, not the DWA-M 149-3 thresholds, so its condition classes must not be read as DWA-M 149-3 assessments.

### Fixed

- `severity/map_template.html`: the `const layer = L.layerGroup().addTo(map);` line was missing, so the 0.4.0 map script threw a `ReferenceError` and showed no pipes or damages. The shipped synthetic map was rebuilt.

### Added

- Bundle-level `make run XML="file.xml" [NAME=...] [RULES=illustrative]` (`examples/bundle/Makefile`, copied next to the bundle README by `make release-bundle`): parse, materialize, validate, severity and map for any DWA M 150 XML file into `output/<NAME>/`, with a `summary.txt` of counts, timings and skipped steps. `make serve [NAME=...]` serves the output over http, `make list` lists runs. Implemented by `scripts/pipeline/run_chain.py`, which only calls the existing scripts. `examples/BUNDLE_README.md` moved to `examples/bundle/README.md` and documents the new targets.
- Robustness of the map for real-world files: no geometry or an unknown CoordinateSystem label skips the map with the reason (`build_map.py` exits 3 with a message naming the `CRS` dict); pipes and nodes without coordinates are left out and counted; vertex-style geometry designations (`<top> - <bottom> - <i>`) are drawn from their first and last vertex, and nodes then take the end point of an attached pipe; GP005/GP006 coordinates given as strings are accepted and `32`-prefixed UTM eastings are stripped; geometry point designations are matched exactly (or as `<node>_<suffix>`) instead of by prefix; the map uses the canvas renderer and circle markers for networks of more than 200 nodes.
- `severity/check_map_js.py` and a `make verify` claim: runs the map's inline script in `node` against stubs for Leaflet, proj4js and the DOM, and checks one layer per pipe, pipe report and node (prints SKIP, not PASS, without node).
- `owl:versionIRI`/`owl:versionInfo` bumped to `0.4.1`.

## [0.4.0] - 2026-11-30

Reproducibility package for the SDCO journal paper: the severity layer (mechanism and illustrative rules only) and a synthetic DWA M 150 example become public. The ontology content is unchanged apart from the version annotations; hence a minor version bump for the new public tooling.

### Added

- `severity/`: SDCO severity layer. Derives preliminary condition classes (0-4; requirements D, S, B, following the scheme of DWA-M 149-3) for BAB and DAF condition reports with SHACL-AF rules generated from a CSV rule table (`generate_shapes.py`, `run_shacl.py`, vocabulary `severity_vocab.ttl`, shared shapes `SDCO-severity-shapes.ttl`). Only the mechanism and an `illustrative` rule set (invented round numbers, ids `ILL-*`, marked `ILLUSTRATIVE (not DWA-M 149-3)`) are published. The real DWA-M 149-3 thresholds are DWA-copyrighted and not included; a licensed user can supply their own `rules_<NAME>.csv` (documented in `severity/README.md`) and run the same commands with `--rules NAME`. Everything encoding those thresholds is git-ignored.
- `severity/build_map.py` + `map_template.html`: interactive map (Leaflet, OpenStreetMap tiles) of pipes, nodes and condition reports coloured by condition class; reads `hasEasting`/`hasNorthing`, else `hasEastCoordinate`/`hasNorthCoordinate`.
- `examples/synthetic/`: invented DWA M 150 type B file (`sdco-synthetic.xml`, 7 pipes, 8 nodes, 72 condition reports covering all code families), its parsed, materialized, severity and map outputs, `DESIGN.md`, `EXPECTED.md` (values written by hand before the run) and `check_synthetic.py`.
- Make targets `severity`, `map`, `parse`, `serve`, `verify` and `release-bundle`. `make verify` reproduces every claim about the synthetic example in a scratch directory (parse, materialize, validate, severity, map, expected values, `make test`) and prints PASS/FAIL per claim; `examples/synthetic/VERIFY.md` maps claims to checks. `make release-bundle` builds `dist/sdco-<version>-bundle.zip` (committed `sdco/` plus the m150-onto tag side by side, with a README), to be run after the release commit.
- `owl:versionIRI`/`owl:versionInfo` bumped to `0.4.0`.

## [0.3.1] - 2026-11-28

Tooling-only patch release; the ontology content is unchanged apart from the version annotations.

### Changed

- `materialize_object_properties.py --reason` takes `--reasoner pellet|hermit` and now defaults to Pellet (owlready2's bundled Pellet 2.3.1). On the full m150-onto example Pellet realizes the data in ~70–110s with output identical to the fast path (141 triples), while HermiT had not finished after 6+ hours. HermiT remains the reference reasoner for the test fixtures and `tests/test_reasoning.py`; derive fixture expectations with `--reasoner hermit`.
- `owl:versionIRI`/`owl:versionInfo` bumped to `0.3.1`.

## [0.3.0] - 2026-11-28

Ontology fixes, FAIR metadata and a new SHACL validation step, hence the minor version bump. No changes to the classification or the materialized output (still 141 triples on the m150-onto 0.5.0 example).

### Ontology

- Fixed `:BAI1_Z` (characterization 1 value `"B"` -> `"Z"`) and `:BBB_Z` (`"D"` -> `"Z"`): the standard defines Z = other for both codes. Their labels and `rdfs:isDefinedBy` were regenerated accordingly. The values were hand-authored in `SDCO.rdf`, no generator or CSV carried them.
- FAIR metadata on the `owl:Ontology` header (FOOPS!): `dcterms:title`, `description`, `creator`, `license` (MIT), `created`, `modified`, and `vann:preferredNamespacePrefix`/`preferredNamespaceUri`.
- `@en` labels for all 29 object properties and the annotation property `isRuleEnabled`, generated by `generate_labels.py` (now also covers declared properties).

### Added

- `scripts/pipeline/generate_shapes.py` (`make shapes`, `make validate`): derives SHACL shapes from `SDCO.rdf` into `derived/sdco_shapes.ttl` (per main code the allowed characterization 1/2 values, plus a known-code check on `ConditionReport`) and validates a parsed M150 file with pySHACL (new dependency `pyshacl`). On the m150-onto example (96 condition reports) it reports 8 violations: 7 `BCD`/`BCE` reports with node type `XP` (an authority-defined X code, which DIN EN 13508-2 allows but SDCO cannot enumerate; known gap) and 1 `BDC` report with characterization `Y` (not defined by the standard; data error in the example file).

- `owl:versionIRI`/`owl:versionInfo` bumped to `0.3.0`.

### Tests

- `test_characterization_class_name_matches_its_value`, `test_every_property_has_a_label`, `test_ontology_has_fair_metadata` (structure) and `tests/test_shapes.py` with a hand-authored fixture.

## [0.2.0] - 2026-11-16

Requires m150-onto 0.5.0 or later as the parsed input (`PARSED_`-prefixed individuals, default file `../m150-onto/m150-onto-parsed.rdf`). The materialization command line changed (see Changed), hence the minor version bump.

### Ontology

- 825 classes traced to DIN EN 13508-2 via `rdfs:isDefinedBy` (previously 1): all 504 code classes from their own `equivalentClass` axiom (`"DIN EN 13508-2, main code X[, characterization N = V]"`), 165 Observation classes from the reviewed `din_clause` column of `observation_comments.csv`, and 156 derived from the code classes that point at them (`"Table T, CODE charN (V); ..."`). Generated by `scripts/authoring/generate_isdefinedby.py` as one regenerable block. Convention: terms without `rdfs:isDefinedBy` are SDCO's own modeling (the groupings `Cause`, `Location`, `OtherObservation`, `ConnectingPipelineDischargeDirection`, `Reference` and its eight category classes, plus the unreferenced `BrickMasonryLayerVisible`).
- `owl:versionIRI`/`owl:versionInfo` bumped to `0.2.0`.

### Tests

- New Tier 1 tests `test_every_code_class_is_traced_to_the_standard`, `test_din_clause_rows_are_traced_to_the_standard` and `test_every_observation_class_is_traced_to_the_standard`.

### Changed

- Regenerated against m150-onto 0.5.0: the input is `m150-onto-parsed.rdf` (OntoParser's default output name), the output `derived/m150-onto-parsed_materialized.rdf` (141 triples, unchanged); `build_explainer.py` uses the `PARSED_` prefix instead of `Beispiel_`. The Makefile runs through `uv run python`.

- Repo restructure: `make materialize [DATA=<parsed M150 file>]` now builds `derived/<data stem>_materialized.rdf` straight from SDCO.rdf + `../m150-onto/m150-onto.rdf` + the parsed file (`materialize_object_properties.py` takes the data file as a positional argument; `--source` and `--catalog` are gone). The stale merge file `SDCO-dwa-parsed.rdf`, `benchmark/`, `scripts/benchmark/`, `scripts/obsolete/`, `derived/catalog-v001.xml` and the old `derived/*` outputs were removed.
- One root `catalog-v001.xml` with relative paths; `tests/fixtures/catalog-v001.xml` is relative too.
- `scripts/ontology/` split into `scripts/pipeline/` (materialize, explainer) and `scripts/authoring/` (generators, CSV inputs); the script self-checks moved to `tests/` and run under pytest.
- Added a `Makefile`; dependencies now live in `pyproject.toml` (`requirements-dev.txt` removed, `uv.lock` tracked); `.gitignore` ignores `__pycache__/`.

### Docs

- Explainer: new fifth tab `Explore` / `Erkunden` (`#explore`, `#explore/<code>`) with a searchable code browser (definition, characterisation letters, class chain, matching m150-onto property and DWA XML element, IRIs), a sentence-shaped classifier ("Code X with characterisation 1 Y ...") that evaluates the two `equivalentClass` pattern shapes of `classify_individuals()` in JS and explains the match in plain words (letters valid only for other codes are flagged; no severity is shown because SDCO defines none), and a schematic inline-SVG sewer plan with nine synthetic example observations (station plus clock position, coloured by code family, keyboard accessible). New `build_explorer()` in `build_explainer.py` exports the data as `explorer` in `sdco_data.json` and asserts that the JS-mirror logic equals `classify_individuals()` for all presets and demo observations; the demo network and presets live in `scripts/ontology/explorer_demo.json` (synthetic, validated against `SDCO.rdf`). No external library is used.
- Explainer, linked-data graph: third switch "Haltung details" / "Haltungsdetails" fans out 10 whitelisted real triples of `Beispiel_PipeSection_1204013` (material, usage, sewer type, district, street, length, profile type/width/height, operational status) in a column left of the Haltung; code-list values are single nodes labelled with their `rdfs:label` in the page language. `hasYearOfConstruction` is whitelisted but absent from the sample data, so it is not shown.
- Explainer revamp (`docs/template.html`, `scripts/ontology/build_explainer.py`): the page now explains both m150-onto and SDCO in three tabs (Overview, m150-onto, SDCO; URL hash `#overview` / `#m150` / `#sdco`), with an EN/DE toggle, a white light-only theme and replayable animated scenes (XML to triples, graph, literal lifting into the taxonomy, reasoner classification and materialization, "all fissures" versus code lists, query explorer).
- `build_explainer.py` additionally extracts m150-onto statistics and one real condition report both as DWA-M 150 XML and as RDF (re-deriving its classification and materialization and asserting they match the materialized file), and asserts EN/DE i18n key parity at build time.
- New Overview scene "Linked data: two vocabularies, one graph": a draggable force-layout node-edge graph (hover, click for triples, pin/release, reset) of one pipe section, its inspection, reports, SDCO classes and materialized triples. Data from `build_linked_graph()` in `build_explainer.py`, bilingual.
- Explainer: new Overview scene "Why not just better XML software?" (argued prose plus an animated vendor-tools-versus-shared-layer schematic) and a fourth `Benefits` / `Mehrwert` tab (`#benefits`) with six replayable XML-today-versus-ontologies cards (queryability, reasoning, inference, consistency checking, integration, vendor/version independence), each tagged "demonstrated on this page" or "possible / future". New `build_benefits()` extraction with assertions; the consistency card is a real co-occurrence check (see next entry). The Overview contrast list shrank from six to three rows (query, inference and linked-records rows moved into the cards).
- Explainer, Benefits tab: the "Consistency checking" card now argues that DIN EN 13508-2 ties the allowed characterisation letters (`HZ014`/`HZ015`, `hasCharacterization1/2`) to the main code, which per-field checks do not express. New `build_consistency()` derives the allowed letters per code and dimension from the `equivalentClass` intersection patterns of `SDCO.rdf`, asserts that the letters of every dimension run without a gap (the one exception, `BCA` char1, is reported as unverified and left out), runs a SPARQL check after `classify_individuals()` on the 96 example reports (flags a letter that matches no subclass; a missing letter is never flagged, because SDCO does not encode which characterisations are mandatory) and asserts that one constructed `BAB` report with a letter valid only for other codes is flagged while a valid one is not. The card states that the XSD named in the example file is not in the m150-onto repository and makes no claim about what it enforces. The former disjointness example moved into the Integration card as one "possible / future" point.
- `docs/design-specs/SDCO_Explainer_Design_Spec.md` and `scripts/README.md` updated.

## [0.1.2] - 2026-09-24

### Ontology

- Fixed `:BAF2_E` (pipe surface damage, cause "Not Evident"): its restriction used `hasPipeFabricDamage` instead of `hasDamageCause`, unlike its siblings `BAF2_A–D/Z` and the node twin `DAF2_E`.
- Fixed `:DBH2_A/B/C/Z` (node vermin location): their restrictions used `hasNodeOperationDamage` instead of `hasLocation`, unlike the pipe twins `BBH2_*`.
- Added `rdfs:range :Defect` to `:hasDamage` (inherited by all six pipe/node damage sub-properties). Since `Defect` is disjoint with `Cause`/`Location`, a non-damage value on a damage property now makes the class unsatisfiable, so the reasoner catches this defect class.
- `owl:versionIRI`/`owl:versionInfo` bumped to `0.1.2` (0.1.1 had left them at `0.1.0`).

### Tests

- New Tier 1 test `test_sibling_characterizations_share_one_property`: every sibling in a characterization family must use the same object property. Fails on the pre-fix `BAF2_E`; the `DBH2_*` case is caught by the new range via Tier 2's `test_ontology_is_coherent`.

### Docs

- `docs/design-specs/SDCO_Testing_Suite_Design_Spec.md`: new test documented, §4c on the two defects and both guards, Tier 1 test count corrected.
- `CLAUDE.md`: refreshed stale numbers (materialization output 141 triples / ~16 s, 509 `someValuesFrom` restrictions, 839 named classes — the old 1,228 had counted anonymous intersection classes too).
- `scripts/README.md`: fixed explainer output paths (`docs/index.html`, `docs/sdco_data.json`).
- Explainer (`docs/index.html`, `docs/sdco_data.json`) rebuilt against the current ontology. It had been stale since before the 0.1.0 fixes (still showed `Slit` instead of `Silt`, the old `BBE` Obstacle meaning and old counts); now in sync.

## [0.1.1] - 2026-09-17

### Ontology

- Added an `rdfs:comment` to the `Reference` superclass in `SDCO.rdf` explaining its role, with a concrete example (`DAB`/`DAB2_A`).

## [0.1.0] - 2026-09-16

First release. Everything below happened on `dev-classes_approach`, merged into `main` for this tag.

### Ontology

- Full DIN EN 13508-2 damage-code class taxonomy (pipe fabric, pipe operation, inventory, and node-side D-family codes), modeled with `owl:equivalentClass` matching literal condition-report codes and `someValuesFrom` restrictions linking classes into their hierarchy.
- Removed punning (classes that were also individuals) in favor of the `someValuesFrom` approach, so subsumption reasoning works without punned terms.
- Node-side codes (NodeFabric, NodeOperation, NodeInventory, NodeOther) added with full class hierarchies, characterizations, and disjointness axioms.
- `rdfs:label` generated for every SDCO class; `rdfs:comment` added to 164 Observation classes documenting DIN-grounded semantics.
- Namespace fixed to `https://l-jamora.github.io/sdco#` for native SDCO terms, `m150-onto#` for imported data-exchange terms.
- Several defect fixes: `:BBC` equivalentClass literal, `BCA1_*` missing disjointness, `:BBE` main code pointing at the wrong Obstacle class, `:InspectionComplete` char2 A/C ambiguity, `Slit`→`Silt` spelling correction, BCB point-repair characterization wiring.

### Tooling

- `scripts/materialize_object_properties.py`: turns existential `someValuesFrom` restrictions into literal, queryable triples. Fast SPARQL forward-chaining path by default; `--reason` (HermiT via owlready2) kept as a correctness oracle.
- `scripts/generate_labels.py`, `scripts/generate_node_codes.py`, `scripts/apply_comments.py`, `scripts/build_explainer.py`, `scripts/make_benchmark_dataset.py`.
- Interactive HTML explainer (`docs/index.html`) built from live ontology + materialized data.

### Tests

- `tests/test_structure.py`, `tests/test_classification.py` — Tier 1, rdflib-only structural checks (~2s).
- `tests/test_reasoning.py` — Tier 2, opt-in HermiT reasoning checks (`pytest -m reasoner`), needs a JDK and the sibling `m150-onto` repo.

### Docs

- `docs/design-specs/` — design specs and refactor/handover writeups (punning removal, testing suite, node code generator, explainer).
