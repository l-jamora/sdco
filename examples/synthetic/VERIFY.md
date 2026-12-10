# Verification: claim -> where it is checked

`make verify` (repository root; needs uv and the sibling `../m150-onto` at tag v0.10.0) runs `verify.py`. It writes everything into a scratch directory, never into the repository, compares each result with the shipped copy (RDF by graph isomorphism, because Turtle and RDF/XML serialization order is not stable), and prints PASS or FAIL per claim.

| Claim | Checked by |
|---|---|
| `sdco-synthetic.xml` parses with OntoParser into exactly the shipped `sdco-synthetic-parsed.rdf` | `verify.py` step parse (isomorphism) |
| Materialization yields 106 findings (212 triples: 124 on pipe reports, 88 on node reports) and 11 quantifications (55 triples) equal to the shipped `sdco-synthetic-materialized.rdf` | `verify.py` step materialize; per-report fillers in `check_synthetic.py` |
| Every report gets exactly the SDCO classes in EXPECTED.md (XYZ none) | `check_synthetic.py` (`EXPECTED`) |
| `make validate` reports 73 reports checked and 4 violations (H03 1.0 BAD char 2 without char 1 B, XYZ, char 1 Q, BBG char 1) | `verify.py` step validate; the three offenders in `check_synthetic.py` (`VIOLATIONS`) |
| The shipped `derived/sdco_shapes.ttl` is what the generator produces from `SDCO.rdf` | `verify.py` step shapes (isomorphism) |
| Illustrative severity: 34 assessments on 24 reports (176 triples), values and rule ids as in EXPECTED.md, 2 input gaps | `verify.py` step severity (isomorphism with `sdco-synthetic-parsed_severity_illustrative.ttl`); values in `check_synthetic.py` (`SEVERITY`, `INPUT_GAPS`) |
| Crack lengths 4.0 / 2.5 / 3.0 m, none for the point BAB | `check_synthetic.py` (`CRACK_LENGTH`) |
| Map payload: EPSG:25832, 7 pipes, 8 nodes, 73 reports, report positions as in EXPECTED.md | `verify.py` step map (byte-equal HTML `sdco-synthetic-parsed_map_illustrative.html`); positions in `check_synthetic.py` (`MAP_POINTS`) |
| Competency questions CQ5–CQ9 and CQ11 answer 4 / 3 / 1 / 9 / 3 / 0 over SDCO, identical to the baseline over the raw literals | `check_synthetic.py` (`CQ_ANSWERS`, via `scripts/pipeline/competency_questions.py`) |
| Rule CSV, generated shapes and rule strings agree; generator is idempotent | `severity/check_generate_shapes.py` |
| Ontology invariants (labels, traceability to DIN EN 13508-2, equivalent classes, shapes) | `make test` (pytest, tier 1) |

The expected values in `check_synthetic.py` were written by hand from DESIGN.md, `SDCO.rdf` and the rule CSV before the pipeline ran on the file (see EXPECTED.md), so they are an independent oracle, not a copy of the output. The HermiT/Pellet reasoner tests (`make test-reasoner`, needs a JDK) are not part of `make verify`.
