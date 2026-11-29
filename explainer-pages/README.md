# Topic explainer pages — MVA project

**Date:** 2026-11-29
**Audience:** mixed (plain-language summary + technical sections on each page)
**Format:** static HTML, shared `style.css`, no external dependencies (viewable offline / file://)

## Contents

| File | Topic |
|---|---|
| `index.html` | Landing page + source-map to analyses |
| `01-fastvep.html` | What FastVEP is and how it was deployed (cache, ACMG sa-stack) |
| `02-mva-biology.html` | MVA biology, spindle checkpoint, the case's compound-het BUB1B |
| `03-gene-panel.html` | The ~123-gene MVA panel and the config-driven builder |
| `04-svcnv-pipeline.html` | Manta/CNVkit pipeline and why no qualifying SV/CNV |
| `05-exomiser-genomiser.html` | Phenotype-driven prioritization; BUB1B rank 1 |
| `06-docking-drugs.html` | fpocket (negative), WT vs N1002K MD, repurposed-drug ladder |

Each page has an "In plain language" box, technical detail, and a references list
(PMIDs, repository paths).

## Sources used

- `~/data/SherlockMVA_track2/TRACK2_WRITEUP.md` (Track 2: PTC/NMD, fpocket, MD, drug scan, ladder)
- `~/data/fastVEP/README.md`; `analysis/2026-10-02_fastvep-acmg-sa-build`
- `analysis/2026-10-13_mva-wgs-sv-cnv-nextflow`, `2026-10-15_mva-sv-cnv-genomewide`,
  `2026-10-16_sv-fastvep-feasibility`, `2026-10-24_mva-exomiser-genomiser-panel-svcnv-nextflow`
- `analysis/2026-10-16_phenotype-prioritization-exomiser-only`, `2026-10-23_genomiser-noncoding`
- `analysis/2026-11-01_config-driven-panel-builder`, `2026-10-23_mva-gene-panel-sources`

## View

Open `index.html` in a browser, or serve: `python3 -m http.server -d <this dir> 8000`.

PI_SESSION_ID: see session log; inputs as listed above.
