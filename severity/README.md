# SDCO severity layer

Derives preliminary condition classes (Zustandsklassen 0-4, 0 = worst) for the requirements D (Dichtheit), S (Standsicherheit) and B (Betriebssicherheit) from SDCO code classes, following the scheme of DWA-M 149-3. The layer is a mechanism: SDCO classifies a condition report (`classify_individuals()`), then SHACL-AF rules generated from a table of rules (a CSV) attach `sev:PreliminaryAssessment` individuals. Python only runs the engine; there is no rule logic in code.

The real DWA-M 149-3 thresholds are DWA-copyrighted and not included. This repository ships `illustrative` rules instead: invented round numbers for the codes BAB (cracks) and DAF (node surface damage), enough to exercise every mechanism (characterizations, quantification bands, crack length, manhole zones, case-by-case, no class defined). Their ids start with `ILL-` and every rule string starts with `ILLUSTRATIVE (not DWA-M 149-3):`. Results must not be read as an assessment.

## Rule sets

A rule set `NAME` is one CSV, `severity/rules_NAME.csv`, from which `generate_shapes.py --rules NAME` writes `severity/shapes_NAME.ttl`; all other commands take `--rules NAME`. Someone licensed to use DWA-M 149-3 can create their own `rules_dwa.csv` with the columns below and run the same commands with `RULES=dwa` (git-ignored here, so it is never committed).

CSV columns, one row per table row or band:

- `rule_id`, `table`, `code` (SDCO main code, e.g. BAB), `c1`, `c2` (allowed characterization values as a string of letters, empty = any), `area` (manhole zones, node codes)
- `requirement` (D, S or B), `w_lo`/`w_hi` (quantification band, lo <= w < hi), `result` (0-4, `CBC` = case by case, `NOCLASS` = no class defined)
- `dn_lo`/`dn_hi`/`materials` (pipe DN band and M150 material codes, for rows that apply when the crack runs the pipe length), `len_min` (minimum crack length in metres), `general` (1 = fallback that the specific rows replace), `inputs` (what the row needs), `rule_string` (the exact `sev:derivedFromRule` text)

## Commands

From the repository root (or the `make` equivalents `make severity|map DATA=... RULES=...`):

```
uv run python severity/generate_shapes.py --rules NAME            # rules_NAME.csv -> shapes_NAME.ttl
uv run python severity/run_shacl.py DATA.rdf --rules NAME [--out-dir DIR]   # -> DIR/<stem>_severity_NAME.ttl
uv run python severity/build_map.py DATA.rdf --rules NAME [--out-dir DIR]   # needs the run_shacl.py output -> DIR/<stem>_map_NAME.html
uv run python severity/check_generate_shapes.py                   # generator self-check (skips rule sets whose CSV is absent)
uv run python examples/synthetic/check_synthetic.py               # synthetic example against hand-written expected values
```

`DATA.rdf` is a parsed M150 file (default `../m150-onto/m150-onto-parsed.rdf`). The synthetic example is `examples/synthetic/`; `make verify` reproduces it end to end. The map loads OpenStreetMap tiles, which refuse `file://` pages: open it with `make serve`.

## Files

- `severity_vocab.ttl`: vocabulary (OWL only, no thresholds).
- `SDCO-severity-shapes.ttl`: rule-set independent part (prefixes, SHACL Core input checks, crack-length derivation as shape order 0).
- `rules_illustrative.csv`, `shapes_illustrative.ttl`: the illustrative rule set and its generated shapes (one `sh:SPARQLRule` per row; rows needing a DN band or crack length are rule order 1, the general fallback order 2).
- `generate_shapes.py`, `run_shacl.py`: generator and thin runner (pyshacl with SHACL-AF, `advanced=True`).
- `build_map.py` + `map_template.html`: interactive map (Leaflet and proj4js from cdnjs, OSM tiles). Coordinates stay native in the payload and are converted in the browser; the `CRS` dict maps the CoordinateSystem label (GK, UTM) to an EPSG code. Easting/northing come from `hasEasting`/`hasNorthing`, else `hasEastCoordinate`/`hasNorthCoordinate`. Inspection to pipe/node via `m150:inspects`, report to inspection via `isChildOf`. The banner names the rule set.

## Model

`?report sev:hasPreliminaryAssessment ?a`, with `?a` a `sev:PreliminaryAssessment` carrying `sev:requirement`, either `sev:conditionClass` (integer; the vocabulary classes link to it via `sev:classValue`), `sev:requiresCaseByCaseAssessment true` or `sev:noClassDefined true` (empty table cell), and `sev:derivedFromRule` (the CSV `rule_string`, including which row variant fired). Assessment IRIs are deterministic (report local name + rule id), so reruns are idempotent.

Crack length: derived from continuous-observation codes in `m150:hasLinearDamage` (DIN EN 13508-2): length = |station(B<n>) - station(A<n>)| in metres for the same code and inspection report, written as `sev:crackLength` onto both records. An unnumbered A/B pair counts only if unambiguous; C records are ignored; a code without a continuous observation is a point observation and gets no length. An explicit `sev:crackLength` on a report is kept (override). Rows with `dn_hi` additionally need the inspected pipe's material, DN and length (checked by SHACL Core input shapes: a missing input is reported as a violation, not silently skipped).

pyshacl is slow (each rule is a SPARQL query per focus node): about 15 s for the synthetic example.
