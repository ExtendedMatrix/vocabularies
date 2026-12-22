# pyArchInit thesaurus → SKOS — rapporto (5.21.0-alpha)

Generato da `tools/pyarchinit_thesaurus_to_skos.py`. Dice che cosa è entrato, che cosa è rimasto fuori e quali voci lo strumento non ha potuto collegare fra le lingue, invece di inventare.

## In numeri

- liste di base portate in SKOS: 93, in 12 moduli
- concetti: 831; collegati in più lingue dalla sigla: 88
- concetti con l'inglese e senza l'italiano: 29
- sigle ambigue (la stessa sigla, nella stessa lista e lingua, per voci diverse): 48
- descrizioni condivise da più voci di una lista, portate sulla lista e non sulle voci: 23
- righe doppie scartate (stessa lista, sigla, lingua e termine): 161
- voci «[Sincronizzato da …» da altri tesauri: 0

## Liste rimaste fuori

- Pottery 11.10: valore sì/no, non un termine
- Pottery 11.11: valore sì/no, non un termine
- Pottery 11.13: valori del progetto (viaggiano con l'import)
- Pottery 11.9: valore sì/no, non un termine
- fauna_table 13.14: lista «da definire nel thesaurus del progetto» nel dizionario dei campi
- fauna_table 13.15: lista «da definire nel thesaurus del progetto» nel dizionario dei campi
- fauna_table 13.16: lista «da definire nel thesaurus del progetto» nel dizionario dei campi
- individui_table 8.6: valori del progetto (viaggiano con l'import)
- individui_table 801.801: valore sì/no, non un termine
- inventario_materiali_table 3.11: valori del progetto (viaggiano con l'import)
- inventario_materiali_table 3.13: valori del progetto (viaggiano con l'import)
- inventario_materiali_table 3.14: nomi di persone (anagrafica del progetto)
- inventario_materiali_table 301.301: valore sì/no, non un termine
- site_table 1.2: luoghi e enti amministrativi (un gazetteer o un'autorità, non termini della scheda)
- site_table 1.3: luoghi e enti amministrativi (un gazetteer o un'autorità, non termini della scheda)
- site_table 1.4: luoghi e enti amministrativi (un gazetteer o un'autorità, non termini della scheda)
- tma_materiali_archeologici 10.15: valori del progetto (viaggiano con l'import)
- tma_materiali_archeologici 10.3: valori del progetto (viaggiano con l'import)
- tma_materiali_archeologici 10.7: valori del progetto (viaggiano con l'import)
- tomba_table 7.8: valori del progetto (viaggiano con l'import)
- tomba_table 701.701: valore sì/no, non un termine
- tomba_table 702.702: valore sì/no, non un termine
- us_table 2.1: valori del progetto (viaggiano con l'import)
- us_table 2.16: nomi di persone (anagrafica del progetto)
- us_table 2.17: nomi di persone (anagrafica del progetto)
- us_table 2.18: nomi di persone (anagrafica del progetto)
- us_table 2.2: luoghi e enti amministrativi (un gazetteer o un'autorità, non termini della scheda)
- us_table 203.203: valore sì/no, non un termine

## Sigle ambigue: un concetto per voce, lingue non collegate

La sigla da sola non dice quale voce italiana corrisponde a quale voce inglese; ogni voce è un concetto a sé, nella sua lingua. Per collegarle serve pyArchInit.

- campioni_table 4.1 sigla 'OSS': it: Osso animale | Osso umano
- documentazione_table 9.2 sigla 'FOT': it: Fotogrammetria | Fotogrammetria da drone
- individui_table 8.1 sigla 'RUO': it: Ruotato a destra | Ruotato a sinistra
- individui_table 8.1 sigla 'REC': it: Reclinato in avanti | Reclinato all'indietro
- individui_table 8.2 sigla 'DEC': it: Decubito laterale destro | Decubito laterale sinistro
- individui_table 8.4 sigla 'FLE': it: Flessi sul bacino | Flessi sul torace
- individui_table 8.4 sigla 'INC': it: Incrociati sul bacino | Incrociati sul torace
- individui_table 8.5 sigla 'DIS': it: Distesi e paralleli | Distesi e incrociati
- individui_table 8.5 sigla 'FLE': it: Flessi a destra | Flessi a sinistra
- inventario_materiali_table 3.7 sigla 'VER': it: Vernice nera | Vernice rossa
- inventario_materiali_table 3.8 sigla 'SUP': it: Superficie interna | Superficie esterna
- inventario_materiali_table 3.8 sigla 'PAR': it: Parete interna | Parete esterna
- inventario_materiali_table 3.9 sigla 'NUM': it: Numero di frammenti | Numero di esemplari | Numero minimo di individui
- inventario_lapidei_table 5.2 sigla 'MAR': it: Marmo bianco | Marmo colorato
- struttura_table 6.3 sigla 'SA': it: Struttura abitativa | Struttura Agricola
- struttura_table 6.6 sigla 'CL': it: Canale libatorio | Cassa laterizia
- struttura_table 6.9 sigla 'ARC': it: Arco | Architrave
- struttura_table 6.11 sigla 'NOR': it: Nord | Nord-est | Nord-ovest
- struttura_table 6.11 sigla 'SUD': it: Sud | Sud-est | Sud-ovest
- struttura_table 6.11 sigla 'EST': it: Est | Esterno
- struttura_table 6.12 sigla 'PIE': it: Pietra sbozzata | Pietra squadrata
- struttura_table 6.12 sigla 'MAL': it: Malta di calce | Malta di terra
- struttura_table 6.15 sigla 'RET': it: Rettilineo | Rettangolare
- tma_materiali_archeologici 10.1 sigla 'DEP': it: Deposito di scavo | Deposito universitario
- tma_materiali_archeologici 10.1 sigla 'MAG': it: Magazzino comunale | Magazzino della soprintendenza
- tma_materiali_archeologici 10.4 sigla 'ETÀ': it: Età del Bronzo | Età del Ferro | Età etrusca | Età romana | Età moderna | Età contemporanea
- tma_materiali_archeologici 10.5 sigla 'SCA': it: Scavo archeologico | Scavo d'emergenza
- tma_materiali_archeologici 10.9 sigla 'FOT': it: Fotografia digitale | Fotografia di dettaglio | Fotografia d'insieme | Fotopiano | Fotografia di cantiere
- tma_materiali_ripetibili 10.11 sigla 'CER': it: Ceramica fine | Ceramica grezza | Ceramica da fuoco | Ceramica invetriata
- tma_materiali_ripetibili 10.13 sigla 'FRA': it: Frammento di parete | Frammento di orlo | Frammento di fondo | Frammento di ansa | Frammento di tegola | Frammento di coppo
- tomba_table 7.3 sigla 'LAS': it: Lastra | Lastre litiche
- us_table 2.3 sigla 'SSC': it: Strato di sabbia concotta | Strato di sabbia e carbone | Strato di sabbia e calce
- us_table 2.3 sigla 'ACF': it: Riempimento argilloso di colore scuro con carboni, frammenti ceramici e frammenti laterizi | Strato argilloso di colore scuro con carboni, frammenti ceramici e frammenti laterizi
- us_table 2.3 sigla 'Stp': it: Strato di pietrisco | Strato di pietra | Strato di porfido | Strato di terra e pietre
- us_table 2.3 sigla 'Stm': it: Strato di macerie | Strato di malta | Strato di terra e malta
- us_table 2.3 sigla 'Sta': it: Strato di argilla | Strato di asfalto
- us_table 2.3 sigla 'Spc': it: Strato di pietre e ciottoli | Strato di pietre e frammenti ceramici
- us_table 2.3 sigla 'Stl': it: Strato di terra e laterizi | Strato di laterizi
- us_table 2.3 sigla 'Stc': it: Strato di terra e carbone | Strato di ciottoli | Strato di carbone | Strato di cenere | Strato di terreno concottato
- us_table 2.3 sigla 'reo': it: Reperto in osso | Reperto osteologico
- us_table 2.13 sigla 'Cma': it: Malta | Malacofauna
- us_table 2.14 sigla 'LEG': it: Frammenti di legno | Legno
- us_table 2.14 sigla 'CAR': it: Grumi di carbone | Carboni
- us_table 2.15 sigla 'Cer': it: Frammenti ceramici | Ceramica
- us_table 2.15 sigla 'Lat': it: Frammenti laterizi | Laterizi
- us_table 2.15 sigla 'INT': it: Frammenti di intonaco | Intonaco
- us_table 2.15 sigla 'mal': it: Grumi di malta | Malta
- us_table 201.201 sigla 'Ros': it: Rosso | Rosato

## Nomi di lista ricavati dai valori (da confermare)

- individui_table 8.1 «Orientamento del cranio»
- individui_table 8.2 «Posizione del corpo»
- individui_table 8.3 «Orientamento»
- individui_table 8.4 «Posizione degli arti superiori»
- individui_table 8.5 «Posizione degli arti inferiori»
