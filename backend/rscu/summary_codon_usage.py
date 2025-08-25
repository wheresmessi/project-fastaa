import glob
import csv
import numpy as np
from Bio import SeqIO
from Bio.Data import CodonTable
from collections import defaultdict, Counter

# Standard codon table and mappings (excluding stop codons)
standard_table = CodonTable.unambiguous_dna_by_name["Standard"]
stop_codons = set(standard_table.stop_codons)
codon_to_aa = {codon: aa for codon, aa in standard_table.forward_table.items()}
aa_to_codons = defaultdict(list)
for codon, aa in codon_to_aa.items():
    aa_to_codons[aa].append(codon)

def compute_codon_counts(seq):
    """
    Compute codon counts for a CDS.
    If the sequence ends with a stop codon, remove it.
    """
    seq = seq.upper().strip()
    if len(seq) >= 3 and seq[-3:] in stop_codons:
        seq = seq[:-3]
    counts = Counter()
    for i in range(0, len(seq), 3):
        codon = seq[i:i+3]
        if len(codon) == 3 and codon in codon_to_aa:
            counts[codon] += 1
    return counts

def compute_RSCU_from_counts(codon_counts):
    """
    Compute RSCU values from codon counts.
    For each amino acid, expected = (total count for aa) / (number of synonymous codons).
    """
    rscu = {}
    for aa, codons in aa_to_codons.items():
        total = sum(codon_counts[codon] for codon in codons)
        n = len(codons)
        for codon in codons:
            observed = codon_counts[codon]
            expected = total / n if total > 0 else 0
            rscu[codon] = observed / expected if expected > 0 else 0
    return rscu

def compute_ENC_for_gene(codon_counts):
    """
    Compute the Effective Number of Codons (ENC) for a single gene
    using a simplified method based on Wright (1990).
    For each amino acid with multiple codons, compute:
         F = (total * sum(f_i^2) - 1) / (total - 1)
    Group these by degeneracy (2, 3, 4, 6) and then compute:
         ENC = 2 + 9/F2 + 1/F3 + 5/F4 + 3/F6.
    If a degeneracy group is missing, assume F = 1.
    """
    group_Fs = defaultdict(list)
    for aa, codons in aa_to_codons.items():
        if len(codons) == 1:
            continue  # Skip Met and Trp
        total = sum(codon_counts[c] for c in codons)
        if total == 0:
            continue
        sum_sq = sum((codon_counts[c] / total)**2 for c in codons)
        if total > 1:
            F = (total * sum_sq - 1) / (total - 1)
        else:
            F = 1
        group_Fs[len(codons)].append(F)
    
    F2 = np.mean(group_Fs[2]) if group_Fs[2] else 1
    F3 = np.mean(group_Fs[3]) if group_Fs[3] else 1
    F4 = np.mean(group_Fs[4]) if group_Fs[4] else 1
    F6 = np.mean(group_Fs[6]) if group_Fs[6] else 1
    
    ENC = 2 + 9/F2 + 1/F3 + 5/F4 + 3/F6
    return min(ENC, 61)  # ENC is capped at 61

def process_species(file):
    """
    Process a species file.
    Returns a list of gene data dictionaries: each with keys 'rscu' (dict) and 'ENC' (float).
    """
    gene_data = []
    for record in SeqIO.parse(file, "fasta"):
        seq = str(record.seq)
        counts = compute_codon_counts(seq)
        rscu = compute_RSCU_from_counts(counts)
        enc = compute_ENC_for_gene(counts)
        gene_data.append({'rscu': rscu, 'ENC': enc})
    return gene_data

def average_RSCU(gene_group):
    """
    Given a list of gene data dictionaries, average the RSCU values.
    Returns a dictionary: {codon: average RSCU}
    """
    codon_vals = defaultdict(list)
    for gene in gene_group:
        for codon, val in gene['rscu'].items():
            codon_vals[codon].append(val)
    return {codon: np.mean(vals) for codon, vals in codon_vals.items()}

def get_overall_species_RSCU(file):
    """
    Compute overall species-level codon counts and RSCU by summing across all genes.
    """
    overall_counts = Counter()
    num_genes = 0
    for record in SeqIO.parse(file, "fasta"):
        num_genes += 1
        seq = str(record.seq)
        counts = compute_codon_counts(seq)
        overall_counts.update(counts)
    overall_rscu = compute_RSCU_from_counts(overall_counts)
    return overall_rscu, num_genes

def get_high_frequency_codons(rscu, threshold=1.0):
    """
    Return a sorted list of codons with RSCU >= threshold.
    """
    return sorted([codon for codon, val in rscu.items() if val >= threshold])

def get_optimal_codons(gene_data, high_thresh=0.08, rscu_high_thresh=1):
    """
    From gene-level data, split genes into high and low expression groups based on ENC.
    Use the top 10% (lowest ENC: high expression) and bottom 10% (highest ENC: low expression).
    Then, average RSCU in each group, compute DRSCU = RSCU_high - RSCU_low for each codon,
    and return codons where DRSCU > high_thresh and RSCU_high > rscu_high_thresh.
    """
    if not gene_data:
        return []
    n = len(gene_data)
    sorted_genes = sorted(gene_data, key=lambda x: x['ENC'])
    top_n = max(1, int(0.1 * n))
    high_expr = sorted_genes[:top_n]
    low_expr = sorted_genes[-top_n:]
    rscu_high = average_RSCU(high_expr)
    rscu_low = average_RSCU(low_expr)
    
    DRSCU = {}
    for codon in codon_to_aa.keys():
        DRSCU[codon] = rscu_high.get(codon, 0) - rscu_low.get(codon, 0)
    
    optimal = sorted([codon for codon in codon_to_aa.keys() 
                      if DRSCU.get(codon, 0) > high_thresh and rscu_high.get(codon, 0) > rscu_high_thresh])
    return optimal

def main():
    files = glob.glob("*_valid.fasta")
    # Prepare header row for CSV output.
    header = ["Species", "Num Genes", "High Freq Codons (n)", "High Freq Codons", "Optimal Codons (n)", "Optimal Codons"]
    summary_rows = [header]
    
    for file in files:
        species = file.replace("_valid.fasta", "")
        overall_rscu, num_genes = get_overall_species_RSCU(file)
        high_freq = get_high_frequency_codons(overall_rscu, threshold=1.0)
        gene_data = process_species(file)
        optimal = get_optimal_codons(gene_data, high_thresh=0.08, rscu_high_thresh=1)
        
        row = [
            species,
            str(num_genes),
            str(len(high_freq)),
            ", ".join(high_freq),
            str(len(optimal)),
            ", ".join(optimal)
        ]
        summary_rows.append(row)
    
    # Print summary table to terminal.
    print("Summary of Codon Usage Analysis\n")
    for row in summary_rows:
        print("\t".join(row))
    
    # Save the summary table to a CSV file.
    with open("codon_usage_table_summary.csv", "w", newline='') as csvfile:
        writer = csv.writer(csvfile)
        writer.writerows(summary_rows)
    
    print("\nSummary saved to 'codon_usage_table_summary.csv'.")

if __name__ == "__main__":
    main()
