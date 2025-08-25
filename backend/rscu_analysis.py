import os
import numpy as np
import pandas as pd
from Bio import SeqIO
from collections import defaultdict, Counter
from Bio.Data import CodonTable
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt

# Codon table setup
standard_table = CodonTable.unambiguous_dna_by_name["Standard"]
stop_codons = set(standard_table.stop_codons)
codon_to_aa = {codon: aa for codon, aa in standard_table.forward_table.items()}
aa_to_codons = defaultdict(list)
for codon, aa in codon_to_aa.items():
    aa_to_codons[aa].append(codon)

def compute_codon_counts(seq):
    """Compute codon counts for a CDS sequence."""
    seq = seq.upper().strip()
    if len(seq) >= 3 and seq[-3:] in stop_codons:
        seq = seq[:-3]
    counts = Counter()
    for i in range(0, len(seq), 3):
        codon = seq[i:i+3]
        if len(codon) == 3 and codon in codon_to_aa:
            counts[codon] += 1
    return counts

def compute_RSCU(codon_counts):
    """Compute RSCU values from codon counts."""
    rscu = {}
    for aa, codons in aa_to_codons.items():
        total = sum(codon_counts[c] for c in codons)
        n = len(codons)
        for c in codons:
            obs = codon_counts[c]
            exp = total / n if total > 0 else 0
            rscu[c] = obs / exp if exp > 0 else 0
    return rscu

def compute_ENC(codon_counts):
    """Compute Effective Number of Codons (ENC)."""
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

def average_rscu(gene_group):
    """Average RSCU values across a group of genes."""
    codon_vals = defaultdict(list)
    for gene in gene_group:
        for codon, val in gene['rscu'].items():
            codon_vals[codon].append(val)
    return {c: np.mean(v) for c, v in codon_vals.items()}

def get_high_frequency_codons(rscu, threshold=1.0):
    """Return codons with RSCU >= threshold."""
    return sorted([codon for codon, val in rscu.items() if val >= threshold])

def get_optimal_codons(gene_data, high_thresh=0.08, rscu_high_thresh=1):
    """Identify optimal codons based on high vs low expression genes."""
    if not gene_data:
        return []
    
    n = len(gene_data)
    sorted_genes = sorted(gene_data, key=lambda x: x['ENC'])
    top_n = max(1, int(0.1 * n))
    high_expr = sorted_genes[:top_n]
    low_expr = sorted_genes[-top_n:]
    
    rscu_high = average_rscu(high_expr)
    rscu_low = average_rscu(low_expr)
    
    DRSCU = {}
    for codon in codon_to_aa.keys():
        DRSCU[codon] = rscu_high.get(codon, 0) - rscu_low.get(codon, 0)
    
    optimal = sorted([codon for codon in codon_to_aa.keys() 
                      if DRSCU.get(codon, 0) > high_thresh and rscu_high.get(codon, 0) > rscu_high_thresh])
    return optimal

def process_rscu_analysis(fasta_file):
    """
    Main function to process RSCU analysis for a single FASTA file.
    Returns multiple output files and data.
    """
    # Get species name
    species = os.path.basename(fasta_file).replace('_filtered.fasta', '').replace('_valid.fasta', '').replace('.fasta', '').replace('.txt', '')
    
    # Process all genes in the file
    gene_data = []
    overall_counts = Counter()
    num_genes = 0
    
    for record in SeqIO.parse(fasta_file, "fasta"):
        num_genes += 1
        seq = str(record.seq)
        counts = compute_codon_counts(seq)
        rscu = compute_RSCU(counts)
        enc = compute_ENC(counts)
        gene_data.append({'rscu': rscu, 'ENC': enc})
        overall_counts.update(counts)
    
    if not gene_data:
        return None
    
    # Calculate overall species RSCU
    overall_rscu = compute_RSCU(overall_counts)
    
    # Get high frequency and optimal codons
    high_freq_codons = get_high_frequency_codons(overall_rscu, threshold=1.0)
    optimal_codons = get_optimal_codons(gene_data, high_thresh=0.08, rscu_high_thresh=1)
    
    # Calculate high and low expression group RSCUs
    n = len(gene_data)
    sorted_genes = sorted(gene_data, key=lambda x: x['ENC'])
    top_n = max(1, int(0.1 * n))
    high_expr = sorted_genes[:top_n]
    low_expr = sorted_genes[-top_n:]
    
    rscu_high = average_rscu(high_expr)
    rscu_low = average_rscu(low_expr)
    delta_rscu = {codon: rscu_high.get(codon, 0) - rscu_low.get(codon, 0) for codon in codon_to_aa}
    
    # Create output data
    results = {
        'species': species,
        'num_genes': num_genes,
        'high_freq_codons': high_freq_codons,
        'optimal_codons': optimal_codons,
        'rscu_high': rscu_high,
        'delta_rscu': delta_rscu,
        'overall_rscu': overall_rscu
    }
    
    return results

def create_rscu_visualizations(results):
    """Create RSCU visualization plots."""
    species = results['species']
    rscu_high = results['rscu_high']
    delta_rscu = results['delta_rscu']
    
    # Create figure with subplots
    fig, ((ax1, ax2), (ax3, ax4)) = plt.subplots(2, 2, figsize=(16, 12))
    fig.suptitle(f'RSCU Analysis Results for {species}', fontsize=16, fontweight='bold')
    
    # Plot 1: RSCU High Expression Genes
    codons = list(rscu_high.keys())
    values = list(rscu_high.values())
    colors = ['red' if v >= 1.0 else 'blue' for v in values]
    
    ax1.bar(range(len(codons)), values, color=colors, alpha=0.7)
    ax1.set_title('RSCU Values (High Expression Genes)', fontweight='bold')
    ax1.set_ylabel('RSCU Value')
    ax1.set_xlabel('Codons')
    ax1.axhline(y=1.0, color='black', linestyle='--', alpha=0.5)
    ax1.set_xticks(range(len(codons)))
    ax1.set_xticklabels(codons, rotation=45, ha='right', fontsize=8)
    ax1.grid(True, alpha=0.3)
    
    # Plot 2: Delta RSCU
    delta_values = list(delta_rscu.values())
    colors = ['green' if v > 0.08 else 'orange' if v > 0 else 'red' for v in delta_values]
    
    ax2.bar(range(len(codons)), delta_values, color=colors, alpha=0.7)
    ax2.set_title('Δ RSCU (High - Low Expression)', fontweight='bold')
    ax2.set_ylabel('Δ RSCU Value')
    ax2.set_xlabel('Codons')
    ax2.axhline(y=0.08, color='black', linestyle='--', alpha=0.5)
    ax2.axhline(y=0, color='black', linestyle='-', alpha=0.3)
    ax2.set_xticks(range(len(codons)))
    ax2.set_xticklabels(codons, rotation=45, ha='right', fontsize=8)
    ax2.grid(True, alpha=0.3)
    
    # Plot 3: High Frequency Codons (RSCU >= 1.0)
    high_freq = results['high_freq_codons']
    if high_freq:
        high_freq_values = [rscu_high[c] for c in high_freq]
        ax3.bar(range(len(high_freq)), high_freq_values, color='red', alpha=0.7)
        ax3.set_title(f'High Frequency Codons (n={len(high_freq)})', fontweight='bold')
        ax3.set_ylabel('RSCU Value')
        ax3.set_xlabel('High Frequency Codons')
        ax3.set_xticks(range(len(high_freq)))
        ax3.set_xticklabels(high_freq, rotation=45, ha='right')
        ax3.grid(True, alpha=0.3)
    else:
        ax3.text(0.5, 0.5, 'No high frequency codons\n(RSCU ≥ 1.0)', 
                ha='center', va='center', transform=ax3.transAxes, fontsize=12)
        ax3.set_title('High Frequency Codons', fontweight='bold')
    
    # Plot 4: Optimal Codons
    optimal = results['optimal_codons']
    if optimal:
        optimal_rscu_values = [rscu_high[c] for c in optimal]
        optimal_delta_values = [delta_rscu[c] for c in optimal]
        
        ax4.scatter(optimal_rscu_values, optimal_delta_values, color='purple', s=60, alpha=0.7)
        for i, codon in enumerate(optimal):
            ax4.annotate(codon, (optimal_rscu_values[i], optimal_delta_values[i]), 
                        xytext=(5, 5), textcoords='offset points', fontsize=8)
        ax4.set_title(f'Optimal Codons (n={len(optimal)})', fontweight='bold')
        ax4.set_xlabel('RSCU (High Expression)')
        ax4.set_ylabel('Δ RSCU')
        ax4.axhline(y=0.08, color='black', linestyle='--', alpha=0.5)
        ax4.axvline(x=1.0, color='black', linestyle='--', alpha=0.5)
        ax4.grid(True, alpha=0.3)
    else:
        ax4.text(0.5, 0.5, 'No optimal codons found\n(ΔRSCU > 0.08 & RSCU > 1.0)', 
                ha='center', va='center', transform=ax4.transAxes, fontsize=12)
        ax4.set_title('Optimal Codons', fontweight='bold')
    
    plt.tight_layout()
    return fig

def save_rscu_data_files(results, output_dir):
    """Save RSCU data to CSV files."""
    species = results['species']
    
    # Save RSCU High expression data
    rscu_high_df = pd.DataFrame({
        'Codon': list(results['rscu_high'].keys()),
        'Amino_Acid': [codon_to_aa[c] for c in results['rscu_high'].keys()],
        f'{species}_RSCU_High': list(results['rscu_high'].values())
    })
    rscu_high_file = os.path.join(output_dir, f"{species}_RSCU_high.csv")
    rscu_high_df.to_csv(rscu_high_file, index=False)
    
    # Save Delta RSCU data
    delta_rscu_df = pd.DataFrame({
        'Codon': list(results['delta_rscu'].keys()),
        'Amino_Acid': [codon_to_aa[c] for c in results['delta_rscu'].keys()],
        f'{species}_Delta_RSCU': list(results['delta_rscu'].values())
    })
    delta_rscu_file = os.path.join(output_dir, f"{species}_Delta_RSCU.csv")
    delta_rscu_df.to_csv(delta_rscu_file, index=False)
    
    # Save summary table
    summary_df = pd.DataFrame({
        'Species': [species],
        'Num_Genes': [results['num_genes']],
        'High_Freq_Codons_Count': [len(results['high_freq_codons'])],
        'High_Freq_Codons': [', '.join(results['high_freq_codons'])],
        'Optimal_Codons_Count': [len(results['optimal_codons'])],
        'Optimal_Codons': [', '.join(results['optimal_codons'])]
    })
    summary_file = os.path.join(output_dir, f"{species}_RSCU_summary.csv")
    summary_df.to_csv(summary_file, index=False)
    
    return {
        'rscu_high_file': rscu_high_file,
        'delta_rscu_file': delta_rscu_file,
        'summary_file': summary_file
    }
