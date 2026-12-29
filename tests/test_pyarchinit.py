"""The pyArchInit thesaurus in SKOS (tools/pyarchinit_thesaurus_to_skos.py).

Checks every generated module against its cards: each list is a scheme with
the card's IRI, under GPL-2.0-or-later with pyArchInit's attribution; each
concept has a label, a notation where pyArchInit gives a sigla, a source, and
its scheme; no concept carries two labels in one language. A concept
pyArchInit no longer has stays, deprecated.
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
    langs = {o.language for c in graph(s["resolve"]["path"]).subjects(SKOS.inScheme, URIRef(s["uri"]))
             for o in graph(s["resolve"]["path"]).objects(c, SKOS.prefLabel)}
    assert set(s.get("unverified_languages", [])) == langs - {"it"}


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


WITHDRAWN = yaml.safe_load((REPO / "sources/pyarchinit/withdrawn.yaml").read_text(encoding="utf-8"))["withdrawn"]
BASE = "https://w3id.org/extendedmatrix/vocab/pyarchinit/"


@pytest.mark.parametrize("w", WITHDRAWN, ids=lambda w: w["concept"])
def test_a_withdrawn_concept_still_resolves(w):
    g = graph(f"skos/pyarchinit-{w['concept'].split('/')[0]}.ttl")
    c = URIRef(BASE + w["concept"])
    assert (c, OWL.deprecated, Literal(True)) in g
    assert not list(g.objects(c, SKOS.topConceptOf))
    assert {o.language: str(o) for o in g.objects(c, SKOS.prefLabel)} == w["labels"]
    target = w.get("replaced_by")
    assert [str(o) for o in g.objects(c, DCTERMS.isReplacedBy)] == ([BASE + target] if target else [])
    if target:
        other = graph(f"skos/pyarchinit-{target.split('/')[0]}.ttl")
        assert (URIRef(BASE + target), RDF.type, SKOS.Concept) in other
        assert (URIRef(BASE + target), OWL.deprecated, Literal(True)) not in other


def test_every_deprecated_concept_is_in_the_register():
    found = {str(c)[len(BASE):] for p in {s["resolve"]["path"] for s in CARDS.values()}
             for c in graph(p).subjects(OWL.deprecated, Literal(True)) if (c, RDF.type, SKOS.Concept) in graph(p)}
    assert found == {w["concept"] for w in WITHDRAWN}


def test_a_list_with_no_concept_in_use_is_deprecated():
    for s in CARDS.values():
        g = graph(s["resolve"]["path"])
        used = list(g.subjects(SKOS.topConceptOf, URIRef(s["uri"])))
        assert (s["lifecycle"] == "deprecated") == (not used), s["id"]


def test_the_survey_unit_sheet_is_there():
    assert {f"pyarchinit-ut-12.{n}" for n in range(1, 8)} <= set(CARDS)
