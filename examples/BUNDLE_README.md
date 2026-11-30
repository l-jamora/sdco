# SDCO reproducibility bundle

Two repositories side by side, as the SDCO tooling expects them (`sdco/catalog-v001.xml` and the `../m150-onto` defaults resolve unchanged):

- `sdco/`: the SDCO ontology, scripts, severity layer (illustrative thresholds only) and the synthetic example.
- `m150-onto/`: the DWA M 150 exchange-format ontology and its parser (the tagged release SDCO was built against).

## Reproduce

Requirements: [uv](https://docs.astral.sh/uv/) and internet access for the first dependency download. Java is needed only for the optional reasoner tests (`make test-reasoner`).

```
cd sdco
make verify
```

`make verify` parses `examples/synthetic/sdco-synthetic.xml`, materializes, validates, derives the severity classes and builds the map, then compares each result with the shipped copy and with the hand-written expected values, and prints PASS or FAIL per claim. `examples/synthetic/VERIFY.md` lists each claim and where it is checked. To view the map: `make serve`, then open `http://127.0.0.1:8000/sdco-synthetic-parsed_map_illustrative.html`.

The example data is invented. The severity thresholds are illustrative; the real DWA-M 149-3 thresholds are copyrighted and not included.
