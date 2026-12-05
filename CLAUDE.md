# SDCO — Agent Context

## Project Overview

SDCO (Sewer Damage Classification Ontology) is an OWL ontology that formalizes the **DIN EN 13508-2** standard — the European coding system for visual inspection of drains/sewers (damage codes, characterizations, inventory/observation codes; ~80 codes total). The source standard PDF is a local, gitignored reference (not currently present in `docs/` despite `.gitignore` still listing `docs/DIN EN 13508-2 ENGLISH.pdf`) — ask the user for it if you need the primary text.

SDCO complements **[m150-onto](../m150-onto)** (`C:\Users\jluis\Repositories\ICOM\m150-onto`), a sibling ontology modeling the DWA M150 data-exchange format (pipe sections, nodes, inspection/condition reports as OWL individuals). Where m150-onto stores condition-report data as literal codes (`hasConditionCode "BAB"`), SDCO gives those codes semantic meaning as a damage-code class taxonomy (`:BAB` ⊑ `Fissure`, etc.) and imports m150-onto (`owl:imports` in `SDCO.rdf`, resolved locally via `catalog-v001.xml` pointing at `m150-onto.rdf`). Read `m150-onto/CLAUDE.md` before touching anything that crosses the two ontologies.

Full design narrative, competency questions, and SPARQL/SHACL examples: `docs/design-specs/Sewer Damage Classification Ontology SDCO.md`.

## Key files

- `SDCO.rdf` — the ontology, repo root. **Turtle syntax despite the `.rdf` extension** — reasoning tools (owlready2/HermiT) need RDF/XML, so convert via `rdflib` first (see scripts).
- `catalog-v001.xml` — the one OASIS XML catalog (relative paths) resolving `owl:imports <https://w3id.org/m150-onto>` to the sibling `../m150-onto/m150-onto.rdf`, so imports work offline.
- `Makefile` — entry points: `make materialize [DATA=<parsed file>]`, `explainer`, `test`, `test-reasoner`, `regen`. Dependencies live in `pyproject.toml` (`uv sync`).
- `derived/` — generated output only (materialized triples). Never hand-edit; regenerate via scripts.
- `docs/` — design doc, DIN EN 13508-2 PDFs, refactor/handover writeups. Read before large structural changes — several past decisions (punning removal, materialization approach) are recorded there with rationale, not just in commit messages.
- `scripts/pipeline/` (materialize + explainer) and `scripts/authoring/` (generators that edit `SDCO.rdf`, plus their CSV inputs) — maintenance scripts (Python, `rdflib`/`owlready2`), described below (`scripts/README.md` has the full categorized index).

## Namespace state (fixed and committed)

The ontology IRI is the persistent `https://w3id.org/sdco` (w3id.org redirect pointing to the GitHub Pages docs, registered, PRs perma-id/w3id.org #7390/#7391 merged 2026-12-04; version IRIs `https://w3id.org/sdco/<version>` resolve to the tagged `docs/ontology.*` via jsDelivr). `SDCO.rdf`'s `:` prefix and `@base` are `https://w3id.org/sdco#` — native SDCO terms (`:BAB`, `:PipeFabric`, `:hasPipeFabricDamage`, `:Fissure`, `:CrackFissure`, etc.) live there; `m150-onto`-defined terms (`ConditionReport`, `hasConditionCode`, `hasCharacterization1/2`, etc., referenced via the `m150-onto:` prefix) stay in `https://w3id.org/m150-onto#` (m150-onto 0.9.0 and later). This is the two-prefix layout `docs/` describes. Human-facing URLs (documentation page, `logo.png`) stay on `https://l-jamora.github.io/sdco/`.

History: until 0.6.0 both namespaces were under `https://l-jamora.github.io/` (moved to w3id.org in 0.7.0 for FOOPS! persistence checks, issues #21/#24). Earlier, commit `5c38450` had collapsed SDCO's own `:` prefix onto the m150-onto namespace and deleted ~243 `owl:equivalentClass` axioms; restored in `d772723`/`d1afe80`. Currently 504 `owl:equivalentClass` definitions. When writing new SPARQL against `SDCO.rdf`, use `sdco#` for damage-code/taxonomy terms and `m150-onto#` for data-exchange-format terms — check `SDCO.rdf`'s actual `@prefix`/`@base` lines if in doubt, since this has flipped before.

## Modeling approach (classes approach, merged to `main`)

Damage codes are modeled as **OWL classes**, not individuals:
- `owl:equivalentClass` matches literal condition-report codes (e.g. `:BAB` ≡ `hasConditionCode value "BAB"`).
- `rdfs:subClassOf` restrictions use `owl:someValuesFrom` (not `owl:hasValue`) on characteristic object properties (`hasPipeFabricDamage`, `hasDamageOrientation`, etc.) to link damage-code classes into their taxonomy (e.g. `CrackFissure ⊑ Fissure`).

This is the result of a **punning removal refactor**, fully executed and complete (the planning doc, formerly `docs/stale/Punning_Refactor_Plan.md`, was deleted in commit `6117b7d` once the plan was done — no longer present in the tree): originally every taxonomy term was punned (both `owl:Class` and `owl:NamedIndividual`) to fill `owl:hasValue` restrictions. That was replaced with `someValuesFrom` so subsumption reasoning works automatically without punning — trade-off: `someValuesFrom` is existential, so HermiT classifies individuals into the right damage classes but never materializes a literal, queryable triple (`:ind :hasPipeFabricDamage :CrackFissure`) for the filler.

A sibling branch `dev-instances_approach` (remote-only, individuals-only, no class taxonomy) was considered and rejected for this repo — it avoids the materialization gap but loses automatic subsumption. **Don't suggest switching back to it without raising that trade-off explicitly** — it was already decided once.

## Materialization: turning existential restrictions into literal triples

`scripts/pipeline/materialize_object_properties.py` solves the gap above: realizes each individual's damage-code classes, then a SPARQL CONSTRUCT query walks from those realized classes through the untouched `someValuesFrom` restrictions to emit literal triples (most-specific filler only) to `derived/*_materialized.rdf`/`.ttl`. The source file is never modified (hash-checked). Takes the parsed M150-Onto file as one optional positional argument (default `../m150-onto/m150-onto-parsed.rdf`), merges it with `SDCO.rdf` and the m150-onto base ontology (imports resolved via `catalog-v001.xml`), and writes `derived/<data stem>_materialized.rdf`. The source files are hash-checked.

```bash
make materialize DATA=../m150-onto/m150-onto-parsed.rdf   # DATA is optional
```

**Default path (fast, seconds):** `classify_individuals()` forward-chains the `equivalentClass` patterns directly with SPARQL UPDATE — every damage code is defined as either a plain `hasValue` restriction or an intersection of a base code class with one more `hasValue` restriction, so full DL realization was never actually needed for this taxonomy shape. Full run on the parsed M150 file (108 condition reports, m150-onto 0.7.0 parser): ~23s, 159 triples (re-measured 2026-12-02; classification 0.2s, the rest is the CONSTRUCT query).

**`--reason` flag (slow, minutes+):** runs full DL realization via `owlready2` instead, kept only as a correctness oracle. `--reasoner pellet` (default) or `--reasoner hermit`. Pellet is the oracle for full datasets: on the m150-onto example (108 condition reports, m150-onto 0.7.0 parser, 2026-12-02) it took 207.5 s to realize (231 s total) and produced output identical to the fast path (0.2 s classification, 23 s total, 159 triples). HermiT is used only for the small test fixtures (2s) and `tests/test_reasoning.py`, not for full datasets (the merged ontology with m150-onto's imports is SROIF(D) since m150-onto 0.8.0).

**Bug fixed in this pass:** the CONSTRUCT query used to require `?ind a owl:NamedIndividual`, but `owlready2`'s RDF/XML export drops that explicit triple on round-trip — so every prior `--reason` run silently matched zero individuals (`derived/*_materialized.rdf` were empty stubs before this fix, regardless of dataset). The query no longer requires that clause; the type-walk already anchors `?ind` to real individuals.

Reuse the CONSTRUCT query for any new object property or damage code rather than writing new SWRL or hand-walking inferred types — it already generalizes across all object properties and the full subclass hierarchy. If a future damage-code class needs an `equivalentClass` pattern beyond plain-hasValue / one-level-intersection, extend `classify_individuals()`'s two SPARQL UPDATE queries rather than reintroducing HermiT as the default.

## Other scripts

- `tests/test_classify_individuals.py` — pytest self-check for `classify_individuals()`'s two forward-chaining rules (simple + intersection `equivalentClass` patterns) against a toy graph. Run after touching that function.
- `scripts/authoring/generate_labels.py` — derives an `@en` `rdfs:label` for every SDCO class from its name and axioms (condition-code / intersection / CamelCase / verbatim branches) and appends them to `SDCO.rdf` as one regenerable marker-delimited block (`---- BEGIN/END GENERATED LABELS ----`) at the end of the file. Fills gaps only — never overwrites a label that already exists anywhere in the file — and is idempotent (strips its own prior block before re-parsing). `--dry-run` prints the block. `tests/test_generate_labels.py` is its assert-based self-check; `tests/test_structure.py::test_every_sdco_class_has_a_label` keeps the gap closed.
- `scripts/authoring/generate_isdefinedby.py` — same block mechanism (`---- BEGIN/END GENERATED ISDEFINEDBY ----`): traces every code class (the 504 with an `equivalentClass`) to DIN EN 13508-2 via `rdfs:isDefinedBy "DIN EN 13508-2, main code BAB, characterization 2 = A"`, read from the axiom, not the name (code-level, no table number). Observation classes instead take `"DIN EN 13508-2, <din_clause>"` from the reviewed `din_clause` column of `observation_comments.csv` (165 rows, e.g. `Table 12, DCG char1 (E)`); the remaining Observation classes are derived from the code classes whose `someValuesFrom` restrictions point at them (`Table 4, BAB char2 (C); ...`, tables learned from the CSV clauses). Only SDCO's own groupings (`Cause`, `Location`, `OtherObservation`, `ConnectingPipelineDischargeDirection`) stay untraced, listed in `tests/test_structure.py::UNTRACED_OBSERVATION_CLASSES`. Self-check `tests/test_generate_isdefinedby.py`; `tests/test_structure.py::test_every_code_class_is_traced_to_the_standard`, `::test_din_clause_rows_are_traced_to_the_standard` and `::test_every_observation_class_is_traced_to_the_standard` keep the gap closed.
- `scripts/authoring/generate_definitions.py` — same block mechanism (`---- BEGIN/END GENERATED DEFINITIONS ----`, after the other two blocks): gives every sdco# class and property without `rdfs:comment`/`skos:definition`/`dcterms:description` a `skos:definition@en` (FOOPS! VOC4), composed only from SDCO's own labels and axioms (main code, characterization, observation, category and property templates), never from DIN text or existing comments. Foreign (m150-onto, swrla) terms are not defined. Adds the `skos:` prefix to the header if missing. Self-check `tests/test_generate_definitions.py`; `tests/test_structure.py::test_every_sdco_term_has_a_description` keeps the gap closed.
- `scripts/authoring/generate_labels_de.py` — German labels (issue #14): one `rdfs:label@de` for every sdco# class and property with an `@en` label, in the block `---- BEGIN/END GENERATED LABELS DE ----` (last block, run last in `make regen`). Base terms (taxonomy classes, categories, properties) are read from the reviewed `scripts/authoring/labels_de.csv` (labels only, short terms of the German DIN EN 13508-2; `din_ref` = table/code reference, `confidence` sure|check); code classes are composed like the English ones ("BAB (Rissbildung)", "BAB Charakterisierung 1=A (...)"). No definitions or other DIN prose in the repo. `generate_labels.py`/`generate_definitions.py` only look at non-German labels (`build_explainer.label_en`), so the German block never changes the English output. Self-check `tests/test_generate_labels_de.py`; `tests/test_structure.py::test_every_sdco_term_has_a_german_label` keeps the gap closed.

The one-time namespace-recovery scripts (formerly `scripts/obsolete/`) and the benchmark dataset were removed; see git history before the restructure commit if needed.

## Severity layer and synthetic example (public/private split)

`severity/` holds the severity mechanism (SHACL-AF rules generated from `rules_<NAME>.csv`, see `severity/README.md`) and only the `illustrative` rule set is public. DWA-M 149-3 thresholds are copyrighted: `severity/rules_dwa.csv`, `shapes_dwa.ttl`, `check_severity.py`, `check_build_map.py`, `fixtures/`, `derived/` and the private `severity/Makefile` are git-ignored and must never be committed or shipped; do not put thresholds, band boundaries, DN/material classes or table references from DWA-M 149-3 into any tracked file (citing it as the source of the 0-4/D-S-B scheme is fine). `examples/synthetic/` is an invented DWA M 150 file with expected values; `make verify` reproduces all claims (`examples/synthetic/VERIFY.md`), `make severity|map|parse|serve` run the stages, `make release-bundle` builds `dist/` after the release commit (a release also bumps `version`/`date-released` in `CITATION.cff`; publishing the GitHub release triggers the Zenodo archive, concept DOI 10.5281/zenodo.24705833); `examples/bundle/{README.md,Makefile}` become the bundle root files (`make run XML=...` on any M 150 XML via `scripts/pipeline/run_chain.py`; never copy partner data or outputs into the repo). `severity/check_map_js.py` smoke-tests a built map in node (part of `make verify`).

## Test suite

`tests/` (pytest) checks `SDCO.rdf` itself, not just the Python scripts. Full rationale, file-by-file design, and findings: `docs/design-specs/SDCO_Testing_Suite_Design_Spec.md` — read it before touching `tests/`.

- **Tier 1** (`tests/test_structure.py`, `tests/test_classification.py`, plus the assert-based self-checks of the scripts, `tests/test_{classify_individuals,generate_*,apply_comments}.py`; default `pytest` / `make test`, ~1-2s): rdflib-only structural invariants over `SDCO.rdf`, plus a fixture round trip through `classify_individuals()`/`CONSTRUCT_QUERY`.
- **Tier 2** (`tests/test_reasoning.py`, opt-in via `pytest -m reasoner`, ~10s): HermiT via `owlready2`, needs a JDK and the sibling `m150-onto` repo. Both tiers currently pass. Two real ontology defects the suite once surfaced (design spec §4b) — `:BBC`'s `equivalentClass` wrongly reading literal `"BBB"`, and the `BCA1_*` family having no disjointness axioms — were fixed in commit `ab9ec6d`.
- Test individuals live in `tests/fixtures/test_individuals.rdf` — hand-authored (Protégé-shaped RDF/XML), not generated. Each individual's expected damage-code `rdf:type`(s) must be derived from HermiT (`python scripts/pipeline/materialize_object_properties.py tests/fixtures/test_individuals.rdf --reason --reasoner hermit --output <scratch file>`), **never** by hand-guessing or by copying `classify_individuals()`'s own output back in — that would make the test circular.

## Journal paper (KaSyTwin project)

SDCO is part of **KaSyTwin**, and we are now tasked with writing a journal paper on SDCO itself. `latex/main-paper/main.tex` is the paper's main file. Since 2026-12-01 it targets **Emerald, *Construction Innovation*** (plain `article` class with the Emerald Overleaf preamble, biblatex `authoryear` + biber, structured abstract Purpose / Design/Methodology/Approach / Findings / Originality/Value). Sections: Introduction / Background and Related Work / Sewer Damage Classification Ontology (Scope Definition … Ontology Documentation) / Results / Discussion (Research Questions Revisited, Transferability, Benefits, Limitations, Towards a Severity Layer) / Conclusions and Outlook. Earlier ports are archived in `latex/archived-templates/` (`mdpi/` incl. MDPI's `template.tex`, `elsarticle/`, `emerald-template/` = the original Emerald template source); consult `emerald-template/` for markup conventions. Build from Windows: `powershell.exe -NoProfile -Command "cd '<winpath of latex/main-paper>'; latexmk -pdf -interaction=nonstopmode main.tex"` (use `-g` if latexmk wrongly reports up-to-date).

**`latex/` is git-ignored, so the paper has no version control.** Before major edits, copy `main.tex`, `main.pdf` and `KaSyTwin_File.bib` into a dated folder `latex/snapshots/YYYY-MM-DD_<reason>/` (first one: `2026-12-01_before-section-writing`). DWA-M 149-3 (2024) PDF for the severity section: `latex/resources/DWA-M_149-3_2024-05.pdf` (copyrighted, never publish).

`latex/resources/` (renamed from `archived-papers/` on 2026-12-01) holds prior/related papers and the DWA-M 149-3 PDF, useful as models and background, not to be edited:
- `water-17-00299-v2.pdf` — published KaSyTwin project paper (MDPI *Water*), describes the KaSyTwin project as a whole; SDCO's paper is a sibling/follow-on in the same lineage, so match its framing and terminology where relevant.
- `An-ontology-based-approach-for-sewer-infrastructure-management_Forum-Bauinformatik-2025_1021196.pdf` — related conference paper on the ontology-based sewer infrastructure approach.
- `bachelor-thesis-latex/` — the bachelor thesis that originated **m150-onto** while it was still prototypical; useful for early design rationale but predates the current punning-removal/materialization architecture described above — don't treat its modeling approach as current.

## References (journal paper)

`latex/main-paper/KaSyTwin_File.bib` — Better BibTeX auto-export ("Keep Updated") from the relevant Zotero collection; regenerates automatically whenever the collection changes, no manual re-export needed. `main.tex` uses it via `\addbibresource{KaSyTwin_File.bib}` (biblatex; switched 2026-11-30). Never hand-edit it (Zotero overwrites it); add missing references in Zotero. `latex/main-paper/references.bib` is the previous export (last updated 2026-11-28) and is no longer used. Older `latex/bibtex-kasytwin/KaSyTwin_File.bib` is a one-off Citavi export, unrelated to this workflow.

## Working with the ontology

- **Prototyping**: Protégé, HermiT/Pellet reasoner.
- **Python tooling**: `rdflib` (Turtle parsing, SPARQL CONSTRUCT) + `owlready2` (HermiT and Pellet reasoning). Java (`jdk-23`+) must be on PATH for both via owlready2.
- Loading via owlready2 on Windows: pass a bare filename with the directory added to `owlready2.onto_path` — `file:///C:/...` IRIs fail with `OSError: Invalid argument`.
- After any reasoning run, check `default_world.inconsistent_classes()` is empty before trusting results.
- Branch discipline: `dev-classes_approach` was merged into `main` for the `0.1.0` release (2026-09-16, commit `03d92ed`); `main` now carries the full classes-approach/materialization work and is the active branch — there is no separate `dev-sdco` branch. `dev-instances_approach` remains remote-only and rejected (see above); don't revive it without raising the trade-off. Check with the user before force-pushing or rewriting history on `main`.
