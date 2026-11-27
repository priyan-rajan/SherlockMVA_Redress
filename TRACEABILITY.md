# TRACEABILITY — MVA Exomiser + Genomiser + panel + SV/CNV Nextflow outputs

**Traced:** 2026-10-24
**PI_SESSION_ID:** (this session)
**Pipeline dir:** `~/data/analysis/2026-10-24_mva-exomiser-genomiser-panel-svcnv-nextflow`
**Purpose:** map, file-by-file, how each output in `results/` is produced from
which input(s), script, and upstream analysis — so the whole chain is auditable.

---

## 0. One-line story

`raw GATK VCF` + `frozen upstream tables (Exomiser, Genomiser, panel, SV/CNV, ACMG)`
→ **Nextflow `main.nf` (9 processes)** → `results/submission/submission.csv`
(primary = BUB1B both alleles; secondary = LZTR1). Everything recomputable from the
raw VCF (`bcftools`/`python3`) is recomputed **live**; heavy annotation is **frozen**.

---

## 1. Process DAG (as executed — confirmed from `work/*/.command.sh` + `run.log`)

```
INPUT_CHECK  (bin/check_inputs.py)
 │   validates 12 inputs, writes 00_input_check/{check_report.txt,manifest.tsv}
 │
 ├─ EXOMISER      (bin/parse_exomiser.py ← inputs/exomiser/*.genes.tsv)   → 01_exomiser/
 ├─ GENOMISER     (bin/parse_exomiser.py ← inputs/genomiser/*.genes.tsv)  → 02_genomiser/
 ├─ PANEL_SCREEN  (bin/panel_screen.sh  ← raw VCF + panel.bed + archived) → 03_panel/
 ├─ SVCNV_SCREEN  (bin/svcnv_screen.py  ← svcnv table + panel_by_gene)    → 04_svcnv/
 └─ VERIFY        (bin/verify_bub1b.sh  ← raw VCF)                        → 05_verify/
        │
        ├─ ACTIONABILITY        (bin/actionability.py ← 01 + 02 ranked + ACMG) → 06_actionability/
        │
 ASSEMBLE_SUBMISSION  (bin/build_submission.py ← 05 records + 01 ranked + 06 summary) → submission/
 SUMMARY              (inline)                                                         → PIPELINE_SUMMARY.txt
```

Runtime side outputs: `results/report.html`, `results/timeline.html`,
`results/trace.txt`, `results/run.log`. Entry point: `run.sh` (→ `nextflow run main.nf -profile local` → `verify.sh`).

---

## 2. Input inventory + provenance (all under `inputs/`)

Every input is validated + fingerprinted by `INPUT_CHECK` (see
`results/00_input_check/manifest.tsv` for sizes/sha256).

| Input file | Rows/size | Origin (upstream analysis) | Notes |
|---|---|---|---|
| `WGS_EX2312012_HGWCNDSX7.vcf.gz` (+`.tbi`) | 315 MB | `~/data/` raw; GATK 4.2.4.0 VariantFiltration, GRCh38, 1 sample `WGS_EX2312012` | **symlink** → `/home/ccloud/data/...`; FILTER=PASS = analysis-grade. `.tbi` sha256 `6f8fed62…` |
| `exomiser/WGS_EX2312012.genes.tsv` | 647 | `2026-10-16_phenotype-prioritization-exomiser-only/scripts/01_exomiser.sh` | Exomiser 15.1.0, data bundle 2512, exome model, PASS_ONLY, 8 HPO terms |
| `exomiser/WGS_EX2312012.variants.tsv` | 1151 | same as above | per-variant detail (not consumed by pipeline, kept for audit) |
| `genomiser/WGS_EX2312012_genomiser.genes.tsv` | 240 | `2026-10-23_genomiser-noncoding/scripts/01_genomiser.sh` | whole-genome model + REMM v0.4 hg38 |
| `genomiser/WGS_EX2312012_genomiser.variants.tsv` | 380 | same | per-variant detail |
| `panel/panel.bed` | 123 intervals | `2026-10-23_mva-gene-panel-sources/results/` | 123-gene MVA panel, 0-based half-open BED |
| `panel/panel_by_gene.tsv` | 123 | `2026-10-23_mva-gene-panel-sources/results/` | curator columns (tier, category, sources, PMIDs, OMIM, ClinGen dosage) |
| `panel/panel_screen_impactful_variants.tsv` | 9 | `2026-10-23_panel-vs-exomiser-overlay/scripts/run.sh` | **join table** for live panel screen; chain: bcftools region → norm → QC → gnomAD v4.1 popmax<1% → fastVEP (MANE, GENCODE v115) |
| `svcnv/sv_cnv_gene_level_tiered.tsv` | 46,913 | calls `2026-10-15_mva-sv-cnv-genomewide` (Manta+CNVkit); annotation `2026-10-16_sv-fastvep-feasibility` | gene-level exploded, GRCh38 |
| `acmg/ACMG_SF_3.2.tsv` | 85 (81 unique genes) | `2026-10-22_candidate-set-acmg/inputs/` | ACMG SF v3.2 gene list |
| `hpo/hpo_terms.txt` | 8 | proband phenotype | HP:0002859, HP:0000121, HP:0004322, HP:0001508, HP:0003202, HP:0001622, HP:0001518, HP:0200067 |

All 7 upstream source dirs confirmed to exist on disk (provenance is real, not just claimed).

Regeneration of frozen inputs is documented (not auto-run) in `bin/00_rerun_upstream.sh`.

---

## 3. Stage-by-stage trace (input → script → output → logic)

### INPUT_CHECK → `results/00_input_check/`
- Script: `bin/check_inputs.py --root . --out .`
- Reads: all 12 inputs. Outputs `check_report.txt` (per-file pass/fail) + `manifest.tsv` (path,size,sha256,header_ok).
- Gate: exits 1 if a required file is missing or a header token != expected (`#RANK`/`gene`/`variant_id`). VCF hash skipped (too big).

### EXOMISER → `results/01_exomiser/`
- Script: `bin/parse_exomiser.py --genes inputs/exomiser/WGS_EX2312012.genes.tsv --gene-of-interest BUB1B`
- In → `ranked_genes.tsv` (all rows, 9 columns), `top50_genes.txt`, `BUB1B_rank.txt`.
- Logic: normalise columns, preserve rank order, extract 50 first unique genes + gene-of-interest lines. No filtering.
- Key result: **BUB1B rank 1 (AD, combined 0.5860) and rank 2 (AR, 0.5565)**.

### GENOMISER → `results/02_genomiser/`
- Same script, input `inputs/genomiser/WGS_EX2312012_genomiser.genes.tsv`.
- Key result: BUB1B rank 1 (AD, 0.5860), rank 2 (AR, 0.5565) — identical scores.

### PANEL_SCREEN → `results/03_panel/`  (LIVE recompute)
- Script: `bin/panel_screen.sh <rawVCF> inputs/panel/panel.bed inputs/panel/panel_screen_impactful_variants.tsv .`
- Chain: `bcftools view -T panel.bed` → `norm -m-any` → QC `DP≥10 & GQ≥20 & GT∈{het,hom}` → `query` → left-join archived consequence table on key `chrom_pos_ref_alt`.
- Outputs: `panel_screen_live.tsv` (**10,510** variants in panel regions; only **9** annotated) + `bub1b_panel_records.tsv`.
- Key result: BUB1B `15:40209701 T>G` stop_gained (DP46/GQ99) and `15:40220612 T>G` missense (DP28/GQ99), both het, both present live and AF<1%. Confirms both submission alleles independently of the archived table.

### SVCNV_SCREEN → `results/04_svcnv/`
- Script: `bin/svcnv_screen.py --svcnv inputs/svcnv/sv_cnv_gene_level_tiered.tsv --panel inputs/panel/panel_by_gene.tsv`
- Filters: tier-1 + protein_coding + gene in 123-panel; flags `giant` (>20 PC genes/variant), `large_call` (>500 kb), `high_confidence` (non-BND + HIGH + non-giant).
- Core genes watched: `BUB1B,CEP57,TRIP13,MAD1L1,SMC5`.
- Outputs: `mva_svcnv_hits.tsv` (49 tier-1 PC panel rows) + `svcnv_summary.tsv`.
- Key result: **0 reportable high-confidence core-gene SV/CNV**; BUB1B has none; the 2 large high-conf calls (FANCD2 1824 kb, RAD52 947 kb) are single-sample artefacts → SV/CNV is a clean negative, SNV interpretation untouched.

### VERIFY → `results/05_verify/`  (LIVE, independent of other stages)
- Script: `bin/verify_bub1b.sh <rawVCF> . "22:20996720 LZTR1_secondary"`
- For each locus: `bcftools view -H -r` → parse GT/DP/AD/GQ; require het (0/1|0|1) AND FILTER=PASS.
- Outputs: `records.tsv` (raw allele evidence) + `verify_status.txt`.
- Key result: BUB1B `15:40209701` DP46 AD21,25 GQ99 PASS; `15:40220612` DP28 AD15,13 GQ99 PASS; LZTR1 `22:20996720 C>G` DP48 PASS → **VERIFY: PASS**.

### ACTIONABILITY → `results/06_actionability/`
- Script: `bin/actionability.py --exomiser 01/ranked_genes.tsv --genomiser 02/ranked_genes.tsv --acmg_sf inputs/acmg/ACMG_SF_3.2.tsv --primary BUB1B`
- Logic: intersect both engine rankings with ACMG SF v3.2 (81 genes), best (lowest) rank per gene, exclude primary.
- Outputs: `ranked_genes_actionability.tsv` + `actionable_summary.txt`.
- Key result: SF genes present are BRCA1(#49), RYR2(#129), TRDN(#134), RYR1(#153), TTN(#155) — all deep tail, **no qualifying P/LP → none actionable**. LZTR1 is medically relevant but NOT on SF v3.2 → secondary, not mandated.

### ASSEMBLE_SUBMISSION → `results/submission/`
- Script: `bin/build_submission.py --records 05/records.tsv --ranked 01/ranked_genes.tsv --proband PROBAND01 --chrom_prefix chr --primary_gene BUB1B`
- Logic: primary row = both BUB1B records ordered by pos, slots 1&2; secondary rows = all non-BUB1B records, one variant each; `epcr` = max Exomiser combined score per gene (BUB1B 0.5860→0.59, LZTR1→0.15); asserts row-1 completeness.
- Outputs: `submission.csv` + `submission_assertions.txt` (RESULT: PASS).
- Final: row1 `PROBAND01 chr15:40209701 T>G + chr15:40220612 T>G, epcr 0.59, primary`; row2 `chr22:20996720 C>G, epcr 0.15, secondary (LZTR1)`.

### SUMMARY → `results/PIPELINE_SUMMARY.txt`
- Inline block: embeds submission CSV + fixed sentence.

---

## 4. Cross-checks / consistency notes

- `results/gene_provenance.tsv` — hand-curated table explaining why FANCD2/LZTR1/SERPINA1/ADAMTS1 surface in the phenome-wide ranking; documents rejects (artefacts/benign/AR-single-allele) vs the one kept secondary (LZTR1). Not generated by the pipeline; it's a supporting document.
- Exomiser and Genomiser `BUB1B_rank.txt` are numerically identical here (combined 0.5860) — expected since BUB1B is coding; the whole-genome model contributes elsewhere in the tail.
- Panel live screen (10,510 variants) vs archived impactful shortlist (9) are consistent: only 9 pass the impactful annotation join; the other ~10,501 are low-impact/no-annotation panel-region variants.
- `verify.sh` re-derives the key facts independently (positions, ALT==G, both slots filled, VERIFY:PASS) → `run.sh` is a single pass/fail command.

---

## 5. Hard-coded / sample-specific points (important for reuse)

From `nextflow.config` + scripts, these are locked to THIS proband:
`proband_id=PROBAND01`, `chrom_prefix=chr`, `primary_gene=BUB1B`,
`secondary_locus=22:20996720`, `secondary_label=LZTR1_secondary`,
expected positions `{40209701,40220612}` in `verify.sh`,
panel QC `DP≥10/GQ≥20`, SV/CNV thresholds (tier1/PC/non-BND/HIGH/giant>20/large>500kb).
This is a **reproducer of one analysis**, not a generic tool.

## 6. Known caveats (from PACKAGING_AND_FLOW.md §4)
- VCF is an absolute-path symlink (breaks on another machine).
- `work/`, `.nextflow*`, `results/` bundled from prior run (regeneratable).
- `main.nf` header comment mentions `results/README.md`; SUMMARY actually writes `PIPELINE_SUMMARY.txt` (harmless drift).
