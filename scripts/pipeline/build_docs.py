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
<p>SDCO gives the literal condition codes of M150-Onto (for example <code>BAB</code> with its characterizations) a semantic definition.
Each code is an OWL class defined by an <code>owl:equivalentClass</code> pattern over the code literals and placed in a taxonomy of
damage groups, so a reasoner (or the forward-chaining script shipped with the repository) classifies inspection data automatically.
Source: <a href="https://github.com/l-jamora/sdco">github.com/l-jamora/sdco</a>; archived releases:
<a href="https://doi.org/10.5281/zenodo.24705833">doi:10.5281/zenodo.24705833</a>.</p>
""")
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
