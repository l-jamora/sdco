"""Regenerate the WIDOCO documentation of SDCO.rdf into docs/ (make docs).

Runs WIDOCO into a scratch dir, replaces the two placeholder paragraphs with real
text (abstract, introduction with the link to the interactive explainer), and
copies the result into docs/. Only WIDOCO's own files are replaced; docs/explainer/,
docs/logo.*, docs/design-specs/ are never touched. Re-runnable.

    python scripts/pipeline/build_docs.py [--jar ~/.local/share/widoco/widoco.jar]
"""
import argparse
import re
import shutil
import subprocess
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
DOCS = ROOT / "docs"
OWNED = ["index.html", "ontology.ttl", "ontology.owl", "ontology.nt", "ontology.jsonld",
         "provenance", "resources", "webvowl"]  # replaced on every run

ABSTRACT = ("SDCO formalizes the visual-inspection codes for drains and sewers (DIN EN 13508-2) "
            "as an OWL class taxonomy, so that condition-report codes of the DWA-M 150 exchange "
            "format can be classified, queried and reasoned over by meaning instead of by literal code.")
INTRO = ("""
<p>Visual inspections of drains and sewers are recorded in the coding system of DIN EN 13508-2, in which each observation is described by a main code, such as <code>BAB</code> for a fissure, and up to two characterizations. In the DWA-M 150 exchange format and its ontology M150-Onto, however, these codes are stored as literal values, leaving their meaning to the reader of the standard rather than to the machine. SDCO closes this gap by defining every code as an OWL class through an <code>owl:equivalentClass</code> pattern over the code literals, placing it within a taxonomy of damage groups such as <code>Fissure</code> or <code>Deformation</code>. This structure enables a reasoner, or the forward-chaining script provided in the repository, to classify inspection data automatically, allowing condition reports to be queried by the damage they describe rather than by their literal code.</p>
<p>SDCO was developed within the KaSyTwin project, which investigates the digital-twin-based management of sewer systems (Hartmann et al. 2025), and builds on M150-Onto, whose condition reports it classifies. Every code class is traced back to the standard through <code>rdfs:isDefinedBy</code>, while English and German labels and a definition for every term document the ontology itself.</p>
<p>Source: <a href="https://github.com/l-jamora/sdco">github.com/l-jamora/sdco</a>; archived releases:
<a href="https://doi.org/10.5281/zenodo.24705833">doi:10.5281/zenodo.24705833</a>.</p>
""")
REFERENCES = ("""
<ul>
<li>DIN EN 13508-2:2011. <i>Untersuchung und Beurteilung von Entwässerungssystemen außerhalb von Gebäuden &ndash; Teil 2: Kodiersystem für die optische Inspektion</i>. Beuth Verlag.</li>
<li>DWA-M 150 (2010). <i>Datenaustauschformat für die Zustandserfassung von Entwässerungssystemen</i>. DWA, Hennef.</li>
<li>Jamora, L. (2026). M150-Onto. Zenodo. <a href="https://doi.org/10.5281/zenodo.24711762">https://doi.org/10.5281/zenodo.24711762</a></li>
<li>Valles Gómez, R., Jamora, J. L., Gölzhäuser, P., Hartmann, S., Babaei Ravandi, A., Morgenstern, H., &amp; Klemt-Albert, K. (2025). An Ontology-Based Approach for Sewer Infrastructure Management. <i>36. Forum Bauinformatik 2025</i>, 163&ndash;170. <a href="https://doi.org/10.18154/RWTH-CONV-254905">https://doi.org/10.18154/RWTH-CONV-254905</a></li>
<li>Hartmann, S., et al. (2025). Digital-Twin-Based Management of Sewer Systems: Research Strategy for the KaSyTwin Project. <i>Water</i>, 17(3), 299. <a href="https://doi.org/10.3390/w17030299">https://doi.org/10.3390/w17030299</a></li>
</ul>
""")
OLD_REFS = "Add your references here. It is recommended to have them as a list."
# Header fixes: (WIDOCO output, replacement). Latest version = the ontology IRI, not the namespace;
# the dcterms:source literal is not a URL; there is only one language, so no index-en.html link.
HEADER_FIXES = [
    ('<a href="https://w3id.org/sdco#">https://w3id.org/sdco#</a>',
     '<a href="https://w3id.org/sdco">https://w3id.org/sdco</a>'),
    ('<a href="DIN EN 13508-2:2011-08 (EN 13508-2:2003+A1:2011)">DIN EN 13508-2:2011-08 (EN 13508-2:2003+A1:2011)</a>', 'DIN EN 13508-2:2011-08 (EN 13508-2:2003+A1:2011)'),
    ('<div style="float:right">language <a href="index-en.html"><b>en</b></a> </div>', ''),
    ('href="http://dx.doi.org/', 'href="https://doi.org/'),
]
OLD_ABS = ("This is a placeholder text for the abstract. The abstract should contain a couple of "
           "sentences summarizing the ontology and its purpose.")
OLD_INTRO = ("This is a place holder text for the introduction. The introduction should briefly "
             "describe the ontology, its motivation, state of the art and goals.")


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--jar", default=str(Path.home() / ".local/share/widoco/widoco.jar"))
    ap.add_argument("--ont", default=str(ROOT / "SDCO.rdf"))  # Turtle despite .rdf; OWLAPI sniffs it
    a = ap.parse_args()
    with tempfile.TemporaryDirectory() as tmp:
        out = Path(tmp) / "w"
        subprocess.run(["java", "-jar", a.jar, "-ontFile", a.ont, "-outFolder", str(out),
                        "-rewriteAll", "-getOntologyMetadata", "-lang", "en", "-webVowl",
                        "-includeAnnotationProperties", "-uniteSections"],
                       check=True, stdout=subprocess.DEVNULL)
        page = out / "index-en.html"
        html = page.read_text(encoding="utf-8")
        assert OLD_ABS in html and OLD_INTRO in html, "WIDOCO placeholder text changed; update build_docs.py"
        html = html.replace(OLD_ABS, ABSTRACT).replace(OLD_INTRO, INTRO)
        assert html.count(OLD_REFS) == 1, "WIDOCO references placeholder changed; update build_docs.py"
        html = html.replace(OLD_REFS, REFERENCES)
        for old, new in HEADER_FIXES:
            assert html.count(old) == 1, f"WIDOCO header changed, not found once: {old}"
            html = html.replace(old, new)
        # WIDOCO writes a malformed width="50/" on the foaf:logo img; show it 160 px high (about 457 px wide).
        html, n_logo = re.subn(r'(<img src="[^"]*") width="50/">', r'\1 height="160" alt="SDCO logo">', html)
        assert n_logo == 1, "WIDOCO logo tag changed; update build_docs.py"
        (out / "index.html").write_text(html, encoding="utf-8")
        for name in OWNED:
            dst = DOCS / name
            shutil.rmtree(dst) if dst.is_dir() else dst.unlink(missing_ok=True)
            src = out / name
            shutil.copytree(src, dst) if src.is_dir() else shutil.copy2(src, dst)
    print("[done] WIDOCO output in docs/")


if __name__ == "__main__":
    main()
