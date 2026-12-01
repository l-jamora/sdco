# SDCO bundle: run the whole chain on any DWA M 150 XML file (details: README.md).
#   make run XML="path/to/file.xml" [NAME=...] [RULES=illustrative]
#   make serve [NAME=...]    serve output/<NAME>/ (or output/) on http://127.0.0.1:8000/ (map tiles need http, not file://)
#   make list                finished runs
# NAME is often set in the shell environment (WSL: the computer name); only a command-line NAME counts
ifneq ($(origin NAME),command line)
NAME :=
endif
RULES ?= illustrative
PORT ?= 8000

.PHONY: help run serve list
help:
	@sed -n '2,4p' Makefile

run:
	@test -n "$(XML)" || { echo 'usage: make run XML="path/to/file.xml" [NAME=...] [RULES=illustrative]'; exit 2; }
	@x="$$(realpath -- "$(XML)")" && cd sdco && uv run python scripts/pipeline/run_chain.py "$$x" --rules "$(RULES)" $(if $(NAME),--name "$(NAME)")

serve:
	@d="output/$(NAME)"; test -d "$$d" || d=output; test -d "$$d" || { echo "nothing to serve: make run XML=... first"; exit 1; }; \
	echo "http://127.0.0.1:$(PORT)/ serving $$d (Ctrl+C to stop)"; python3 -m http.server $(PORT) --bind 127.0.0.1 --directory "$$d"

list:
	@ls -d output/*/ 2>/dev/null || echo "no runs yet: make run XML=..."
