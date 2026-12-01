"""JS smoke check for a generated map: run its inline script in node against minimal stubs for L, proj4 and document,
so a missing variable (like the 0.4.0 `layer`) throws. Asserts one polyline per drawn pipe, one circle marker per pipe report
and one node marker per node with coordinates. Run: uv run python severity/check_map_js.py MAP.html
Exit 0 = pass, 1 = fail, 77 = node not installed (skip)."""
import json
import re
import shutil
import subprocess
import sys
from pathlib import Path

STUB = r"""
const counts = {polyline: 0, circleMarker: 0, marker: 0};
const chain = () => new Proxy(function () {}, {get: (_, k) => (k === "then" ? undefined : chain()), apply: () => chain()});
const make = k => (...a) => { counts[k]++; return chain(); };
const L = {map: () => chain(), tileLayer: () => chain(), layerGroup: () => chain(), divIcon: () => ({}),
           polyline: make("polyline"), circleMarker: make("circleMarker"), marker: make("marker")};
const proj4 = Object.assign((a, b, xy) => [6 + xy[0] * 1e-6, 50 + xy[1] * 1e-8], {defs: () => {}});
const el = () => ({textContent: "", innerHTML: "", dataset: {}, addEventListener() {}, setAttribute() {}});
const document = {getElementById: el, querySelectorAll: () => [], documentElement: el()};
const getComputedStyle = () => ({getPropertyValue: () => "#000"});
const matchMedia = () => ({matches: false});
"""


def check(html: Path):
    """Returns (status, message); status is 'PASS', 'FAIL' or 'SKIP'."""
    node = shutil.which("node")
    if not node:
        return "SKIP", "node not installed"
    scripts = re.findall(r"<script>(.*?)</script>", html.read_text(), re.S)
    if not scripts:
        return "FAIL", "no inline script"
    js = (STUB + "const SCRIPT = " + json.dumps(scripts[-1]) + ";\n"
          "let D; try { D = new Function('L','proj4','document','getComputedStyle','matchMedia', SCRIPT + '\\nreturn DATA;')(L, proj4, document, getComputedStyle, matchMedia); }\n"
          "catch (e) { console.log('THROWN ' + e); process.exit(1); }\n"
          "console.log(JSON.stringify({counts, pipes: D.pipes.length, nodes: D.nodes.filter(n => n.coords).length, "
          "reports: D.pipes.reduce((s, p) => s + p.reports.length, 0)}));\n")
    r = subprocess.run([node, "-"], input=js, capture_output=True, text=True)
    if r.returncode:
        return "FAIL", (r.stdout + r.stderr).strip()[-300:]
    out = json.loads(r.stdout.strip().splitlines()[-1])
    c = out["counts"]  # one draw() at load; nodes are markers, or circle markers on large networks
    ok = c["polyline"] == out["pipes"] and c["circleMarker"] + c["marker"] == out["reports"] + out["nodes"]
    return ("PASS" if ok else "FAIL"), f"{c['polyline']} pipe layers, {c['circleMarker']} circle markers, {c['marker']} node markers; payload {out['pipes']} pipes, {out['nodes']} nodes, {out['reports']} pipe reports"


if __name__ == "__main__":
    status, msg = check(Path(sys.argv[1]))
    print(f"{status}: {msg}")
    sys.exit({"PASS": 0, "FAIL": 1, "SKIP": 77}[status])
