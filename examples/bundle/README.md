# SDCO reproducibility bundle

Two repositories side by side, as the SDCO tooling expects them (`sdco/catalog-v001.xml` and the `../m150-onto` defaults resolve unchanged), plus this README and a `Makefile`:

- `sdco/`: the SDCO ontology, scripts, severity layer (illustrative thresholds only) and the synthetic example.
- `m150-onto/`: the DWA M 150 exchange-format ontology and its parser (the tagged release SDCO was built against).

Requirements: [uv](https://docs.astral.sh/uv/), `make`, and internet access for the first dependency download and, to view the map, for its scripts (cdnjs) and OpenStreetMap tiles. Java is needed only for the optional reasoner tests (`make -C sdco test-reasoner`).

## Run on any DWA M 150 XML file

From this directory:

```
make run XML="path/to/file.xml" [NAME=myrun] [RULES=illustrative]
make serve [NAME=myrun]
make list
```

`make run` parses the XML with the m150-onto parser, materializes the SDCO object-property triples (each finding as a link to a named node plus its `rdf:type`, so the count of triples is twice the number of findings), validates the characterization values against the generated SHACL shapes, derives the preliminary condition classes (severity layer) and builds the interactive map. Results go to `output/<NAME>/` (`NAME` defaults to the file name without extension, unsafe characters replaced by `_`; file names with spaces work):

- `<NAME>-parsed.rdf`, `<NAME>_materialized.rdf`
- `<NAME>_validation.txt` (violations of the SHACL shapes; `<NAME>_shapes.ttl` are the shapes used)
- `<NAME>_severity_<RULES>.ttl`, `<NAME>_map_<RULES>.html`
- `summary.txt`: counts (pipes, nodes, inspections, condition reports, materialized triples, violations, assessments, map contents), time per step, and which steps were skipped and why

Steps that cannot apply are skipped, not failed: without condition reports (master data only) validation is skipped and severity yields 0 assessments, but the map still shows the network; without coordinates, or with a CoordinateSystem label the map does not know (it names the label; add it to the `CRS` dict in `sdco/severity/build_map.py`), the map is skipped. Pipes and nodes without coordinates are left out of the map and counted in `summary.txt`. A UTM label is read as ETRS89 / UTM 32N (EPSG:25832, eastings with or without a `32` prefix), GK as Gauss-Krueger zone 2 (EPSG:31466). Large networks (about 700 pipes) take under a minute for the master-data steps; the pyshacl severity step grows with the number of condition reports.

`make serve` serves `output/<NAME>/` (or `output/` without `NAME`) on `http://127.0.0.1:8000/`; open the `*_map_*.html` there. The map must be opened over http, not as a file, because OpenStreetMap refuses tile requests from `file://` pages.

`RULES` selects the severity rule set. `illustrative` (default) uses invented thresholds and is marked as such on the map; its results must not be read as an assessment. The real DWA-M 149-3 thresholds are copyrighted and not included. Someone licensed to use them can add `sdco/severity/rules_<NAME>.csv` (columns in `sdco/severity/README.md`) and run `make run XML=... RULES=<NAME>`; the shapes are generated on first use. Such outputs must not be published.

Your data stays in the folders you chose: nothing is written outside `output/`, the parser's log in `m150-onto/logs/` and `sdco/.venv`.

## Reproduce the paper's claims

```
cd sdco
make verify
```

`make verify` parses `examples/synthetic/sdco-synthetic.xml` (invented data), materializes, validates, derives the severity classes and builds the map, then compares each result with the shipped copy and with the hand-written expected values, and prints PASS or FAIL per claim, including a script check of the map in node (SKIP if node is not installed). `examples/synthetic/VERIFY.md` lists each claim and where it is checked. `make run XML=sdco/examples/synthetic/sdco-synthetic.xml` gives the same files under `output/sdco-synthetic/`.
