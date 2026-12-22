"""The pyArchInit thesaurus in SKOS (tools/pyarchinit_thesaurus_to_skos.py).

Checks every generated module against its cards: each list is a scheme with
the card's IRI, under GPL-2.0-or-later with pyArchInit's attribution; each
concept has a label, a notation where pyArchInit gives a sigla, a source, and
its scheme; no concept carries two labels in one language.
"""
from pathlib import Path

import pytest
import yaml
from rdflib import Graph, Literal, URIRef
from rdflib.namespace import DCTERMS, OWL, RDF, SKOS

REPO = Path(__file__).resolve().parents[1]
CARDS = {}
for f in sorted((REPO / "schemes").glob("pyarchinit-*.yaml")):
    s = yaml.safe_load(f.read_text(encoding="utf-8"))["scheme"]
    CARDS[s["id"]] = s
_G = {}


def graph(path):
    if path not in _G:
        _G[path] = Graph().parse(REPO / path, format="turtle")
    return _G[path]


def test_the_pyarchinit_modules_are_there():
    assert len(CARDS) >= 50
    assert (REPO / "sources/pyarchinit/REPORT.md").is_file()


@pytest.mark.parametrize("sid", sorted(CARDS))
def test_card_is_external_gpl_and_attributed(sid):
    s = CARDS[sid]
    assert s["origin"] == "external" and s["authority"] == "pyArchInit"
    assert s["license"] == "GPL-2.0-or-later"
    assert "Enzo Cocca" in s["attribution"]
    assert s["uri"].startswith("https://w3id.org/extendedmatrix/vocab/pyarchinit/") and s["uri"].endswith("/")
    assert s["resolve"]["path"].startswith("skos/pyarchinit-")
    assert "unverified_languages" not in s


@pytest.mark.parametrize("sid", sorted(CARDS))
def test_scheme_and_concepts(sid):
    s = CARDS[sid]
    g = graph(s["resolve"]["path"])
    scheme = URIRef(s["uri"])
    assert (scheme, RDF.type, SKOS.ConceptScheme) in g
    assert str(g.value(scheme, OWL.versionInfo)) == str(s["version"])
    assert str(g.value(scheme, DCTERMS.license)) == "https://spdx.org/licenses/GPL-2.0-or-later.html"
    concepts = set(g.subjects(SKOS.inScheme, scheme))
    assert concepts, f"{sid}: no concepts"
    for c in concepts:
        assert str(c).startswith(s["uri"])
        assert (c, RDF.type, SKOS.Concept) in g
        labels = [o for o in g.objects(c, SKOS.prefLabel) if isinstance(o, Literal)]
        assert labels, f"{c}: no prefLabel"
        langs = [o.language for o in labels]
        assert all(langs) and all(l == l.lower() for l in langs), f"{c}: language tags lower case"
        assert len(langs) == len(set(langs)), f"{c}: two prefLabels in one language"
        assert list(g.objects(c, DCTERMS.source)), f"{c}: no source"
        assert len(list(g.objects(c, SKOS.notation))) <= 1


def test_no_project_list_and_no_yes_no_list_went_in():
    codes = {(s["pyarchinit"]["nome_tabella"], s["pyarchinit"]["tipologia_sigla"]) for s in CARDS.values()}
    for out in [("us_table", "2.16"), ("us_table", "2.1"), ("us_table", "203.203"), ("site_table", "1.4")]:
        assert out not in codes
