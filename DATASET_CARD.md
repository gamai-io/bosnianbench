---
license: cc-by-sa-4.0
language:
  - bs
task_categories:
  - text-generation
  - text-classification
  - question-answering
pretty_name: Bosnian LLM Evaluation (BosnianBench)
size_categories:
  - 1K<n<10K
tags:
  - bosnian
  - bcs
  - llm-evaluation
  - leaderboard
  - benchmark
---

**Paper:** [BosnianBench_v3.0.pdf](https://huggingface.co/datasets/BH-Language-AI/bosnianbench/resolve/main/BosnianBench_v3.0.pdf) · **Zenodo DOI:** [10.5281/zenodo.25799666](https://doi.org/10.5281/zenodo.25799666) · **GitHub:** https://github.com/gamai-io/bosnianbench

# Bosnian LLM Evaluation — **BosnianBench v3.0**

> **Nije isto što i „BosnianBench“ metrički set za prevođenje** (Lilly, bs→en, 200 ciljnih + 50 kontrolnih rečenica). Ovo je **LLM evaluacioni benchmark v3.0** — druga svrha, drugi podaci, drugi scorer.

Javni benchmark za bosanski: **6 zadataka, 2.704 itema** + **250 zapečaćenih (privatnih) itema**.
Skorovanje je deterministički Python (stdlib), bez servera.

| zadatak | itema | tip | izvor | šansa |
|---|---|---|---|---|
| `tool_call` | 300 | sintetički | 24 alata, exact match (ime + argumenti) | 0 % |
| `classification` | 500 | sintetički | 4 klase (upit/komanda/bezbedno/opasno) | 25 % |
| `ijekavica` | 400 | prirodni | ekavica → ijekavica (javni PDF-ovi Suda BiH) | 0 % |
| `reading` | 600 | prirodni | cloze, jedna riječ/broj nedostaje | 0 % |
| `topic_sib200` | 204 | preuzeto | Davlan/sib200 `bos_Latn`, 7 klasa | 14,3 % |
| **`diacritics`** | **700** | prirodni | **bez č/ć/ž/š/đ → vrati original** | 0 % |

**Ukupno javno: 2.704.** Privatno (sealed): 250 (100 dijakritika, 100 ijekavica, 50 reading).

> **`reading` je povučen za ocjenjivanje u v3.0.** Stavke su pokvarene (spojeni/pomjereni blankovi), a modeli su ispod trivijalnog baseline-a „najčešća riječ“ (2,00 %). v3.1 ga zamjenjuje; **0,44 % se ne citira kao sposobnost modela.**

**Rad / metodologija:** [bosnianbench_methodology.pdf](https://gamai.io/bosnianbench_methodology.pdf) (5 str.)

## Metodologija (obavezno pročitati prije citiranja)

1. **Zadaci i metrike** — definicija, label space i tačan način bodovanja su u `score.py` (jedini izvor istine).
2. **Provenijencija** — svaki item nosi `source`; PDF-ovi su javni dokumenti Suda BiH, `topic_sib200` je preuzet dataset (CC BY 4.0), dijakritika/ijekavica/reading iz našeg korpusa i tih PDF-ova.
3. **Konstrukcija** — ijekavica: kurirana mapa ~200 parova ije/je ↔ e, zamjena na nivou riječi; reading: cloze sa odgovorom koji se u pasusu pojavljuje **tačno jednom**; dijakritika: mehaničko uklanjanje `č/ć/ž/š/đ`, gold = originalna rečenica.
4. **Kontaminacija** — 8-gramski filter protiv 1,0 GB word-streama **našeg** trening korpusa; izbačeno 17/863 (ijekavica) i 4/442 (reading) kandidata. Ovo je **donja granica**: filter pokriva naš korpus, ne tuđe.
5. **Splitovi** — svi javni itemi su test; **nema train/dev**. Sealed shard je odvojen i šifrovan.
6. **Baseline** — `gold` = 100,00 (sanity), slučajan izbor = 5,99, Qwen3-0.6B = 8,49 (v2 skala).
7. **Metrike** — per-task tačnost + **95 % CI (bootstrap, 1000 uzoraka)**; `above_chance = (score − chance)/(100 − chance)`; **overall je ponderisan brojem itema**, ne prosjek 6 zadataka.
8. **Anotacija** — nema ljudske anotacije; oznake su automatski konstruisane. Ne tvrdimo inter-annotator agreement.
9. **Sanity** — `gold` mora dati 100,00; slučajan izbor mora biti blizu izračunate šanse; svaki item ima jedinstven `id`.
10. **Reproducibilnost** — `score.py` + `MANIFEST.json` (sha256 svakog fajla) + verzija benchmarka; browser skor na rang listi je približan, zvaničan je `score.py`.

## Sealed (privatni) dio

```
sealed.enc                 250 itema, AES-256-CBC/PBKDF2
SEALED_COMMITMENT.json     sha256 fajla + sha256 ključa + broj itema (commitment prije objave)
ključ                      čuva se offline; objavljuje se na zahtjev ili poslije roka
```

Predaja na sealed dijelu: pošaljete `predictions.jsonl`, mi pokrenemo `score.py` i objavimo
rezultat sa hashom vaših predikcija i hashom skripte. Tako se ne može trenirati na testu.

## Predaja (3 koraka)

```bash
huggingface-cli download BH-Language-AI/bosnianbench --repo-type dataset --local-dir bb
# predictions.jsonl: {"id": "...", "prediction": "..."}
python3 bb/score.py --pred predictions.jsonl --data bb/data
```

Zatim PR na ovaj repo sa `predictions/<ime-modela>.jsonl` + red u `results.json`
(ili pošaljite fajl, mi otvaramo PR umjesto vas).

## Kako čitati rezultate

- **Per-task je primarno.** Overall sakriva razlike; dva zadatka su sintetička.
- **Uvijek uz CI.** 300 itema daje ±5,7 pp; 700 daje ±3,7 pp. Razlika manja od CI nije razlika.
- **Iznad slučajnog** je poštenija mjera za zadatke sa više klasa (classification, topic).
- Model ispod slučajnog na nekom zadatku obično znači **ne prati format**, ne „ne zna".

## Ograničenja

| rizik | šta je urađeno | rezidual |
|---|---|---|
| kontaminacija | 8-gram filter protiv našeg korpusa, 21 item izbačen | ne pokriva tuđe korpuse |
| nema held-outa | sealed 250 itema + commitment | mali uzorak |
| sintetički zadaci | eksplicitno označeni, 24 alata, 4 klase | nije prirodna distribucija |
| nema anotatora | automatske oznake, dokumentovano | nema IAA |
| mali uzorci | CI uz svaki skor | topic 204 → ±6,9 pp |

## Licenca

Naši itemi: **CC BY-SA 4.0**. `topic_sib200`: Davlan/sib200, CC BY 4.0.
Tekst iz PDF-ova Suda BiH: javni dokumenti, atribucija u polju `source`.

## Citiranje

```
@misc{bosnianbench2026,
  title  = {BosnianBench: a Bosnian benchmark with per-task baselines and an explicit contamination account},
  author = {GAMA / BH-Language-AI},
  year   = {2026},
  note   = {v3.0, 2,704 public items + 250 sealed},
  url    = {https://huggingface.co/datasets/BH-Language-AI/bosnianbench}
}
```
