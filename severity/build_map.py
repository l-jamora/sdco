"""Private GIS map: data + SDCO classes + severity TTL -> self-contained HTML (Leaflet, proj4js via CDN).
Run: uv run python severity/build_map.py [data.rdf] [--rules NAME] [--out-dir DIR]
(needs <out-dir>/<stem>_severity_<rules>.ttl from run_shacl.py). Output: <out-dir>/<stem>_map_<rules>.html (default out-dir severity/derived).
The map is only as public as the rule set behind it: a licensed rule set must not be published."""
import argparse
import json
from decimal import Decimal
import sys
from pathlib import Path

from rdflib import RDF, RDFS, Graph, Namespace

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "scripts" / "pipeline"))
from materialize_object_properties import CONSTRUCT_QUERY, DEFAULT_DATA, REPO_ROOT, SDCO, classify_individuals, parse_any  # noqa: E402

M = Namespace("https://l-jamora.github.io/m150-onto#")
SEV = Namespace("https://l-jamora.github.io/sdco/severity#")
# CoordinateSystem label -> (EPSG code, proj4 definition); add datasets here.
CRS = {
    "GK": ("EPSG:31466", "+proj=tmerc +lat_0=0 +lon_0=6 +k=1 +x_0=2500000 +y_0=0 +ellps=bessel "
                         "+towgs84=598.1,73.7,418.2,0.202,0.045,-2.455,6.7 +units=m +no_defs"),
    "UTM": ("EPSG:25832", "+proj=utm +zone=32 +ellps=GRS80 +towgs84=0,0,0,0,0,0,0 +units=m +no_defs"),
}


def lit(g, s, p):
    v = g.value(s, p)
    v = v.toPython() if v is not None else None
    return float(v) if isinstance(v, Decimal) else v  # xsd:decimal is not JSON-serializable


def local(u):
    return str(u).split("#")[-1]


BANNER = {"illustrative": "Illustrative thresholds, not DWA-M 149-3"}


def build(data: Path, rules: str = "illustrative", out_dir: Path = HERE / "derived") -> dict:
    sev_file = out_dir / f"{data.stem}_severity_{rules}.ttl"
    if not sev_file.exists():
        sys.exit(f"missing {sev_file}: run `uv run python severity/run_shacl.py {data} --rules {rules} --out-dir {out_dir}` first")
    g = parse_any(REPO_ROOT / "SDCO.rdf")
    g += parse_any(data)
    classify_individuals(g)
    fill = g.query(CONSTRUCT_QUERY).graph
    sev = Graph().parse(sev_file)

    def label(n):
        # prefer English label; fall back to local name
        ls = list(g.objects(n, RDFS.label))
        en = [x for x in ls if getattr(x, "language", None) == "en"]
        return str((en or ls or [local(n)])[0])

    def node_label(n):
        return label(n) if (n, RDFS.label, None) in g else local(n)

    # geometry points by designation
    pts = {}
    for p in g.subjects(RDF.type, M.GeometryPoint):
        cs = g.value(p, M.hasCoordinateSystem)
        csl = label(cs) if cs else None
        if csl not in CRS:
            sys.exit(f"unknown coordinate system label {csl!r} on {p}; add it to CRS")
        pts[lit(g, p, M.hasGeometryPointDesignation)] = (lit(g, p, M.hasEasting) or lit(g, p, M.hasEastCoordinate),  # GP003/GP004, else GP005/GP006
                                                          lit(g, p, M.hasNorthing) or lit(g, p, M.hasNorthCoordinate), csl)
    csls = {v[2] for v in pts.values()}
    if len(csls) != 1:
        sys.exit(f"mixed coordinate systems {csls}")
    crs = CRS[csls.pop()][0]

    def point_for(desig, among=None):
        # first geometry point whose designation starts with desig (optionally restricted to a set)
        for d in sorted(among if among is not None else pts):
            if d.startswith(str(desig)):
                return pts[d][:2]
        return None

    def assessments(r):
        out = []
        for a in sev.objects(r, SEV.hasPreliminaryAssessment):
            d = {"requirement": str(sev.value(a, SEV.requirement)), "rule": str(sev.value(a, SEV.derivedFromRule))}
            if (a, SEV.conditionClass, None) in sev:
                d["conditionClass"] = int(sev.value(a, SEV.conditionClass))
            if sev.value(a, SEV.requiresCaseByCaseAssessment) is not None:
                d["caseByCase"] = True
            if sev.value(a, SEV.noClassDefined) is not None:
                d["noClassDefined"] = True
            out.append(d)
        return sorted(out, key=lambda d: (d["requirement"], d["rule"]))

    def report(r, coords=None):
        classes = [t for t in g.objects(r, RDF.type) if str(t).startswith(str(SDCO))]
        defs = sorted({str(x) for t in classes for x in g.objects(t, RDFS.isDefinedBy)})
        cl = sev.value(r, SEV.crackLength)
        return {
            "id": local(r), "code": lit(g, r, M.hasConditionCode),
            "char1": lit(g, r, M.hasCharacterization1), "char2": lit(g, r, M.hasCharacterization2),
            "quant1": lit(g, r, M.hasQuantification1),
            "station": lit(g, r, M.hasPipeSectionConditionStation), "depth": lit(g, r, M.hasNodeConditionDepth),
            "positionFrom": lit(g, r, M.hasPositionFrom), "positionTo": lit(g, r, M.hasPositionTo),
            "longText": lit(g, r, M.hasLongText),
            "sdcoClasses": sorted([{"name": local(t), "label": label(t)} for t in classes], key=lambda c: c["name"]),
            "fillers": sorted([{"property": label(p) if (p, RDFS.label, None) in g else local(p), "filler": label(o)}
                               for p, o in fill.predicate_objects(r)], key=lambda f: (f["property"], f["filler"])),
            "definedBy": defs, "coords": coords,
            "crackLength": float(cl) if cl is not None else None, "assessments": assessments(r),
        }

    # inspection -> pipe/node (m150 'inspects'); report -> inspection (isChildOf)
    reports_of = {}
    for r in g.subjects(RDF.type, M.ConditionReport):
        insp = g.value(r, M.isChildOf)
        tgt = g.value(insp, M.inspects) if insp is not None else None
        reports_of.setdefault(tgt, []).append(r)

    pipes, seen = [], set()
    for ps in sorted(g.subjects(RDF.type, M.PipeSection)):
        top, bot = g.value(ps, M.hasPipeSectionTopNodeDesignation), g.value(ps, M.hasPipeSectionBottomNodeDesignation)
        td, bd = lit(g, top, M.hasDesignation), lit(g, bot, M.hasDesignation)
        gp = {lit(g, p, M.hasGeometryPointDesignation)
              for p in g.objects(g.value(ps, M.hasGeometryObjectData), M.hasGeometryPointData)}
        tp, bp = point_for(td, gp), None
        # bottom = the object's other point (the one not starting with the top designation)
        bp = point_for(bd, gp - {d for d in gp if d.startswith(str(td))}) or point_for(bd, gp)
        if tp is None or bp is None:
            sys.exit(f"cannot find end points of {ps}")
        length = lit(g, ps, M.hasPipeSectionLength)
        rs = []
        for r in sorted(reports_of.get(ps, [])):
            seen.add(r)
            st = lit(g, r, M.hasPipeSectionConditionStation)
            f = 0 if st is None else min(max(float(st) / float(length), 0.0), 1.0)
            xy = [tp[0] + f * (bp[0] - tp[0]), tp[1] + f * (bp[1] - tp[1])]
            rs.append(report(r, xy))
        w, prof = lit(g, ps, M.hasPipeSectionProfileWidth), g.value(ps, M.hasPipeSectionProfileType)
        pipes.append({
            "id": local(ps), "designation": lit(g, ps, M.hasDesignation),
            "material": local(g.value(ps, M.hasMaterial)).split("_")[-1] if g.value(ps, M.hasMaterial) else None,
            "dn": f"{local(prof).rsplit('_', 1)[-1]} {w}" if prof is not None else None,
            "length": length, "top": td, "bottom": bd, "coords": [list(tp), list(bp)], "reports": rs})
    nodes = []
    for n in sorted(g.subjects(RDF.type, M.Node)):
        xy = point_for(lit(g, n, M.hasDesignation))
        rs = [report(r, list(xy) if xy else None) for r in sorted(reports_of.get(n, []))]
        seen.update(reports_of.get(n, []))
        nodes.append({"id": local(n), "designation": lit(g, n, M.hasDesignation), "coords": list(xy) if xy else None, "reports": rs})
    missed = set(g.subjects(RDF.type, M.ConditionReport)) - seen
    if missed:
        sys.exit(f"{len(missed)} condition reports not linked to a pipe/node, e.g. {sorted(missed)[0]}")
    return {"banner": BANNER.get(rules, rules), "crs": crs, "proj4": {c: d for c, d in CRS.values()}, "pipes": pipes, "nodes": nodes}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("data", nargs="?", default=str(DEFAULT_DATA))
    ap.add_argument("--rules", default="illustrative")
    ap.add_argument("--out-dir", default=str(HERE / "derived"))
    a = ap.parse_args()
    data, out_dir = Path(a.data), Path(a.out_dir)
    payload = build(data, a.rules, out_dir)
    html = (HERE / "map_template.html").read_text().replace("/*__PAYLOAD__*/null", json.dumps(payload, ensure_ascii=False).replace("</", "<\\/"))
    dest = out_dir / f"{data.stem}_map_{a.rules}.html"
    dest.write_text(html)
    print(f"wrote {dest}: {len(payload['pipes'])} pipes, {len(payload['nodes'])} nodes, "
          f"{sum(len(p['reports']) for p in payload['pipes']) + sum(len(n['reports']) for n in payload['nodes'])} reports")


if __name__ == "__main__":
    main()
