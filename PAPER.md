---
title: "BosnianBench: javni benchmark za bosanski jezik sa eksplicitnim računom kontaminacije"
subtitle: "verzija 3.0 · tehnički izvještaj · 30. decembar 2026."
author: "GAMA / BH-Language-AI"
date: "2026-12-30"
lang: bs
---


> **Zenodo DOI:** [10.5281/zenodo.25799666](https://doi.org/10.5281/zenodo.25799666) · GitHub: https://github.com/gamai-io/bosnianbench

# Apstrakt

Predstavljamo **BosnianBench**, javni benchmark za bosanski jezik sa 2.704 itema u šest zadataka
i 250 dodatnih itema u zapečaćenom (privatnom) dijelu. Skup obuhvata poziv alata (300), klasifikaciju
namjere (500), ijekavizaciju (400), čitanje s razumijevanjem kao cloze (600), temu teksta (204) i
vraćanje dijakritika (700). Umjesto jednog prosjeka prijavljujemo **skor po zadatku**, 95 % interval
pouzdanosti (bootstrap), skor **iznad nivoa slučajnog** i overall ponderisan brojem itema. Opisujemo
konstrukciju bez plaćenih anotatora, 8-gramsko filtriranje kontaminacije protiv 1,0 GB našeg trening
korpusa (21 item izbačen) i šemu zapečaćenog dijela zasnovanu na kriptografskom commitmentu.
Objavljujemo iteme, skorer i protokol; svi brojevi u radu mogu se ponovo izračunati jednom komandom.

# 1. Uvod

Za bosanski jezik ne postoji javni benchmark sa fiksnim test setovima i provjerljivim skorovanjem.
Postojeći resursi su ili opšti (BERTić, YugoGPT, Serbian LLM eval) ili evaluiraju srodne jezike
zajedno, bez bosanskih specifičnosti kao što su ijekavica i dijakritika. Posljedica je da se modeli
za bosanski ocjenjuju na engleskim zadacima, gdje mali modeli postižu nivo slučajnog pogađanja —
što ne govori ništa o njihovoj upotrebljivosti na bosanskom.

BosnianBench je pokušaj da se to popravi uz tri ograničenja: (1) nema plaćenih anotatora, (2) sve
mora biti javno i provjerljivo, (3) skup mora biti mali dovoljno da ga pojedinac održava, a dovoljno
velik da razlike imaju statističko značenje.

# 2. Zadaci i podaci

| zadatak | n | tip | izvor | nivo slučajnog |
|---|---|---|---|---|
| `tool_call` | 300 | sintetički | 24 alata, šabloni | 0 % |
| `classification` | 500 | sintetički | 4 klase namjere | 25 % |
| `ijekavica` | 400 | prirodni | javni PDF-ovi Suda BiH | 0 % |
| `reading` | 600 | prirodni | cloze iz istih dokumenata | 0 % |
| `topic_sib200` | 204 | preuzeto | Davlan/sib200 `bos_Latn` | 14,3 % |
| `diacritics` | 700 | prirodni | naš korpus, bez dijakritika | 0 % |

Svaki item je jedan JSON red: `id`, `task`, `prompt`, `gold`, opciono `must`/`trap` (ijekavica) i
`source`. Format predaje je `{"id": ..., "prediction": ...}`.

**Zašto ovi zadaci.** Poziv alata i klasifikacija mjere ono što se od malih modela stvarno traži u
produkciji (routing i funkcijski poziv). Ijekavica i dijakritika su bosanske specifičnosti koje
engleski benchmark ne vidi. Cloze i tema mjere razumijevanje teksta. Nijedan zadatak ne zahtijeva
ljudsku anotaciju: gold se izvodi deterministički iz izvornog teksta.

# 3. Konstrukcija

**Ijekavica.** Iz rečenica uzetih iz javnih PDF dokumenata Suda BiH primjenjuje se kurirana mapa od
~200 parova ije/je ↔ e na nivou riječi (uključujući prefikse). Prompt sadrži ekavizovanu rečenicu,
gold je original. Item se odbacuje ako zamjena nije uspjela na svakoj riječi ili ako se ekavica i
ijekavica ne razlikuju.

**Reading.** Iz pasusa se bira token (vlastita imenica ili broj) koji se u pasusu pojavljuje **tačno
jednom**; zamjenjuje se sa `______`, a gold je izbačeni token. Time je odgovor jednoznačan.

**Dijakritika.** Mehaničko uklanjanje `č/ć/ž/š/đ` iz rečenice; gold je originalna rečenica. Uzima se
samo rečenica sa najmanje dva dijakritika.

**Šabloni.** Poziv alata i klasifikacija generišu se iz eksplicitne gramatike šablona (12–15 šablona
po alatu, 8 po klasi, vrijednosti iz zatvorenih listi). Ovo nije prirodna distribucija i tako je
označeno u svakom itemu (`synthetic: true`).

# 4. Kontaminacija

Skup je građen iz izvora koji **nisu** u našem trening korpusu (javni PDF-ovi, preuzeti SIB-200) ili
iz šablona. Za svaki kandidat računamo 8-grame (3 po itemu) i tražimo ih u 1,0 GB word-streamu našeg
korpusa (`rg -F`). Kandidati sa pogotkom se odbacuju:

| zadatak | kandidata | kontaminirano | izbačeno | ušlo |
|---|---|---|---|---|
| ijekavica | 863 | 17 (2,0 %) | 17 | 400 |
| reading | 442 | 4 (0,9 %) | 4 | 300 (prvobitno) |

**Ovo je donja granica.** Filter pokriva naš korpus; ne tvrdimo da pokriva tuđe. Zato postoji
zapečaćeni dio.

# 5. Zapečaćeni (privatni) dio

250 itema (100 dijakritika, 100 ijekavica, 50 reading) čuvaju se šifrovani (AES-256-CBC/PBKDF2).
Objavljuje se samo commitment: `sha256` šifrovanog fajla, `sha256` ključa i broj itema. Ključ se
drži odvojeno i objavljuje na zahtjev ili poslije roka. Predaja na privatnom dijelu znači slanje
predikcija; skorovanje radi održavalac i objavljuje hash predikcija i hash skripte.

# 6. Metrike

Za svaki zadatak: tačnost (ili F1 za reading), **95 % CI** bootstrapom (1.000 uzoraka) i
**skor iznad slučajnog**:

```
above_chance = max(0, (score − chance) / (100 − chance))
```

Overall je ponderisan brojem itema, ne prosjek šest zadataka — zadatak sa 700 itema nosi više od
zadatka sa 204. Goli prosjek smo odbacili jer sakriva razlike i jer mali uzorci dobijaju istu težinu
kao veliki.

# 7. Rezultati

| model | overall | tool_call | classification | ijekavica | reading | topic | diacritics |
|---|---|---|---|---|---|---|---|
| slučajan izbor | 5,99 | 0 | 24,2 | 0,2 | 0,7 | 17,6 | 0 |
| Qwen3-0.6B (v2 skala) | 8,49 | 0 | 20,4 | 0 | 0 | 22,1 | — |
| naš base 375M (v2) | 0,54 | 0 | 0 | 2,5 | 0,2 | 0 | — |
| naš SFT 375M v2 | 39,79 | 43,7 | 93,8 | 73,5 | 1,2 | 82,4 | 1,0 |
| **naš SFT 375M v4 (uravnotežen mix)** | **47,18** | 43,3 | 89,6 | 74,8 | 0,4 | 77,0 | 34,1 |

Vidljivo je da (a) pojedinačni zadaci se kreću od 0 do 90 %, pa prosjek skriva sve, (b) reading je
izvan dometa 375M modela, (c) uravnotežen mix podiže overall ali spušta pojedine zadatke — što je
trade-off koji se vidi samo po zadatku.

# 8. Ograničenja

| rizik | šta je urađeno | rezidual |
|---|---|---|
| kontaminacija | 8-gram filter, 21 item izbačen, hash objavljen | ne pokriva tuđe korpuse |
| nema held-outa | 250 zapečaćenih itema + commitment | mali uzorak |
| sintetički zadaci | označeni, 24 alata, 4 klase, eksplicitna gramatika | nije prirodna distribucija |
| nema anotatora | automatske oznake, dokumentovano | nema inter-annotator agreement |
| mali uzorci | CI uz svaki skor | topic 204 → ±6,9 pp |
| jezik | samo bs (+en u korpusu) | ne pokriva hr/sr varijante |

# 9. Reproducibilnost

```
huggingface-cli download BH-Language-AI/bosnianbench --repo-type dataset --local-dir bb
python3 bb/score.py --pred moje.jsonl --data bb/data     # per-task + CI + above_chance
python3 bb/validate.py --pred moje.jsonl --data bb/data  # provjera formata prije predaje
```

`MANIFEST.json` sadrži `sha256` svakog fajla i verziju skupa. Skorer je jedini izvor istine;
browser skor na rang listi je približan i tako označen.

# 10. Zaključak

Mali, javni benchmark sa eksplicitnim računom kontaminacije i per-task metrikama korisniji je od
velikog skupa sa jednim prosjekom. BosnianBench nije konačan: reading i dijakritika su slabi za male
modele, sintetički zadaci nisu prirodni, a privatni dio je mali. Sve to je navedeno, izmjereno i
može se provjeriti.
