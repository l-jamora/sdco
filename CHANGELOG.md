# Changelog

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
