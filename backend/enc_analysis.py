import os
import csv
import glob
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
from Bio import SeqIO
from Bio.Data import CodonTable
from collections import Counter, defaultdict

# ----- CONFIGURATION ----- #
species_colors = {
    "Amaranthus_albus": "blue",
    "Amaranthus_blitoides": "green",
    "Amaranthus_blitum": "red",
    "Amaranthus_capensis": "purple",
    "Amaranthus_caudatus": "orange",
    "Amaranthus_crispus": "cyan",
    "Amaranthus_cruentus": "magenta",
    "Amaranthus_deflexus": "brown",
    "Amaranthus_hybridus": "pink",
    "Amaranthus_hypochondriacus": "lime",
    "Amaranthus_powellii": "teal",
    "Amaranthus_retroflexus": "yellow",
    "Amaranthus_roxburghianus": "violet",
    "Amaranthus_spinosus": "gold",
    "Amaranthus_standleyanus": "darkgreen",
    "Amaranthus_tricolor": "navy",
    "Amaranthus_tuberculatus": "darkred",
    "Amaranthus_viridis": "olive",
}

standard_table = CodonTable.unambiguous_dna_by_name["Standard"]
stop_codons = set(standard_table.stop_codons)
codon_to_aa = {codon: aa for codon, aa in standard_table.forward_table.items()}

# ----- CORE FUNCTIONS ----- #
def compute_codon_counts(seq):
    seq = seq.upper().strip()
    if len(seq) >= 3 and seq[-3:] in stop_codons:
        seq = seq[:-3]
    counts = Counter()
    for i in range(0, len(seq), 3):
        codon = seq[i:i+3]
        if len(codon) == 3 and codon in codon_to_aa:
            counts[codon] += 1
    return counts

def compute_ENC_for_gene(codon_counts):
    group_Fs = defaultdict(list)
    amino_acids = set(codon_to_aa.values()) - {"M", "W"}
    for aa in amino_acids:
        codons = [codon for codon, a in codon_to_aa.items() if a == aa]
        if len(codons) < 2:
            continue
        total = sum(codon_counts[codon] for codon in codons)
        if total == 0:
            continue
        sum_sq = sum((codon_counts[codon] / total) ** 2 for codon in codons)
        F = (total * sum_sq - 1) / (total - 1) if total > 1 else 1
        group_Fs[len(codons)].append(F)

    F2 = np.mean(group_Fs[2]) if group_Fs[2] else 1
    F3 = np.mean(group_Fs[3]) if group_Fs[3] else 1
    F4 = np.mean(group_Fs[4]) if group_Fs[4] else 1
    F6 = np.mean(group_Fs[6]) if group_Fs[6] else 1

    ENC = 2 + 9/F2 + 1/F3 + 5/F4 + 3/F6
    return min(ENC, 61)

def compute_gc3s_excluding(seq):
    seq = seq.upper().strip()
    if len(seq) >= 3 and seq[-3:] in stop_codons:
        seq = seq[:-3]
    codons = [seq[i:i+3] for i in range(0, len(seq), 3) if len(seq[i:i+3]) == 3]
    valid_codons = []
    gc3_count = 0
    for codon in codons:
        aa = codon_to_aa.get(codon, None)
        if aa is None or aa in ["M", "W"]:
            continue
        valid_codons.append(codon)
        if codon[2] in "GC":
            gc3_count += 1
    return (gc3_count / len(valid_codons)) * 100 if valid_codons else 0

def standard_ENC_curve(gc3s_percent):
    gc3s_frac = gc3s_percent / 100
    if gc3s_frac in [0, 1]:
        return 61
    return 2 + 29 / (gc3s_frac**2 + (1 - gc3s_frac)**2)

# ----- ANALYSIS PER SPECIES ----- #
def process_species_file(fasta_file, output_dir="."):
    species = os.path.basename(fasta_file).replace("_valid.fasta", "")
    gene_data = []

    for record in SeqIO.parse(fasta_file, "fasta"):
        gene_id = record.id
        seq = str(record.seq)
        counts = compute_codon_counts(seq)
        ENC_obs = compute_ENC_for_gene(counts)
        gc3s_percent = compute_gc3s_excluding(seq)
        ENC_exp = standard_ENC_curve(gc3s_percent)
        ENCradio = (ENC_exp - ENC_obs) / ENC_exp if ENC_exp else None

        gene_data.append({
            "Gene_ID": gene_id,
            "ENC_obs": ENC_obs,
            "GC3s": gc3s_percent,
            "ENC_exp": ENC_exp,
            "ENCradio": ENCradio
        })

    csv_filename = f"{output_dir}/{species}_ENC_data.csv"
    with open(csv_filename, "w", newline="") as csvfile:
        writer = csv.writer(csvfile)
        writer.writerow(["Gene_ID", "ENC_obs", "GC3s", "ENC_exp", "ENCradio"])
        for gene in gene_data:
            writer.writerow([
                gene["Gene_ID"],
                f"{gene['ENC_obs']:.2f}",
                f"{gene['GC3s']:.2f}",
                f"{gene['ENC_exp']:.2f}",
                f"{gene['ENCradio']:.2f}" if gene["ENCradio"] is not None else "NA"
            ])
    print(f"Saved ENC data for {species} to {csv_filename}")

    x_vals = np.array([gene["GC3s"] for gene in gene_data])
    y_vals = np.array([gene["ENC_obs"] for gene in gene_data])

    plt.figure(figsize=(8, 6))
    color = species_colors.get(species, "black")
    plt.scatter(x_vals, y_vals, color=color, alpha=0.8, s=50, edgecolors='black', label=species)

    x_curve = np.linspace(0.01, 99, 100)
    y_curve = np.array([standard_ENC_curve(x) for x in x_curve])
    plt.plot(x_curve, y_curve, color="black", linestyle="-", label="Expected ENC")

    plt.xlabel("GC3s (%)")
    plt.ylabel("ENC")
    plt.title(f"ENC-GC3s Plot for {species}")
    plt.legend()

    plot_filename = f"{output_dir}/{species}_ENC_GC3s_plot.png"
    plt.savefig(plot_filename, dpi=300)
    plt.close()
    print(f"Saved ENC-GC3s plot for {species} to {plot_filename}")

# ----- FINAL DISTRIBUTION CHART ----- #
def generate_combined_frequency_plot(output_dir="."):
    bins = np.array([-0.25, -0.15, -0.05, 0.05, 0.15, 0.25])
    bin_labels = [f"{bins[i]:.2f} ~ {bins[i+1]:.2f}" for i in range(len(bins) - 1)]
    enc_distribution = pd.DataFrame(columns=bin_labels)

    csv_files = glob.glob(os.path.join(output_dir, "*_ENC_data.csv"))
    for file in csv_files:
        species = os.path.basename(file).replace("_ENC_data.csv", "").replace("_", " ")
        df = pd.read_csv(file)

        if "ENCradio" not in df.columns:
            print(f"Skipping {file} — missing 'ENCradio' column.")
            continue

        df["ENC_bin"] = pd.cut(df["ENCradio"], bins=bins, labels=bin_labels, include_lowest=True)
        bin_counts = df["ENC_bin"].value_counts().reindex(bin_labels, fill_value=0)
        enc_distribution.loc[species] = bin_counts

    enc_distribution.to_csv(f"{output_dir}/Amaranthus_ENC_Frequency_Distribution.csv")
    print("Saved: Amaranthus_ENC_Frequency_Distribution.csv")

    fig, ax = plt.subplots(figsize=(12, 6))
    bar_width = 0.045
    x = np.arange(len(bin_labels))
    species_list = sorted(enc_distribution.index)

    for i, species in enumerate(species_list):
        species_italic = rf"$\it{{{species}}}$"
        ax.bar(
            x + i * bar_width,
            enc_distribution.loc[species],
            width=bar_width,
            label=species_italic,
            color=species_colors.get(species.replace(" ", "_"), "gray"),
            edgecolor="black"
        )

    ax.set_xlabel("ENC Ratio Ranges")
    ax.set_ylabel("Frequency")
    ax.set_title("Distribution of ENC Frequency in Amaranthus Species")
    ax.set_xticks(x + (len(species_list) / 2) * bar_width)
    ax.set_xticklabels(bin_labels)
    ax.grid(axis="y", linestyle="--", alpha=0.6)
    ax.legend(title="Species", bbox_to_anchor=(1.02, 1), loc="upper left")
    plt.tight_layout()
    plt.savefig(f"{output_dir}/Amaranthus_ENC_Frequency_Distribution_Final.png", dpi=600)
    plt.savefig(f"{output_dir}/Amaranthus_ENC_Frequency_Distribution_Final.pdf")
    plt.close()
    print("Saved ENC Frequency Distribution Plot")

# ----- MAIN PIPELINE ----- #
def run_enc_analysis_pipeline(input_dir="."):
    fasta_files = glob.glob(os.path.join(input_dir, "*_valid.fasta"))
    for fasta_file in fasta_files:
        process_species_file(fasta_file, output_dir=input_dir)
    generate_combined_frequency_plot(output_dir=input_dir)

if __name__ == "__main__":
    run_enc_analysis_pipeline()