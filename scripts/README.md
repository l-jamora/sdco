# scripts/

Two directories, split by job. Scripts import siblings as bare modules (`sys.path.insert(0, ...)`); `pyproject.toml` puts both directories on pytest's `pythonpath`. Run them through the repo-root `Makefile` where a target exists.

## `pipeline/` — turn a parsed M150 file into derived output

- `generate_shapes.py` — derives SHACL shapes (allowed characterization values per main code) from `SDCO.rdf` into `derived/sdco_shapes.ttl`; `--validate DATA` classifies a parsed M150 file and reports violations (`make shapes`, `make validate`).
- `materialize_object_properties.py` — `make materialize [DATA=<parsed file>]`. Merges `SDCO.rdf`, `../m150-onto/m150-onto.rdf` (via the root `catalog-v001.xml`) and the parsed data file, realizes each individual's damage-code classes and emits Skolemized `someValuesFrom` filler triples (`report prop node`, `node a Filler`; 2 triples per finding) to `derived/<data stem>_materialized.rdf`. Fast SPARQL forward-chaining by default; `--reason` runs HermiT via `owlready2` as a correctness oracle. SDCO.rdf and the data file are hash-checked.
- `competency_questions.py` — `make cq [DATA=<parsed file>]`. The paper's competency questions: CQ1–CQ4 over `SDCO.rdf`, CQ5–CQ9 over the data twice, via SDCO (taxonomy + materialized triples, built in-process) and via a baseline over the raw M150-Onto literals; exits 1 if any answer differs. Prints the SDCO classes, code literals and triple patterns per query. `examples/synthetic/check_synthetic.py` asserts its answers on the synthetic example.
- `generate_shapes.py` — `make shapes` / `make validate [DATA=<parsed file>]`. Derives SHACL shapes (allowed hasCharacterization1/2 values per main code, known-code check) from `SDCO.rdf` into `derived/sdco_shapes.ttl`; `--validate` classifies the data and reports violations via pySHACL.
- `build_docs.py` — `make docs`. Runs WIDOCO on `SDCO.rdf` into a scratch dir, fills the abstract/introduction (with the explainer link) and copies the result into `docs/` (never touching `docs/explainer/` or `docs/logo.*`).
- `build_explainer.py` — `make explainer`. Extracts real data from `SDCO.rdf`, the m150 example dataset and the materialized file into `docs/explainer/sdco_data.json`, then builds the bilingual (EN/DE) `docs/explainer/index.html` from `docs/explainer/template.html`; many internal assertions, `--template-only` skips extraction.
- `explorer_demo.json` — synthetic demo sewer plan and classifier presets for the Explore tab, validated against `SDCO.rdf` by `build_explainer.py`.

## `authoring/` — scripts that edit `SDCO.rdf`

They import `pipeline/` modules (`parse_any`, `build_explainer` helpers) and each other: `apply_comments.py` imports `generate_node_codes.py`; `generate_labels.py` imports `build_explainer.py` and `generate_node_codes.py`; `generate_isdefinedby.py` imports all of those; `generate_definitions.py` imports `build_explainer.py`, `generate_labels.py` and `generate_node_codes.py`.

- `generate_node_codes.py` — generates OWL class axioms for Node damage/inventory/operation/other codes from `node_codes.csv` and inserts them into `SDCO.rdf`.
- `generate_labels.py` — derives an `@en` `rdfs:label` for every class and appends gap-fill-only labels as a regenerable marker-delimited block.
- `generate_isdefinedby.py` — adds `rdfs:isDefinedBy` tracing classes to DIN EN 13508-2 (code classes from their axioms, Observation classes from `observation_comments.csv` or the code classes pointing at them). `make regen` runs labels, then isDefinedBy, then definitions.
- `generate_definitions.py` — adds a `skos:definition@en` to every sdco# term without `rdfs:comment`, `skos:definition` or `dcterms:description`, composed from labels and axioms only (never from DIN text or existing comments).
- `generate_labels_de.py` — writes an `@de` `rdfs:label` for every class and property that has an `@en` one, as a marker-delimited block (`---- BEGIN/END GENERATED LABELS DE ----`). Base terms come from the reviewed `labels_de.csv` (German edition of DIN EN 13508-2, labels only, `confidence` sure|check); code classes are composed from them like the English labels. Run last in `make regen`.
- `apply_comments.py` — splices reviewed `rdfs:comment` values from `observation_comments.csv` into `SDCO.rdf` by text-locating each class's declaration block (no rdflib round-trip write).
- `node_codes.csv`, `observation_comments.csv`, `nodeclasses_wip.xlsx` — input data.

The assert-based self-checks for these scripts live in `tests/` (`test_classify_individuals.py`, `test_generate_*.py`, `test_apply_comments.py`) and run under `make test`.
