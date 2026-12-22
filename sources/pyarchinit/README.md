# The pyArchInit thesaurus in SKOS

The base lists of the [pyArchInit](https://github.com/pyarchinit) thesaurus
(table `pyarchinit_thesaurus_sigle`), by Enzo Cocca and the pyArchInit
contributors, brought into SKOS by Extended Matrix so that a value written in a
pyArchInit sheet can be tied to a concept with a stable IRI: the import into
Extended Matrix keeps the word the sheet wrote and adds the concept, the export
back to pyArchInit writes the term in the language of the receiving database.

**Licence.** GPL-2.0-or-later, as pyArchInit; see `LICENSING.md`. The modules
are `origin: external`: the terms are pyArchInit's and are not changed, not
translated, not completed. A language pyArchInit does not have stays empty.

**How they are made.** `tools/pyarchinit_thesaurus_to_skos.py` reads a
pyArchInit database (read-only) and writes `skos/pyarchinit-<sheet>.ttl` (one
module per recording sheet, one `skos:ConceptScheme` per list), one card per
list in `schemes/`, the proposed alignments to the `em-us-*` modules in
`alignments/pyarchinit-us.yaml`, and `REPORT.md` here. At every new version of
the plugin it is run again and the pull request carries only the differences:

    python3 tools/pyarchinit_thesaurus_to_skos.py PATH/pyarchinit_db.sqlite
    python3 tools/pyarchinit_thesaurus_to_skos.py --check PATH/pyarchinit_db.sqlite

**IRI.** `https://w3id.org/extendedmatrix/vocab/pyarchinit/<sheet>/<list>/<sigla>`,
with the sigla in lower case and without accents. It does not depend on the
language nor on `id_thesaurus_sigle`, which changes from one database to
another.

**How the languages are joined.** Inside a list, the sigla joins the Italian,
English and German entries of the same term. Where one sigla names two
different terms in the same language, nobody can say which Italian term an
English one translates: each term becomes a concept of its own, in its own
language (IRI `<sigla>-<term>`), and the case is listed in `REPORT.md`. Only
pyArchInit can join them.

**What stays out.** The values each project adds (areas, sectors, people,
places, years), the lists marked «da definire nel thesaurus del progetto», the
yes/no lists, the site-management lists. Project lists travel with the import
of each project, as a file beside the mapping; pyArchInit keeps accepting terms
that are not in the vocabulary.
