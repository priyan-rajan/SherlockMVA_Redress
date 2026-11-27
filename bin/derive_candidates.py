#!/usr/bin/env python3
"""derive_candidates.py — derive the candidate gene set from the data.

No gene names are hardcoded. The candidate set is built from:

  * Exomiser ranked_genes.tsv  (top-N unique genes)
  * Genomiser ranked_genes.tsv (top-N unique genes)
  * panel_screen_live.tsv      (live genotype-first panel screen; a gene must
                                 carry >=1 post-QC variant to be a candidate)

Emits:
  candidate_genes.tsv  -- per gene: best rank in each engine, best combined
                          score, number of panel-screen variants
  candidate_genes.txt  -- gene symbols in candidate order (rank-first)
  primary_gene.txt     -- top candidate (single line)
  candidate_loci.tsv   -- variants of the top-K candidate genes from the
                          panel screen (chrom,pos,ref,alt,label,gt,hgvsc,
                          hgvsp,consequence) -> consumed by verify_loci.sh
                          and build_submission.py
"""
import argparse
import csv
import os


def best_by_gene(ranked_path):
    best = {}
    with open(ranked_path) as fh:
        for row in csv.DictReader(fh, delimiter="\t"):
            g = row["gene"]
            rank = int(row["rank"])
            cur = best.get(g)
            if cur is None or rank < cur["rank"]:
                best[g] = {"rank": rank, "moi": row["moi"],
                           "combined": row["combined_score"]}
    return best


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--exomiser", required=True)     # ranked_genes.tsv
    ap.add_argument("--genomiser", required=True)    # ranked_genes.tsv
    ap.add_argument("--panel-screen", required=True) # panel_screen_live.tsv
    ap.add_argument("--out", required=True)
    ap.add_argument("--top-n", type=int, default=50)
    ap.add_argument("--top-loci-genes", type=int, default=10,
                    help="how many top candidates get their variants verified")
    args = ap.parse_args()
    os.makedirs(args.out, exist_ok=True)

    exo = best_by_gene(args.exomiser)
    gno = best_by_gene(args.genomiser)

    # panel-screen variants per gene (annotated rows only)
    variants = {}
    with open(args.panel_screen) as fh:
        for row in csv.DictReader(fh, delimiter="\t"):
            g = (row.get("gene") or "").strip()
            if not g:
                continue
            variants.setdefault(g, []).append(row)

    # a candidate is ranked in EITHER engine (top-N) AND has >=1 panel variant
    ranked_genes = {g for g, v in exo.items() if v["rank"] <= args.top_n} | \
                   {g for g, v in gno.items() if v["rank"] <= args.top_n}
    cands = [g for g in ranked_genes if g in variants]

    def key(g):
        r = min(exo.get(g, {}).get("rank", 10**9),
                gno.get(g, {}).get("rank", 10**9))
        comb = max(float(exo.get(g, {}).get("combined", 0) or 0),
                   float(gno.get(g, {}).get("combined", 0) or 0))
        return (r, -comb)

    cands.sort(key=key)

    out_tsv = os.path.join(args.out, "candidate_genes.tsv")
    with open(out_tsv, "w", newline="") as fh:
        w = csv.writer(fh, delimiter="\t", lineterminator="\n")
        w.writerow(["gene", "best_rank", "exomiser_rank", "genomiser_rank",
                    "best_combined_score", "n_panel_variants"])
        for g in cands:
            w.writerow([g,
                        min(exo.get(g, {}).get("rank", 10**9),
                            gno.get(g, {}).get("rank", 10**9)),
                        exo.get(g, {}).get("rank", ""),
                        gno.get(g, {}).get("rank", ""),
                        max(float(exo.get(g, {}).get("combined", 0) or 0),
                            float(gno.get(g, {}).get("combined", 0) or 0)),
                        len(variants[g])])

    with open(os.path.join(args.out, "candidate_genes.txt"), "w") as fh:
        fh.write("\n".join(cands) + "\n")

    if not cands:
        raise SystemExit("no candidate genes: ranked engines and panel screen "
                         "share no gene with post-QC variants")
    primary = cands[0]
    with open(os.path.join(args.out, "primary_gene.txt"), "w") as fh:
        fh.write(primary + "\n")

    # loci for the top-K candidates, ordered by gene rank then position
    loci = os.path.join(args.out, "candidate_loci.tsv")
    with open(loci, "w", newline="") as fh:
        w = csv.writer(fh, delimiter="\t", lineterminator="\n")
        w.writerow(["label", "chrom", "pos", "ref", "alt", "gt",
                    "hgvsc", "hgvsp", "consequence"])
        for g in cands[:args.top_loci_genes]:
            for v in sorted(variants[g], key=lambda x: int(x["pos"])):
                w.writerow([f"{g}_{v['pos']}", v["chrom"], v["pos"],
                            v["ref"], v["alt"], v["gt"],
                            v.get("hgvsc", ""), v.get("hgvsp", ""),
                            v.get("consequence", "")])

    print(f"candidates: {len(cands)} genes (top {args.top_n} of either engine "
          f"AND >=1 panel-screen variant); primary={primary}; "
          f"loci rows for top {min(args.top_loci_genes, len(cands))} genes")


if __name__ == "__main__":
    main()
