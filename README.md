# SherlockMVA — MVA pipeline (judge-ready offline packaging)

Packaged 2026-11-17. Self-contained Track-1 pipeline consuming archived upstream
outputs (Exomiser, Genomiser, fastVEP panel screen, SV/CNV gene table) plus the
raw germline VCF, producing the Track-1 submission CSV. Designed to run with no
internet, no Docker, no cloud credentials, no reference FASTA — only
`nextflow`, `bcftools` (+ `tabix`) and `python3`.

See `PACKAGING_AND_FLOW.md` for the full data flow and process DAG,
`DATABASES.md` for database provenance/versions, and `TRACEABILITY.md` for
input→result traceability.

## Topic explainer pages

Standalone HTML explainers for the project (no external dependencies) live in
[`explainer-pages/`](explainer-pages/). Clicking a link below opens the
rendered page in a new browser tab (via htmlpreview.github.io); the source
files are in the repo.

0. [Index / overview](https://htmlpreview.github.io/?https://github.com/priyan-rajan/SherlockMVA_Redress/blob/main/explainer-pages/index.html)
1. [FastVEP](https://htmlpreview.github.io/?https://github.com/priyan-rajan/SherlockMVA_Redress/blob/main/explainer-pages/01-fastvep.html)
2. [Biology of MVA](https://htmlpreview.github.io/?https://github.com/priyan-rajan/SherlockMVA_Redress/blob/main/explainer-pages/02-mva-biology.html)
3. [Gene panel (~120 genes)](https://htmlpreview.github.io/?https://github.com/priyan-rajan/SherlockMVA_Redress/blob/main/explainer-pages/03-gene-panel.html)
4. [SV/CNV pipeline — why no results](https://htmlpreview.github.io/?https://github.com/priyan-rajan/SherlockMVA_Redress/blob/main/explainer-pages/04-svcnv-pipeline.html)
5. [Exomiser & Genomiser](https://htmlpreview.github.io/?https://github.com/priyan-rajan/SherlockMVA_Redress/blob/main/explainer-pages/05-exomiser-genomiser.html)
6. [Docking, simulation & repurposed drugs](https://htmlpreview.github.io/?https://github.com/priyan-rajan/SherlockMVA_Redress/blob/main/explainer-pages/06-docking-drugs.html)

## Contents

- `bin/` — pipeline scripts (input check, Exomiser/Genomiser parsing, panel
  screen, SV/CNV screen, allele verification, ACMG SF v3.2 actionability).
- `inputs/` — frozen upstream outputs + the raw germline VCF.
- `.gitignore` — excludes the large VCF/TBI (see below).

## Proband VCF (excluded from this repo)

`inputs/WGS_EX2312012_HGWCNDSX7.vcf.gz` (~301 MB, exceeds GitHub's 100 MB file
limit) and its index `.vcf.gz.tbi` are intentionally **not** committed.
To run the pipeline, obtain the proband WGS VCF (sample `WGS_EX2312012` /
`PROBAND01`, GRCh38 germline blood WGS) and place it at:

```
inputs/WGS_EX2312012_HGWCNDSX7.vcf.gz      (+ tabix index .vcf.gz.tbi)
```

The header documentation (`inputs/*.vcf.gz.header.md` / `.txt`) is committed so
the expected VCF structure can be verified without the file itself.
