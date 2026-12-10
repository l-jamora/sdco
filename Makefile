# uv run uses the locked .venv without activating it; override with PYTHON=python.
PYTHON ?= uv run python
# Parsed M150-Onto file to materialize (default: the sibling m150-onto repo's example).
DATA ?= ../m150-onto/m150-onto-parsed.rdf

.DEFAULT_GOAL := help
M150_DIR ?= ../m150-onto
M150_TAG ?= v0.10.1
VERSION := $(shell sed -n 's/^version = "\(.*\)"/\1/p' pyproject.toml)
# Severity/map output: next to the data for the public examples, else severity/derived (gitignored).
OUT ?= $(if $(findstring examples/,$(DATA)),$(dir $(DATA)),severity/derived)
RULES ?= illustrative
PORT ?= 8000

.PHONY: help materialize cq shapes validate explainer docs test test-reasoner regen severity map parse serve verify release-bundle

help:
	@echo "make materialize [DATA=file.rdf]  materialize object-property triples into derived/"
	@echo "make cq [DATA=file.rdf]           competency questions CQ1-CQ11; CQ5-CQ9 and CQ11 over SDCO and a literal baseline, must agree"
	@echo "make shapes                       generate SHACL shapes into derived/sdco_shapes.ttl"
	@echo "make validate [DATA=file.rdf]     check characterization values of DATA against the shapes"
	@echo "make explainer                    rebuild docs/explainer/sdco_data.json and docs/explainer/index.html"
	@echo "make docs                         regenerate the WIDOCO documentation into docs/ (needs java, ~/.local/share/widoco/widoco.jar)"
	@echo "make test                         fast pytest tier"
	@echo "make test-reasoner                HermiT tier (needs JDK, slow)"
	@echo "make severity [DATA=..] [RULES=illustrative]  preliminary condition classes -> OUT/<stem>_severity_<rules>.ttl"
	@echo "make map [DATA=..] [RULES=illustrative]       interactive map -> OUT/<stem>_map_<rules>.html (needs make severity first)"
	@echo "make parse XML=in.xml OUT=out.rdf             parse a DWA M 150 XML file with ../m150-onto's OntoParser"
	@echo "make serve [DIR=examples/synthetic]           serve a directory on http://127.0.0.1:8000 (OSM tiles need http)"
	@echo "make verify                                   reproduce all claims about the synthetic example (PASS/FAIL)"
	@echo "make release-bundle [M150_TAG=v0.10.1]         dist/sdco-<version>-bundle.zip (run after the release commit)"
	@echo "make regen                        regenerate char dependencies, labels, isDefinedBy and definitions blocks in SDCO.rdf"

materialize:
	$(PYTHON) scripts/pipeline/materialize_object_properties.py "$(DATA)"

cq:
	$(PYTHON) scripts/pipeline/competency_questions.py "$(DATA)"

shapes:
	$(PYTHON) scripts/pipeline/generate_shapes.py

validate:
	$(PYTHON) scripts/pipeline/generate_shapes.py --validate "$(DATA)"

explainer:
	$(PYTHON) scripts/pipeline/build_explainer.py

docs:
	$(PYTHON) scripts/pipeline/build_docs.py

test:
	$(PYTHON) -m pytest

test-reasoner:
	$(PYTHON) -m pytest -m reasoner

regen:
	$(PYTHON) scripts/authoring/generate_char_dependencies.py
	$(PYTHON) scripts/authoring/generate_quantifications.py
	$(PYTHON) scripts/authoring/generate_labels.py
	$(PYTHON) scripts/authoring/generate_isdefinedby.py
	$(PYTHON) scripts/authoring/generate_definitions.py
	$(PYTHON) scripts/authoring/generate_labels_de.py

severity:
	$(PYTHON) severity/run_shacl.py "$(DATA)" --rules $(RULES) --out-dir "$(OUT)"

map:
	$(PYTHON) severity/build_map.py "$(DATA)" --rules $(RULES) --out-dir "$(OUT)"

# OntoParser has no project env: run it in a throwaway env from its requirements.txt.
parse:
	cd $(M150_DIR) && uv run --no-project --with-requirements ontoparser/requirements.txt \
		python -m ontoparser.parser --input "$(abspath $(XML))" --output "$(abspath $(OUT))"

DIR ?= examples/synthetic
serve:
	$(PYTHON) -m http.server $(PORT) --bind 127.0.0.1 --directory $(DIR)

verify:
	M150_DIR=$(M150_DIR) $(PYTHON) examples/synthetic/verify.py

# Bundle = sdco/ (committed files, git archive HEAD) + m150-onto/ (tag $(M150_TAG)) side by side. Run after the release commit.
release-bundle:
	rm -rf dist/stage && mkdir -p dist/stage/sdco dist/stage/m150-onto
	git archive HEAD | tar -x -C dist/stage/sdco
	git -C $(M150_DIR) archive $(M150_TAG) | tar -x -C dist/stage/m150-onto
	cp examples/bundle/README.md examples/bundle/Makefile dist/stage/
	rm -f dist/sdco-$(VERSION)-bundle.zip && cd dist/stage && python3 -m zipfile -c ../sdco-$(VERSION)-bundle.zip sdco m150-onto README.md Makefile
	rm -rf dist/stage && echo "wrote dist/sdco-$(VERSION)-bundle.zip"
