# SDCO — Sewer Damage Classification Ontology

[![DOI](https://zenodo.org/badge/DOI/10.5281/zenodo.24705833.svg)](https://doi.org/10.5281/zenodo.24705833)

An OWL ontology formalizing **DIN EN 13508-2** (edition 2011-08, EN 13508-2:2003+A1:2011), the European coding system for visual inspection of drains/sewers (damage, characterization, inventory/observation codes — ~80 codes total). The standard itself is copyrighted and not included; SDCO's annotations describe the codes in own words and trace each class to the standard via `rdfs:isDefinedBy`.

SDCO complements [m150-onto](https://github.com/l-jamora/m150-onto), a sibling ontology modeling the DWA M150 data-exchange format (pipe sections, nodes, inspection/condition reports as OWL individuals). Where m150-onto stores condition-report data as literal codes (`hasConditionCode "BAB"`), SDCO gives those codes semantic meaning as a damage-code class taxonomy (`:BAB` ⊑ `Fissure`, etc.) via `owl:imports`, resolved locally through `catalog-v001.xml`.

Documentation: https://l-jamora.github.io/sdco/ (generated with WIDOCO from `SDCO.rdf`). Full design narrative, competency questions, and SPARQL/SHACL examples: `docs/design-specs/Sewer Damage Classification Ontology SDCO.md`.

## Quick start

```bash
uv sync                                    # rdflib, owlready2, pytest
make materialize DATA=<parsed M150 file>   # default: ../m150-onto/m150-onto-parsed.rdf
make validate                              # SHACL validation of the parsed data (make shapes regenerates the shapes)
make test                                  # fast pytest tier; make test-reasoner needs a JDK
make regen                                 # regenerate the generated blocks in SDCO.rdf (after editing it)
make docs                                  # WIDOCO documentation into docs/ (needs Java + WIDOCO)
```

Run `make` for the full target list (use `PYTHON=.venv/bin/python` if the venv is not active).

## Reproducing the paper

The journal paper's pipeline is reproducible on an invented example (`examples/synthetic/`; no real network data). With [uv](https://docs.astral.sh/uv/) and the sibling `../m150-onto` checked out at tag `v0.10.0` (or from the release bundle `dist/sdco-<version>-bundle.zip`, which contains both repositories):

```bash
make verify     # parse -> materialize -> validate -> severity -> map -> tests; PASS/FAIL per claim
make serve      # then open http://127.0.0.1:8000/sdco-synthetic-parsed_map_illustrative.html
```

`examples/synthetic/VERIFY.md` lists each claim and where it is checked. The severity layer ships with illustrative thresholds only; the real DWA-M 149-3 thresholds are copyrighted and not included (`severity/README.md`).

To run the whole chain on your own DWA M 150 XML file, use the release bundle: `make run XML="file.xml"` at the bundle root writes `output/<NAME>/` (see `examples/bundle/README.md`).

## Repository layout

- `SDCO.rdf` — the ontology (Turtle syntax despite the `.rdf` extension).
- `catalog-v001.xml` — OASIS XML catalog (relative paths) resolving `owl:imports` to the sibling `../m150-onto/m150-onto.rdf`.
- `derived/` — generated output only (materialized triples). Never hand-edit; regenerate with `make materialize`.
- `docs/` — the GitHub Pages site: WIDOCO documentation (`index.html`, `ontology.{ttl,owl,nt,jsonld}`, `webvowl/`; `make docs`), the logo, and the design docs (`docs/design-specs/`). The standard itself is not included. `docs/explainer/` holds the source of the interactive explainer, which is currently not published.
- `scripts/pipeline/` — materialization, SHACL shapes and validation, the severity/map chain, and the docs and explainer builds; `scripts/authoring/` — generators that edit `SDCO.rdf` and their CSV inputs (see `scripts/README.md`).
- `severity/` — severity layer (illustrative rules); `examples/synthetic/` — invented example for `make verify`; `examples/dwa/`, `examples/burgstr/`, `examples/wuerselen/` — local folders for the DWA-M 150 example and real municipal data, git-ignored (copyrighted or private, never distributed).
- `tests/` — pytest suite: structural checks, classification, SHACL shapes, mutation (sensitiveness) tests and the script self-checks (Tier 1), plus HermiT reasoning tests (Tier 2, `make test-reasoner`).

## Modeling approach

Damage codes are modeled as **OWL classes**, not individuals: `owl:equivalentClass` matches literal condition-report codes, and `rdfs:subClassOf` restrictions use `owl:someValuesFrom` to place damage-code classes into their taxonomy. This lets subsumption reasoning work automatically without punning.

Every object property has a domain and a range (the reference category, e.g. `hasPipeFabricDamage` → `PipeFabric`/`StructuralDefect`, or `m150-onto:ConditionReport` for shared ones), the six `Observation` categories are pairwise disjoint, and sibling characterizations are disjoint, so a wrong combination makes a report inconsistent rather than silently misclassified. Where DIN EN 13508-2 ties characterization 2 to one value of characterization 1 (BAD/DAD: B, BAI/DAI: A), the char2 classes are subclasses of that char1 class (generated from `scripts/authoring/char_dependencies.csv`), and the SHACL shapes require char2 with that value and forbid it otherwise. SHACL (closed world) complements the reasoner (open world): it reports unknown codes, invalid characterization values and these dependencies on the raw data.

## Class hierarchy

```
owl:Thing
├── Observation                — root of all coded findings
│   ├── Cause                  — why a defect/observation occurred (mechanical, chemical, equipment failure...)
│   ├── Defect                 — anything wrong found during inspection
│   │   ├── OperationalDefect  — functional problems (blockages, infiltration, roots, deposits...)
│   │   └── StructuralDefect   — physical damage to the pipe/node fabric (cracks, deformation, collapse...)
│   ├── Inventory               — non-defect features recorded for the asset (connections, node type, repairs)
│   ├── Location                — positional qualifiers for a finding
│   ├── Orientation             — clock-position/directional qualifiers (left, down, circumferential...)
│   └── OtherObservation        — miscellaneous codes DIN EN 13508-2 buckets as "Other" (photos, remarks, termination...)
└── Reference                   — DIN EN 13508-2 damage/feature codes themselves (BAA, BBA, DAB, ...)
    ├── NodeFabric               — structural/fabric condition codes for nodes (manholes, inspection chambers)
    ├── NodeInventory             — inventory/feature codes recorded for nodes (type, dimensions, materials)
    ├── NodeOperation             — operational condition codes for nodes (blockages, deposits, infiltration)
    ├── NodeOther                 — miscellaneous node codes DIN EN 13508-2 buckets as "Other"
    ├── PipeFabric                — structural/fabric condition codes for pipe sections
    ├── PipeInventory             — inventory/feature codes recorded for pipe sections (connections, linings, repairs)
    ├── PipeOperation             — operational condition codes for pipe sections
    └── PipeOther                 — miscellaneous pipe codes DIN EN 13508-2 buckets as "Other"
```

Each `Reference` code class (e.g. `:BAA`) is `owl:equivalentClass` to a literal `hasConditionCode` value and `rdfs:subClassOf` a `someValuesFrom` restriction pointing into the `Observation` tree above (e.g. `:BAA` ⊑ `hasPipeFabricDamage some :Deformation`) — that's how a raw code gets its semantic meaning. The full code list isn't reproduced here; see `SDCO.rdf` or `docs/design-specs/Sewer Damage Classification Ontology SDCO.md`.

> Classes imported directly from `m150-onto` (e.g. `ConditionReport`, individuals for pipe sections/nodes) aren't part of this hierarchy — see the sibling [m150-onto](https://github.com/l-jamora/m150-onto) repo for those.

## Data pipeline: parsed M150 file → materialized triples

```mermaid
flowchart TD
    A(["parsed M150 file\nm150-onto-parsed.rdf"]):::io --> M
    B{{"SDCO.rdf\ndamage-code taxonomy"}}:::ontology --> M
    C{{"m150-onto.rdf\nbase ontology"}}:::ontology --> M
    M{"make materialize\nclassify + CONSTRUCT\n(--reason: Pellet oracle)"}:::process --> D(["derived/m150-onto-parsed_materialized.rdf\nSkolemized damage-code triples"]):::io

    classDef io fill:#2b6cb0,stroke:#1a365d,stroke-width:2px,color:#fff
    classDef ontology fill:#38a169,stroke:#22543d,stroke-width:2px,color:#fff
    classDef process fill:#805ad5,stroke:#44337a,stroke-width:2px,color:#fff
```

The parsed file comes from the sibling [m150-onto](https://github.com/l-jamora/m150-onto) repo (`python -m ontoparser.parser --input <file.xml>`, which creates `PARSED_`-prefixed individuals and `owl:imports` the base ontology). `someValuesFrom` restrictions are existential, so reasoning alone never yields a queryable individual for the filler; `scripts/pipeline/materialize_object_properties.py` closes that gap. It merges SDCO.rdf, the m150-onto base ontology (resolved via `catalog-v001.xml`) and the parsed file, realizes each individual's damage-code classes, and emits, per finding, a link to a deterministically named individual (`report_property_filler`) plus its `rdf:type` (the filler class), so classes are never used as property values (no punning).

```bash
make materialize DATA=path/to/parsed.rdf
```

By default it forward-chains the `equivalentClass` patterns directly (seconds). Pass `--reason` to the script to run full DL realization via `owlready2` as a correctness oracle (`--reasoner pellet`, the default, takes minutes on the M150 example and gives identical output; HermiT is only practical on the small test fixtures; Pellet cannot read the `xsd:pattern` in the authority-defined X codes, so the script rewrites it before reasoning, and running Pellet directly on `SDCO.rdf` fails).

## Explainer (temporarily retired)

The interactive explainer (a bilingual walkthrough with real examples, queries and a code browser) is not published on the site for now and will return. Its source stays in the repository: `make explainer` (`scripts/pipeline/build_explainer.py`) builds `docs/explainer/index.html` from `docs/explainer/template.html`, `SDCO.rdf` and the m150 example dataset; the generated files are git-ignored. Serve it over localhost (`cd docs/explainer && python -m http.server 8000`), not via `file://`.

See `CLAUDE.md` for full agent-facing context, including current namespace state, working notes, and script details.

## Optional alignment with DOT

`sdco-dot.ttl` is a separate module (`https://w3id.org/sdco/dot`) that places three SDCO classes below the Damage Topology Ontology ([DOT 0.8](https://w3id.org/dot/0.8)): `sdco:Defect` ⊑ `dot:ClassifiedDamage`, `sdco:StructuralDefect` ⊑ `dot:StructuralDamage`, `sdco:OperationalDefect` ⊑ `dot:Defect`. Only `rdfs:subClassOf` is used: SDCO classifies condition reports and their materialized findings by code, DOT describes damages on components, so equivalence would claim more than the codes say. Beware the name clash: `sdco:Defect` (structural or operational) is not `dot:Defect` (non-structural only). The module is optional; `SDCO.rdf` does not import it. The properties `hasDamage`, DOT's topology classes and `sdco:Cause` vs `dot:Causation` are deliberately not aligned (see the module's `rdfs:comment`).

## Citation

Archived on Zenodo. Cite all versions with the concept DOI [10.5281/zenodo.24705833](https://doi.org/10.5281/zenodo.24705833), or a specific release with its version DOI, listed on the Zenodo record. Citation metadata: `CITATION.cff`.
