#!/usr/bin/env python3
"""pyArchInit thesaurus -> SKOS modules of ExtendedMatrix/vocabularies.

Reads the table `pyarchinit_thesaurus_sigle` of a pyArchInit database (SQLite,
opened read-only; or PostgreSQL with --dsn) and writes, for the BASE lists only:

  skos/pyarchinit-<scheda>.ttl          one module per recording sheet,
                                        one skos:ConceptScheme per list
  schemes/pyarchinit-<scheda>-<code>.yaml one card per list (origin: external)
  alignments/pyarchinit-us.yaml         proposed matches to the em-us-* modules
  sources/pyarchinit/REPORT.md          what was taken, what was left out, and
                                        every entry that could not be joined
  sources/pyarchinit/withdrawn.yaml     the concepts pyArchInit no longer has

Rules (E.D., 22 Dec 2026; method of _cc-runs/enzo/pyarchinit-thesaurus-in-skos):

* the terms are pyArchInit's, GPL-2.0-or-later, attributed to Enzo Cocca and
  the pyArchInit contributors; nothing is translated, a language pyArchInit
  does not have stays empty;
* a concept is a list (nome_tabella + tipologia_sigla) + a sigla. The sigla is
  compared case-insensitively and without accents (Nat = NAT). It joins the
  languages ONLY when, inside its list, it names one term per language: where
  the same sigla names two different terms in one language (Stp = four strata
  in the example database), nobody can say which Italian term an English one
  translates, so each term becomes a concept of its own, in its language only,
  and the case goes into the report;
* the IRI does not depend on the language and not on id_thesaurus_sigle:
  <namespace><sigla> normalised; an ambiguous sigla gets <sigla>-<term>;
* `descrizione` becomes skos:definition of the concept when it is the
  concept's own; when it is the same for every entry of a list in a language,
  it describes the list and goes on the scheme;
* a published IRI never disappears: a concept that is in skos/ and no longer in
  the database is added to withdrawn.yaml and stays in its module with
  owl:deprecated true; `replaced_by` there is written by a person and becomes
  dct:isReplacedBy. A list with no entry left stays too, deprecated;
* every language but the Italian is in unverified_languages until a native
  speaker has read it (VERIFIED);
* project lists (areas, sectors, people, places, years), yes/no lists and
  lists marked «da definire nel thesaurus del progetto» stay out: they travel
  with the import of each project.

Usage (from the root of the vocabularies checkout):

    python3 tools/pyarchinit_thesaurus_to_skos.py PATH/pyarchinit_db.sqlite
    python3 tools/pyarchinit_thesaurus_to_skos.py --check PATH/pyarchinit_db.sqlite

Licence of this tool: EUPL-1.2 (tools/). Licence of what it writes: GPL-2.0-or-later.
"""
from __future__ import annotations

import argparse
import collections
import re
import sqlite3
import sys
import unicodedata
from pathlib import Path

import yaml
from rdflib import Graph, Literal, Namespace, URIRef
from rdflib.namespace import DCTERMS, OWL, RDF, SKOS

REPO = Path(__file__).resolve().parents[1]
BASE = "https://w3id.org/extendedmatrix/vocab/pyarchinit/"
LICENSE_ID = "GPL-2.0-or-later"
LICENSE_URI = URIRef("https://spdx.org/licenses/GPL-2.0-or-later.html")
WITHDRAWN = "sources/pyarchinit/withdrawn.yaml"
# the languages whose labels a native speaker has verified
VERIFIED = {"it"}
ATTRIBUTION = ("pyArchInit — thesaurus delle liste di base (tabella pyarchinit_thesaurus_sigle), "
               "di Enzo Cocca e dei contributori di pyArchInit, GPL-2.0-or-later. Portato in SKOS "
               "da Extended Matrix (CNR-ISPC, StratiGraph WP3) con tools/pyarchinit_thesaurus_to_skos.py: "
               "termini, sigle e descrizioni come pyArchInit li scrive, nessuna traduzione aggiunta.")

# nome_tabella -> (module slug, label of the sheet)
SHEETS = {
    "us_table": ("us", "Scheda US/USM"),
    "Pottery": ("pottery", "Scheda Ceramica (Pottery)"),
    "struttura_table": ("struttura", "Scheda Struttura"),
    "site_table": ("sito", "Scheda Sito"),
    "inventario_materiali_table": ("inventario-materiali", "Scheda Inventario Materiali"),
    "fauna_table": ("fauna", "Scheda Fauna"),
    "tma_materiali_archeologici": ("tma", "Scheda TMA"),
    "tma_materiali_ripetibili": ("tma", "Scheda TMA"),
    "tomba_table": ("tomba", "Scheda Tomba"),
    "individui_table": ("individui", "Scheda Individui"),
    "inventario_lapidei_table": ("lapidei", "Scheda Inventario Lapidei"),
    "documentazione_table": ("documentazione", "Scheda Documentazione"),
    "campioni_table": ("campioni", "Scheda Campioni"),
    "ut_table": ("ut", "Scheda UT"),
}

# list names, from the field dictionary of pyArchInit (00_indice_schede and the
# per-sheet files of pyarchinit_dizionario_campi_v2, «Collegato a thesaurus»)
NAMES = {
    ("us_table", "2.3"): "Definizione stratigrafica", ("us_table", "2.4"): "Definizione interpretata",
    ("us_table", "2.6"): "Consistenza legante USM", ("us_table", "2.7"): "Consistenza/texture",
    ("us_table", "2.8"): "Metodo di scavo", ("us_table", "2.9"): "Formazione",
    ("us_table", "2.10"): "Modo formazione", ("us_table", "2.11"): "Consistenza",
    ("us_table", "2.12"): "Stato di conservazione", ("us_table", "2.13"): "Campioni",
    ("us_table", "2.14"): "Componenti organici", ("us_table", "2.15"): "Componenti inorganici",
    ("us_table", "2.19"): "Tipo documentazione", ("us_table", "201.201"): "Colore",
    ("us_table", "202.202"): "Inclusi",
    ("Pottery", "11.1"): "Impasto", ("Pottery", "11.2"): "Percentuale", ("Pottery", "11.3"): "Materiale",
    ("Pottery", "11.4"): "Forma", ("Pottery", "11.5"): "Forma specifica (parte)",
    ("Pottery", "11.6"): "Tipo ceramica", ("Pottery", "11.7"): "Colore Munsell",
    ("Pottery", "11.8"): "Trattamento superficie", ("Pottery", "11.12"): "Forma specifica",
    ("Pottery", "11.14"): "Tipo decorazione", ("Pottery", "11.15"): "Motivo decorazione",
    ("Pottery", "11.16"): "Posizione decorazione",
    ("struttura_table", "6.1"): "Sigla struttura", ("struttura_table", "6.2"): "Categoria",
    ("struttura_table", "6.3"): "Tipologia", ("struttura_table", "6.4"): "Definizione",
    ("struttura_table", "6.5"): "Materiali impiegati", ("struttura_table", "6.6"): "Tipologia elemento strutturale",
    ("struttura_table", "6.7"): "Tipo misura", ("struttura_table", "6.8"): "Unità di misura",
    ("struttura_table", "6.9"): "Elementi architettonici", ("struttura_table", "6.10"): "Fattori agenti",
    ("struttura_table", "6.11"): "Prospetto ingresso", ("struttura_table", "6.12"): "Elementi costitutivi",
    ("struttura_table", "6.13"): "Manufatti", ("struttura_table", "6.14"): "Definizione fasi funzionali",
    ("struttura_table", "6.15"): "Sviluppo planimetrico",
    ("site_table", "1.1"): "Definizione sito",
    ("inventario_materiali_table", "3.1"): "Tipo reperto", ("inventario_materiali_table", "3.2"): "Classe materiale",
    ("inventario_materiali_table", "3.3"): "Definizione reperto",
    ("inventario_materiali_table", "3.4"): "Elemento rinvenuto",
    ("inventario_materiali_table", "3.5"): "Tipo di misura",
    ("inventario_materiali_table", "3.6"): "Misurazioni - Unità di misura",
    ("inventario_materiali_table", "3.7"): "Tipo tecnologia", ("inventario_materiali_table", "3.8"): "Posizione",
    ("inventario_materiali_table", "3.9"): "Tipo quantità",
    ("inventario_materiali_table", "3.10"): "Tecnologie - Unità di misura",
    ("fauna_table", "13.1"): "Contesto", ("fauna_table", "13.2"): "Metodologia recupero",
    ("fauna_table", "13.3"): "Tipologia accumulo", ("fauna_table", "13.4"): "Deposizione",
    ("fauna_table", "13.5"): "Stato frammentazione", ("fauna_table", "13.6"): "Stato conservazione",
    ("fauna_table", "13.7"): "Affidabilità stratigrafica", ("fauna_table", "13.8"): "Tracce combustione",
    ("fauna_table", "13.9"): "Tipo combustione", ("fauna_table", "13.10"): "Connessione anatomica",
    ("fauna_table", "13.11"): "Specie", ("fauna_table", "13.12"): "Parti scheletriche (PSI)",
    ("fauna_table", "13.13"): "Elemento anatomico",
    ("tma_materiali_archeologici", "10.1"): "Denominazione collocazione",
    ("tma_materiali_archeologici", "10.2"): "Tipologia collocazione",
    ("tma_materiali_archeologici", "10.4"): "Fascia cronologica",
    ("tma_materiali_archeologici", "10.5"): "Denominazione scavo",
    ("tma_materiali_archeologici", "10.6"): "Tipologia acquisizione",
    ("tma_materiali_archeologici", "10.8"): "Tipo fotografia", ("tma_materiali_archeologici", "10.9"): "Tipo disegno",
    ("tma_materiali_ripetibili", "10.10"): "Categoria", ("tma_materiali_ripetibili", "10.11"): "Classe",
    ("tma_materiali_ripetibili", "10.12"): "Precisazione tipologica",
    ("tma_materiali_ripetibili", "10.13"): "Definizione",
    ("tomba_table", "7.1"): "Tipo rituale", ("tomba_table", "7.2"): "Stato di conservazione",
    ("tomba_table", "7.3"): "Tipo copertura", ("tomba_table", "7.4"): "Tipo tomba",
    ("tomba_table", "7.6"): "Tipo deposizione", ("tomba_table", "7.7"): "Tipo sepoltura",
    ("individui_table", "8.1"): "Orientamento del cranio", ("individui_table", "8.2"): "Posizione del corpo",
    ("individui_table", "8.3"): "Orientamento", ("individui_table", "8.4"): "Posizione degli arti superiori",
    ("individui_table", "8.5"): "Posizione degli arti inferiori",
    ("inventario_lapidei_table", "5.1"): "Tipologia", ("inventario_lapidei_table", "5.2"): "Materiale",
    ("inventario_lapidei_table", "5.3"): "Oggetto",
    ("documentazione_table", "9.1"): "Tipo documentazione", ("documentazione_table", "9.2"): "Sorgente",
    ("campioni_table", "4.1"): "Tipo campione",
    ("ut_table", "12.1"): "Tipo ricognizione", ("ut_table", "12.2"): "Copertura vegetazione",
    ("ut_table", "12.3"): "Metodo GPS", ("ut_table", "12.4"): "Condizione superficie",
    ("ut_table", "12.5"): "Accessibilità", ("ut_table", "12.6"): "Condizioni meteo",
    ("ut_table", "12.7"): "Definizione UT",
}
# names not in the field dictionary: read from the values, to be confirmed by pyArchInit
NAMES_INFERRED = {("individui_table", c) for c in ("8.1", "8.2", "8.3", "8.4", "8.5")}

# lists that stay out, and why (they travel with the import of each project)
PROJECT = "valori del progetto (viaggiano con l'import)"
PEOPLE = "nomi di persone (anagrafica del progetto)"
PLACES = "luoghi e enti amministrativi (un gazetteer o un'autorità, non termini della scheda)"
YESNO = "valore sì/no, non un termine"
TBD = "lista «da definire nel thesaurus del progetto» nel dizionario dei campi"
EXCLUDE = {
    ("us_table", "2.1"): PROJECT, ("us_table", "2.43"): PROJECT,
    ("us_table", "2.16"): PEOPLE, ("us_table", "2.17"): PEOPLE, ("us_table", "2.18"): PEOPLE,
    ("us_table", "2.2"): PLACES, ("us_table", "203.203"): YESNO,
    ("site_table", "1.2"): PLACES, ("site_table", "1.3"): PLACES, ("site_table", "1.4"): PLACES,
    ("Pottery", "11.13"): PROJECT, ("Pottery", "11.9"): YESNO, ("Pottery", "11.10"): YESNO,
    ("Pottery", "11.11"): YESNO,
    ("inventario_materiali_table", "3.11"): PROJECT, ("inventario_materiali_table", "3.13"): PROJECT,
    ("inventario_materiali_table", "3.14"): PEOPLE, ("inventario_materiali_table", "301.301"): YESNO,
    ("tma_materiali_archeologici", "10.3"): PROJECT, ("tma_materiali_archeologici", "10.7"): PROJECT,
    ("tma_materiali_archeologici", "10.5"): PROJECT,
    ("tma_materiali_archeologici", "10.15"): PROJECT,
    ("tomba_table", "7.8"): PROJECT, ("tomba_table", "701.701"): YESNO, ("tomba_table", "702.702"): YESNO,
    ("individui_table", "8.6"): PROJECT, ("individui_table", "801.801"): YESNO,
    ("fauna_table", "13.14"): TBD, ("fauna_table", "13.15"): TBD, ("fauna_table", "13.16"): TBD,
}
SYNC_MARK = "[Sincronizzato da"

# the em-us-* modules born from these lists (alignments, proposed)
EM_TARGETS = {
    ("us_table", "2.3"): "em-us-definizione", ("us_table", "2.4"): "em-us-definizione",
    ("us_table", "2.11"): "em-us-consistenza", ("us_table", "2.12"): "em-us-stato-conservazione",
    ("us_table", "201.201"): "em-us-colore",
}


def slug(s: str) -> str:
    s = unicodedata.normalize("NFKD", s.strip().casefold())
    s = "".join(ch for ch in s if not unicodedata.combining(ch))
    return re.sub(r"[^a-z0-9]+", "-", s).strip("-")


def norm_term(s: str) -> str:
    return re.sub(r"\s+", " ", (s or "").strip()).casefold()


def read_rows(db: str | None, dsn: str | None):
    q = ("SELECT id_thesaurus_sigle, nome_tabella, sigla, sigla_estesa, descrizione, "
         "tipologia_sigla, lingua FROM pyarchinit_thesaurus_sigle ORDER BY id_thesaurus_sigle")
    if dsn:
        import psycopg  # optional
        with psycopg.connect(dsn) as c:
            return list(c.execute(q))
    c = sqlite3.connect(f"file:{Path(db).resolve()}?mode=ro&immutable=1", uri=True)
    try:
        return list(c.execute(q))
    finally:
        c.close()


def plugin_version(db: str | None) -> str:
    if db:
        for parent in Path(db).resolve().parents:
            m = parent / "metadata.txt"
            if m.is_file():
                for line in m.read_text(encoding="utf-8").splitlines():
                    if line.startswith("version="):
                        return line.split("=", 1)[1].strip()
    return "unknown"


def build(rows, version):
    report = collections.defaultdict(list)
    lists = collections.defaultdict(list)
    for r in rows:
        rid, table, sigla, term, desc, code, lang = r
        lang = re.split("[_-]", (lang or "").strip().lower())[0]  # some sheets write en_US
        sigla, term, desc = (sigla or "").strip(), (term or "").strip(), (desc or "").strip()
        key = (table, (code or "").strip())
        if table not in SHEETS:
            report["sheet"].append(f"{table} {code}: scheda non prevista")
            continue
        if key in EXCLUDE:
            report["excluded"].append(key)
            continue
        if SYNC_MARK in term or SYNC_MARK in desc:
            report["synced"].append(f"{table} {code} {sigla!r} {term!r}")
            continue
        if not term or not lang:
            report["empty"].append(f"id {rid}: {table} {code} {sigla!r} lingua {lang!r}")
            continue
        lists[key].append(dict(id=rid, sigla=sigla, term=term, desc=desc, lang=lang))

    modules = collections.defaultdict(list)  # sheet slug -> [scheme dict]
    stats = collections.Counter()
    for key in sorted(lists, key=lambda k: (SHEETS[k[0]][0], [int(x) for x in k[1].split(".")])):
        table, code = key
        entries = lists[key]
        # list-level description per language: the same text on every entry
        by_lang = collections.defaultdict(set)
        for e in entries:
            by_lang[e["lang"]].add(e["desc"])
        list_desc = {lg: next(iter(d)) for lg, d in by_lang.items()
                     if len(d) == 1 and next(iter(d)) and len({x["term"] for x in entries if x["lang"] == lg}) > 1}
        # a description shared by entries with different terms is about the list, not the entry
        terms_of_desc = collections.defaultdict(set)
        for e in entries:
            if e["desc"]:
                terms_of_desc[(e["lang"], e["desc"])].add(norm_term(e["term"]))
        shared = {k for k, v in terms_of_desc.items() if len(v) > 1}
        list_notes = sorted({k for k in shared if list_desc.get(k[0]) != k[1]})
        stats["shared_desc"] += len(shared)
        groups = collections.defaultdict(list)
        for e in entries:
            groups[slug(e["sigla"]) or slug(e["term"])].append(e)
        concepts = []
        for g, es in groups.items():
            terms = collections.defaultdict(dict)  # lang -> norm term -> first entry
            for e in es:
                terms[e["lang"]].setdefault(norm_term(e["term"]), e)
            dup = len(es) - sum(len(v) for v in terms.values())
            stats["duplicates"] += dup
            if all(len(v) == 1 for v in terms.values()):
                concepts.append((g, [next(iter(v.values())) for v in terms.values()]))
                if len(terms) > 1:
                    stats["joined"] += 1
            else:
                stats["ambiguous_sigla"] += 1
                report["ambiguous"].append(
                    f"{table} {code} sigla {es[0]['sigla']!r}: "
                    + "; ".join(f"{lg}: " + " | ".join(e["term"] for e in v.values()) for lg, v in sorted(terms.items())))
                for lg, v in terms.items():
                    for e in v.values():
                        concepts.append((f"{g}-{slug(e['term'])}" if g != slug(e["term"]) else g, [e]))
        # unique IRIs
        seen = collections.Counter()
        out = []
        for local, es in concepts:
            seen[local] += 1
            if seen[local] > 1:
                report["collision"].append(f"{table} {code} {local}: due concetti, il secondo con suffisso")
                local = f"{local}-{seen[local]}"
            langs = {e["lang"] for e in es}
            if "en" in langs and "it" not in langs:
                stats["en_without_it"] += 1
            notation = collections.Counter(e["sigla"] for e in es if e["sigla"]).most_common(1)
            out.append(dict(local=local, notation=notation[0][0] if notation else None,
                            labels={e["lang"]: e["term"] for e in es},
                            defs={e["lang"]: e["desc"] for e in es
                                  if e["desc"] and e["desc"] != list_desc.get(e["lang"])
                                  and (e["lang"], e["desc"]) not in shared
                                  and norm_term(e["desc"]).rstrip(".") != norm_term(e["term"])},
                            ids=sorted(e["id"] for e in es)))
        name = NAMES.get(key)
        if not name:
            name = f"lista {code}"
            report["unnamed"].append(f"{table} {code}")
        sheet, sheet_label = SHEETS[table]
        modules[sheet].append(dict(table=table, code=code, name=name, sheet_label=sheet_label,
                                   uri=f"{BASE}{sheet}/{code}/", concepts=sorted(out, key=lambda c: c["local"]),
                                   list_desc=list_desc, list_notes=list_notes, inferred=key in NAMES_INFERRED))
        stats["concepts"] += len(out)
        stats["lists"] += 1
    return modules, report, stats


def list_order(code):
    return [int(x) for x in code.split(".")]


def published():
    """The concepts of the modules as they are now in skos/, by path under BASE."""
    out = {}
    for f in sorted((REPO / "skos").glob("pyarchinit-*.ttl")):
        g = Graph().parse(f, format="turtle")
        for u in g.subjects(RDF.type, SKOS.Concept):
            scheme = g.value(u, SKOS.inScheme)
            table = str(g.value(scheme, DCTERMS.source)).split("), ", 1)[1].split(" ", 1)[0]
            notation, source = g.value(u, SKOS.notation), g.value(u, DCTERMS.source)
            row = {"concept": str(u)[len(BASE):], "table": table}
            if notation is not None:
                row["notation"] = str(notation)
            row["labels"] = {o.language: str(o) for o in sorted(g.objects(u, SKOS.prefLabel), key=lambda o: o.language)}
            defs = {o.language: str(o) for o in sorted(g.objects(u, SKOS.definition), key=lambda o: o.language)}
            if defs:
                row["definitions"] = defs
            row["source"] = str(source)
            out[row["concept"]] = row
    return out


def withdraw(modules, version):
    """Keep every published concept the database no longer has. Returns the
    register (what goes back to withdrawn.yaml) and the ones added now."""
    f = REPO / WITHDRAWN
    register = {w["concept"]: w for w in
                ((yaml.safe_load(f.read_text(encoding="utf-8")) or {}).get("withdrawn") or [] if f.is_file() else [])}
    live = {m["uri"][len(BASE):] + c["local"] for ms in modules.values() for m in ms for c in m["concepts"]}
    new = []
    for path, row in published().items():
        if path not in live and path not in register:
            register[path] = {**row, "withdrawn": version}
            new.append(path)
    register = {k: register[k] for k in sorted(
        register, key=lambda k: (k.split("/")[0], list_order(k.split("/")[1]), k)) if k not in live}
    for path, w in register.items():
        target = w.get("replaced_by")
        if target and target not in live:
            raise SystemExit(f"{WITHDRAWN}: {path} is replaced by {target}, which is not a concept in use")
        sheet, code, local = path.split("/")
        m = next((x for x in modules[sheet] if x["code"] == code), None)
        if m is None:
            m = dict(table=w["table"], code=code, name=NAMES[(w["table"], code)], sheet_label=SHEETS[w["table"]][1],
                     uri=f"{BASE}{sheet}/{code}/", concepts=[], list_desc={}, list_notes=[], inferred=False)
            modules[sheet].append(m)
            modules[sheet].sort(key=lambda x: list_order(x["code"]))
        m.setdefault("withdrawn", []).append(dict(w, local=local))
    return list(register.values()), new


def source_text(m, version):
    return (f"pyArchInit {version}, thesaurus (pyarchinit_thesaurus_sigle), {m['table']} "
            f"{m['code']} «{m['name']}», database d'esempio resources/dbfiles/pyarchinit_db.sqlite")


def module_text(sheet, schemes, version) -> str:
    g = Graph()
    g.bind("skos", SKOS); g.bind("dct", DCTERMS); g.bind("owl", OWL)
    for m in schemes:
        s = URIRef(m["uri"])
        g.bind(f"p{m['code'].replace('.', '_')}", Namespace(m["uri"]))
        g.add((s, RDF.type, SKOS.ConceptScheme))
        g.add((s, SKOS.prefLabel, Literal(f"pyArchInit — {m['sheet_label']}, {m['code']} {m['name']}", lang="it")))
        g.add((s, DCTERMS.license, LICENSE_URI))
        g.add((s, DCTERMS.creator, Literal("Enzo Cocca e i contributori di pyArchInit")))
        g.add((s, DCTERMS.source, Literal(source_text(m, version))))
        g.add((s, OWL.versionInfo, Literal(version)))
        for lg, d in m["list_desc"].items():
            g.add((s, SKOS.definition, Literal(d, lang=lg)))
        for lg, d in m["list_notes"]:
            g.add((s, SKOS.scopeNote, Literal(d, lang=lg)))
        for c in m["concepts"]:
            u = URIRef(m["uri"] + c["local"])
            g.add((u, RDF.type, SKOS.Concept))
            g.add((u, SKOS.inScheme, s))
            g.add((u, SKOS.topConceptOf, s))
            g.add((s, SKOS.hasTopConcept, u))
            if c["notation"]:
                g.add((u, SKOS.notation, Literal(c["notation"])))
            for lg, t in sorted(c["labels"].items()):
                g.add((u, SKOS.prefLabel, Literal(t, lang=lg)))
            for lg, d in sorted(c["defs"].items()):
                g.add((u, SKOS.definition, Literal(d, lang=lg)))
            g.add((u, DCTERMS.source, Literal(source_text(m, version))))
        if not m["concepts"]:
            g.add((s, OWL.deprecated, Literal(True)))
        for w in m.get("withdrawn", ()):
            u = URIRef(m["uri"] + w["local"])
            g.add((u, RDF.type, SKOS.Concept))
            g.add((u, SKOS.inScheme, s))
            g.add((u, OWL.deprecated, Literal(True)))
            if w.get("replaced_by"):
                g.add((u, DCTERMS.isReplacedBy, URIRef(BASE + w["replaced_by"])))
            if w.get("notation"):
                g.add((u, SKOS.notation, Literal(w["notation"])))
            for lg, t in w["labels"].items():
                g.add((u, SKOS.prefLabel, Literal(t, lang=lg)))
            for lg, d in (w.get("definitions") or {}).items():
                g.add((u, SKOS.definition, Literal(d, lang=lg)))
            g.add((u, DCTERMS.source, Literal(w["source"])))
    head = (f"# pyArchInit — {schemes[0]['sheet_label']}: le liste di base del thesaurus in SKOS.\n"
            f"# GENERATO da tools/pyarchinit_thesaurus_to_skos.py (pyArchInit {version}); non modificare a mano:\n"
            f"# si rigenera dal database di pyArchInit.\n"
            f"# Termini: pyArchInit, di Enzo Cocca e dei contributori, licenza {LICENSE_ID} (vedi LICENSING.md).\n"
            f"# Origin: external. I termini sono come pyArchInit li scrive; nessuna traduzione aggiunta.\n\n")
    return head + g.serialize(format="turtle")


def card(sheet, m, version):
    note = ("Lista di base del thesaurus di pyArchInit, in SKOS. Un concetto = lista + sigla; la sigla lega "
            "le lingue solo quando nella lista nomina una voce per lingua (vedi sources/pyarchinit/REPORT.md). "
            "Le voci aggiunte dai progetti restano fuori: viaggiano con l'import del progetto, e pyArchInit "
            "accetta comunque termini fuori vocabolario.")
    if m["inferred"]:
        note += " Il nome della lista è ricavato dai valori: da confermare con pyArchInit."
    if not m["concepts"]:
        note += " Lista ritirata: contiene valori del progetto; gli indirizzi pubblicati restano, deprecati."
    langs = {lg for c in m["concepts"] + m.get("withdrawn", []) for lg in c["labels"]} - VERIFIED
    return {"scheme": {
        "id": f"pyarchinit-{sheet}-{m['code']}",
        "authority": "pyArchInit",
        "origin": "external",
        "version": version,
        "lifecycle": "proposed" if m["concepts"] else "deprecated",
        "curators": ["@zalmoxes-laran", "@enzococca"],
        "labels": {"it": f"pyArchInit — {m['sheet_label']}, {m['code']} {m['name']}",
                   "en": f"pyArchInit — {m['sheet_label']}, list {m['code']} «{m['name']}»"},
        "status": "resolvable",
        "uri": m["uri"],
        "license": LICENSE_ID,
        "attribution": ATTRIBUTION,
        **({"unverified_languages": sorted(langs)} if langs else {}),
        "resolve": {"kind": "skos_file", "path": f"skos/pyarchinit-{sheet}.ttl"},
        "pyarchinit": {"nome_tabella": m["table"], "tipologia_sigla": m["code"]},
        "note": note,
    }}


def em_index():
    idx = {}
    for sid in set(EM_TARGETS.values()):
        c = yaml.safe_load((REPO / "schemes" / f"{sid}.yaml").read_text(encoding="utf-8"))["scheme"]
        g = Graph().parse(REPO / c["resolve"]["path"], format="turtle")
        for con in set(g.subjects(SKOS.inScheme, URIRef(c["uri"]))):
            for p in (SKOS.prefLabel, SKOS.altLabel):
                for lab in g.objects(con, p):
                    if lab.language == "it":
                        idx.setdefault((sid, norm_term(str(lab))), str(con))
    return idx


def alignments(modules):
    idx = em_index()
    rows = []
    for m in modules.get("us", []):
        tgt = EM_TARGETS.get((m["table"], m["code"]))
        if not tgt:
            continue
        for c in m["concepts"]:
            it = c["labels"].get("it")
            hit = it and idx.get((tgt, norm_term(it)))
            if hit:
                rows.append({"source": {"scheme": f"pyarchinit-us-{m['code']}", "concept": m["uri"] + c["local"]},
                             "match": "exactMatch",
                             "target": {"scheme": tgt, "concept": hit},
                             "status": "proposed",
                             "note": f"il concetto EM è nato da questa voce di pyArchInit ({m['code']} «{m['name']}»)"})
    return rows


def report_text(modules, report, stats, version, register) -> str:
    L = [f"# pyArchInit thesaurus → SKOS — rapporto ({version})", "",
         "Generato da `tools/pyarchinit_thesaurus_to_skos.py`. Dice che cosa è entrato, che cosa è rimasto fuori "
         "e quali voci lo strumento non ha potuto collegare fra le lingue, invece di inventare.", "",
         "## In numeri", "",
         f"- liste di base portate in SKOS: {stats['lists']}, in {len(modules)} moduli",
         f"- concetti in uso: {stats['concepts']}; collegati in più lingue dalla sigla: {stats['joined']}",
         f"- concetti ritirati, che restano nei file come deprecati: {len(register)}, "
         f"di cui {sum(1 for w in register if w.get('replaced_by'))} con il rimando a quello che li sostituisce",
         f"- concetti con l'inglese e senza l'italiano: {stats['en_without_it']}",
         f"- sigle ambigue (la stessa sigla, nella stessa lista e lingua, per voci diverse): {stats['ambiguous_sigla']}",
         f"- descrizioni condivise da più voci di una lista, portate sulla lista e non sulle voci: {stats['shared_desc']}",
         f"- righe doppie scartate (stessa lista, sigla, lingua e termine): {stats['duplicates']}",
         f"- voci «{SYNC_MARK} …» da altri tesauri: {len(report['synced'])}", "",
         "## Liste rimaste fuori", ""]
    seen = sorted(set(report["excluded"]))
    for t, c in seen:
        L.append(f"- {t} {c}: {EXCLUDE[(t, c)]}")
    L += ["", "## Sigle ambigue: un concetto per voce, lingue non collegate", "",
          "La sigla da sola non dice quale voce italiana corrisponde a quale voce inglese; "
          "ogni voce è un concetto a sé, nella sua lingua. Per collegarle serve pyArchInit.", ""]
    L += [f"- {x}" for x in report["ambiguous"]] or ["- nessuna"]
    L += ["", "## Voci ritirate", "",
          f"pyArchInit non le ha più; l'indirizzo resta, con `owl:deprecated true`. L'elenco è in `{WITHDRAWN}`.", ""]
    for w in register:
        label = w["labels"].get("it") or next(iter(w["labels"].values()))
        L.append(f"- `{w['concept']}` «{label}» → " + (f"`{w['replaced_by']}`" if w.get("replaced_by") else "nessuna voce la sostituisce"))
    for k, title in (("collision", "Collisioni di IRI"), ("unnamed", "Liste senza nome nel dizionario"),
                     ("empty", "Righe senza termine o senza lingua"), ("synced", "Voci sincronizzate da altri tesauri"),
                     ("sheet", "Schede non previste")):
        if report[k]:
            L += ["", f"## {title}", ""] + [f"- {x}" for x in report[k]]
    inferred = [f"{m['table']} {m['code']} «{m['name']}»" for ms in modules.values() for m in ms if m["inferred"]]
    if inferred:
        L += ["", "## Nomi di lista ricavati dai valori (da confermare)", ""] + [f"- {x}" for x in inferred]
    return "\n".join(L) + "\n"


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("db", nargs="?", help="pyArchInit SQLite database (opened read-only)")
    ap.add_argument("--dsn", help="PostgreSQL connection string instead of SQLite")
    ap.add_argument("--plugin-version", help="pyArchInit version (default: metadata.txt next to the database)")
    ap.add_argument("--check", action="store_true", help="write nothing; exit 1 if the files would change")
    a = ap.parse_args(argv)
    if not a.db and not a.dsn:
        ap.error("give a database or --dsn")
    version = a.plugin_version or plugin_version(a.db)
    modules, report, stats = build(read_rows(a.db, a.dsn), version)
    register, withdrawn_now = withdraw(modules, version)

    outputs = {}
    for sheet, schemes in modules.items():
        outputs[f"skos/pyarchinit-{sheet}.ttl"] = module_text(sheet, schemes, version)
        for m in schemes:
            outputs[f"schemes/pyarchinit-{sheet}-{m['code']}.yaml"] = (
                "# GENERATO da tools/pyarchinit_thesaurus_to_skos.py — non modificare a mano.\n"
                + yaml.safe_dump(card(sheet, m, version), allow_unicode=True, sort_keys=False, width=100))
    al = alignments(modules)
    outputs["alignments/pyarchinit-us.yaml"] = (
        "# Allineamenti delle liste US di pyArchInit ai moduli em-us-* nati dai loro termini.\n"
        "# GENERATO da tools/pyarchinit_thesaurus_to_skos.py; tutti proposed finché una persona non li verifica.\n"
        + yaml.safe_dump({"alignments": al}, allow_unicode=True, sort_keys=False, width=100))
    outputs["sources/pyarchinit/REPORT.md"] = report_text(modules, report, stats, version, register)
    outputs[WITHDRAWN] = (
        "# Concetti pubblicati che pyArchInit non ha più: restano nei moduli con owl:deprecated true.\n"
        "# tools/pyarchinit_thesaurus_to_skos.py aggiunge le voci; `replaced_by` lo scrive una persona\n"
        "# (<scheda>/<lista>/<voce>) quando un'altra voce dice la stessa cosa.\n"
        + yaml.safe_dump({"withdrawn": register}, allow_unicode=True, sort_keys=False, width=100))

    changed = [k for k, v in outputs.items() if not (REPO / k).is_file() or (REPO / k).read_text(encoding="utf-8") != v]
    stale = [str(p.relative_to(REPO)) for d in ("skos", "schemes") for p in (REPO / d).glob("pyarchinit-*")
             if str(p.relative_to(REPO)) not in outputs]
    if a.check:
        for k in changed + stale:
            print("would change:", k)
        return 1 if changed or stale else 0
    for k, v in outputs.items():
        (REPO / k).parent.mkdir(parents=True, exist_ok=True)
        (REPO / k).write_text(v, encoding="utf-8")
    for k in stale:
        print("stale (remove by hand):", k)
    for k in withdrawn_now:
        print(f"withdrawn now, see replaced_by in {WITHDRAWN}:", k)
    print(f"pyArchInit {version}: {stats['lists']} liste, {stats['concepts']} concetti in uso, {len(register)} ritirati, "
          f"{len(modules)} moduli, {len(al)} allineamenti; {len(changed)} file scritti o cambiati")
    return 0


if __name__ == "__main__":
    sys.exit(main())
