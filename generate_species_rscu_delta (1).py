# Save this as generate_species_rscu_delta.py
import glob
import os
import numpy as np
import pandas as pd
from Bio import SeqIO
from collections import defaultdict, Counter
from Bio.Data import CodonTable

# Codon table setup
standard_table = CodonTable.unambiguous_dna_by_name["Standard"]
stop_codons = set(standard_table.stop_codons)
codon_to_aa = {codon: aa for codon, aa in standard_table.forward_table.items()}
aa_to_codons = defaultdict(list)
for codon, aa in codon_to_aa.items():
    aa_to_codons[aa].append(codon)

# Codon count function
def compute_codon_counts(seq):
    seq = seq.upper().strip()
    if seq[-3:] in stop_codons:
        seq = seq[:-3]
    counts = Counter()
    for i in range(0, len(seq), 3):
        codon = seq[i:i+3]
        if len(codon) == 3 and codon in codon_to_aa:
            counts[codon] += 1
    return counts

# RSCU calculation
def compute_RSCU(codon_counts):
    rscu = {}
    for aa, codons in aa_to_codons.items():
        total = sum(codon_counts[c] for c in codons)
        n = len(codons)
        for c in codons:
            obs = codon_counts[c]
            exp = total / n if total > 0 else 0
            rscu[c] = obs / exp if exp > 0 else 0
    return rscu

# ENC calculation
def compute_ENC(codon_counts):
    group_Fs = defaultdict(list)
    for aa, codons in aa_to_codons.items():
        if len(codons) == 1:
            continue
        total = sum(codon_counts[c] for c in codons)
        if total == 0:
            continue
        sum_sq = sum((codon_counts[c]/total)**2 for c in codons)
        F = (total * sum_sq - 1)/(total - 1) if total > 1 else 1
        group_Fs[len(codons)].append(F)
    ENC = 2
    for k, factor in zip([2,3,4,6], [9,1,5,3]):
        Fk = np.mean(group_Fs[k]) if group_Fs[k] else 1
        ENC += factor / Fk
    return min(ENC, 61)

# Process all *_valid.fasta files
for file in glob.glob("*_valid.fasta"):
    species = file.replace("_valid.fasta", "").replace(" ", "_")
    gene_data = []

    for record in SeqIO.parse(file, "fasta"):
        seq = str(record.seq)
        counts = compute_codon_counts(seq)
        rscu = compute_RSCU(counts)
        enc = compute_ENC(counts)
        gene_data.append({'rscu': rscu, 'ENC': enc})

    n = len(gene_data)
    top_n = max(1, int(0.1 * n))
    high = sorted(gene_data, key=lambda x: x['ENC'])[:top_n]
    low = sorted(gene_data, key=lambda x: x['ENC'])[-top_n:]

    def avg_rscu(group):
        codon_vals = defaultdict(list)
        for gene in group:
            for codon, val in gene['rscu'].items():
                codon_vals[codon].append(val)
        return {c: np.mean(v) for c, v in codon_vals.items()}

    rscu_high = avg_rscu(high)
    rscu_low = avg_rscu(low)
    delta_rscu = {codon: rscu_high.get(codon, 0) - rscu_low.get(codon, 0) for codon in codon_to_aa}

    # Save RSCU_high
    df1 = pd.DataFrame({
        'Codon': list(rscu_high.keys()),
        'Amino acid': [codon_to_aa[c] for c in rscu_high.keys()],
        f'{species} RSCU': list(rscu_high.values())
    })
    df1.to_csv(f"{species}_RSCU_high.csv", index=False)

    # Save Delta_RSCU
    df2 = pd.DataFrame({
        'Codon': list(delta_rscu.keys()),
        'Amino acid': [codon_to_aa[c] for c in delta_rscu.keys()],
        f'{species} ΔRSCU': list(delta_rscu.values())
    })
    df2.to_csv(f"{species}_Delta_RSCU.csv", index=False)

    print(f"✅ Processed {species}: saved RSCU and ΔRSCU")
