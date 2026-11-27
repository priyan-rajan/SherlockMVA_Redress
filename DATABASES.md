# Database & Input Audit — MVA integrated pipeline

**Analysis dir:** `~/data/analysis/2026-10-24_mva-integrated-dag/`
**Date:** 2026-10-24
**PI session:** `01a16ead-5c16-718b-9728-dcc5d4178882`
**Sample:** `WGS_EX2312012` (singleton proband, GRCh38)

This file records every database/input the integrated pipeline references, its
**verified on-disk state at the time of writing**, whether the corresponding node
runs **live** or consumes a **cached/archived** output, and **how the data was
sourced** so it can be reproduced.

> Source of truth: this audit was produced by inspecting the actual disk
> (`find/ls/bcftools query/tabix`) — not from memory. Where an earlier note in the
> chatlog was wrong, the correction is called out explicitly.

---

## 1. Corrected database audit

| DB / input | Reality on disk (verified) | Node behavior |
|---|---|---|
| Raw VCF `WGS_EX2312012_HGWCNDSX7.vcf.gz` | ✅ `~/data/` (301 MB, GRCh38, `.tbi` 2.3 MB) | direct |
| **gnomAD v4.1 exomes** | ✅ **on disk** as several extracts (full `chr15` `.bgz` 7.4 GB in `fastVEP/sa_databases/`; panel-region extract `gnomad_panel_regions.vcf.gz` 11.5 MB; per-chrom subsets `gnomad_chr*.vcf.gz` in `2026-10-22_candidate-set-acmg/work/`). Field `AF_grpmax`/`AF`. Plus many orphan `.tbi` index caches. **Not** a single all-chrom set. | `PANEL_LIVE` AF filter (local, no network) |
| **gnomAD v4.1 genomes** | ⚠️ **index only** — `gnomad.genomes.v4.1.sites.chr*.vcf.bgz.tbi` present, `.bgz` data absent; v3.1.2 genomes `chr15` `.tbi` only | used upstream by Genomiser noncoding (streamed) |
| **REMM v0.4 hg38** | ✅ **present, 16 GB** → `2026-10-23_genomiser-noncoding/remm/ReMM.v0.4.hg38.tsv.gz` (+`.tbi`,`.md5`); source `kircherlab` | live REMM tiering |
| **Exomiser CLI 15.1.0 jar + data 2512** | ❌ **removed** — `2026-10-13…/tools` is a **dangling symlink** (deleted during the 23-Oct disk-full cleanup); only outputs survive | cached (archived `genes.tsv`) unless re-fetched |
| **fastVEP binary** | ✅ **live**, lowercase `fastvep 0.4.0` (`~/.cargo/bin/fastvep`, `~/data/fastVEP/target/release/fastvep`) | live panel + SV/CNV annotation |
| GENCODE GRCh38.115 GFF3 + `.fastvep.cache`, GRCh38 fasta, `sa_databases/` (16 GB: ClinVar, ClinGen GDV, OMIM, gnomAD genes+constraint, REVEL, SpliceAI, PhyloP, AlphaMissense, RepeatMasker) | ✅ `~/data/fastVEP/data/` + `sa_databases/` | feeds fastVEP |
| Reference FASTA `…hs38d1…no_chr.fasta` (+`.fai/.bwt/.sa`) | ✅ 3 GB, `2026-10-14_reference-rebuild-hs38d1/reference/` | SV/CNV + fastVEP |
| **Manta SV VCF + CNVkit genemetrics** | ✅ `2026-10-15_mva-sv-cnv-genomewide/results/` (`WGS_EX2312012.manta.diploid_sv.vcf.gz`, `cnvcall.vcf`, `md.genemetrics.tsv`). No BAM / manta / cnvkit binary → **cannot re-call, can re-annotate** | SVCNV_ANNOT (live annot; calls cached) |
| Panel BED / by_gene, ACMG SF v3.2, HPO(8) | ✅ archived `inputs/` | direct |

### The gnomAD correction (important)
An earlier statement in the chatlog claimed "gnomAD exomes/genomes are **remote**,
only `.tbi` local". **Partially wrong.** The `.tbi`-only situation holds for
**genomes**, but for **exomes v4.1** real `.bgz`/`.vcf.gz` data *is* on disk:
- `~/data/fastVEP/sa_databases/gnomad.exomes.v4.1.sites.chr15.vcf.bgz` — full chr15, chr-prefixed, `AF`/`AF_grpmax`/`grpmax`
- `~/data/analysis/2026-10-23_panel-vs-exomiser-overlay/work/gnomad_panel_regions.vcf.gz` — panel-region extract, **no-chr** naming, `AF_grpmax`
- `~/data/analysis/2026-10-22_candidate-set-acmg/work/gnomad_chr*.vcf.gz` — per-chrom subsets (chr-prefixed)

Both BUB1B target alleles are present locally, so the panel AF filter needs **no
network**: `chr15:40209701 T>G AF_grpmax=9.98e-05`, `chr15:40220612 T>G AF_grpmax=8.99e-07`.

---

## 2. Node live/cached status

| Node | Data source | Live? |
|---|---|---|
| `CHECK_DATABASES` | manifest → `databases.tsv` | ✅ live (disk scan) |
| `PANEL_LIVE` | raw VCF + bcftools + gnomAD(local exomes) + **fastvep + sa_databases** | ✅ live |
| `SVCNV_ANNOT` | Manta SV VCF + **fastvep** (+ REMM, ClinVar) | ✅ live (annot); calls cached (no BAM) |
| `GENOMISER_NONCODING` | archived genomiser `genes.tsv` + **REMM local 16 GB** | ✅ REMM tiering live |
| `VERIFY` / `ACTIONABILITY` / `SUBMIT` | raw VCF / python | ✅ live |
| **`EXOMISER` (coding ranking)** | jar 15.1.0 + data 2512 — **removed from disk** | ❌ cached (archived `genes.tsv`) |

**The only genuinely cached piece is the Exomiser coding ranking itself** (its
install was deleted during the disk-full cleanup). Everything else — including the
full fastVEP annotation stack — runs live.

---

## 3. Provenance / how each DB was sourced (reproducibility)

| DB | Upstream / URL | Fetch recipe |
|---|---|---|
| Raw WGS VCF | delivered call set `WGS_EX2312012_HGWCNDSX7.vcf.gz` | — (external deliverable); sha256 recorded in `manifest.tsv` |
| Reference FASTA hs38d1 | `GCA_000001405.15_GRCh38_no_alt_analysis_set` + hs38d1 decoys, GRC exclusions masked | see `2026-10-14_reference-rebuild-hs38d1/README.md`; `.fai/.bwt/.sa` via `bwa index` + `samtools faidx` |
| gnomAD v4.1 **exomes** | GCS public bucket: `https://storage.googleapis.com/gcp-public-data--gnomad/release/4.1/vcf/exomes/gnomad.exomes.v4.1.sites.chr${c}.vcf.bgz` | region fetch via **remote `tabix`** + `bcftools norm/sort/annotate`; filter `AF_grpmax >= 0.01` removed. Local extracts committed under analysis dirs as above |
| gnomAD v4.1 **genomes** | same bucket, `.../vcf/genomes/...` | region fetch via remote `tabix`; `.bgz` not retained (index only) |
| **REMM v0.4 hg38** | `https://kircherlab.bihealth.org/download/ReMM` | resumable `curl` + md5 verify (`.md5` on disk) + `tabix -p bed`; see `2026-10-23_genomiser-noncoding/` |
| **Exomiser CLI 15.1.0 + data 2512** | Exomiser releases (jar 15.1.0, data bundle 2512) | **deleted 23-Oct** — see §4; to re-enable live, stage jar+data under `exomiser/` (README there) |
| **fastVEP 0.4.0** | local git clone `~/data/fastVEP` | `cargo build --release` (binary `target/release/fastvep`); also `cargo install` → `~/.cargo/bin/fastvep` |
| fastVEP data | GENCODE GRCh38.115 GFF3; GRCh38 primary assembly FASTA; ClinVar; ClinGen GDV; OMIM; gnomAD genes+constraint; REVEL; SpliceAI; PhyloP; AlphaMissense; RepeatMasker | downloaders in `~/data/fastVEP` (`data/`, `sa_databases/`); cache built with `fastvep` |
| Manta SV VCF / CNVkit | derived from BAM via `manta`/`cnvkit` | `2026-10-15_mva-sv-cnv-genomewide/` (BAM not retained) |
| Panel BED / by_gene | curated from ClinGen, PanelApp, G2P, Orphanet | `2026-10-23_mva-gene-panel-sources/` |
| ACMG SF v3.2 | ACMG Secondary Findings v3.2 gene list | `2026-10-22_candidate-set-acmg/` |
| HPO terms | 8 proband terms (HP:0002859, 0000121, 0004322, 0001508, 0003202, 0001622, 0001518, 0200067) | `inputs/hpo/hpo_terms.txt` |

---

## 4. Why Exomiser is missing (context)

`2026-10-23_chatlog-mirror-disk-cleanup` was **mirror-only** — it deleted 13 GB from
`~/pi-chatlogs/analysis` (byte-identical twins retained in `~/data/analysis`) and
**touched nothing in `~/data`**. It also records the trigger: **`/home/ccloud` hit
100 % full (88 K free)**. That full-disk episode is the likely reason the Exomiser
install (`2026-10-13_phenotype-prioritization/tools`) is now a dangling symlink.
REMM (`2026-10-23_genomiser-noncoding/remm`) was deliberately KEPT (no mirror twin,
and it is the real data).

To restore fully-live Exomiser ranking, drop the jar + data bundle into the
dedicated `exomiser/` subdirectory of this pipeline (see `exomiser/README.md`); the
`EXOMISER` node switches from cached → live automatically when present.
