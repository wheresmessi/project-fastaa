from Bio import SeqIO
from collections import Counter
import pandas as pd
import glob
import os

# List of 61 sense codons (excluding stop codons)
codon_table = [a + b + c for a in "ATGC" for b in "ATGC" for c in "ATGC"]
stop_codons = {"TAA", "TAG", "TGA"}
codon_table = [c for c in codon_table if c not in stop_codons]

# Store gene-level codon counts
codon_usage_rows = []

# Process each FASTA/TXT file
for fasta in sorted(glob.glob("*_valid.fasta") + glob.glob("*_valid.fa") + glob.glob("*_valid.txt")):
    species = os.path.basename(fasta).replace("_valid.fasta", "").replace("_valid.fa", "").replace("_valid.txt", "").replace("_", " ")
    
    for record in SeqIO.parse(fasta, "fasta"):
        gene_id = record.id
        seq = str(record.seq).upper()

        # Extract codons (3-mer sliding)
        codons = [seq[i:i+3] for i in range(0, len(seq)-2, 3)]
        codons = [c for c in codons if len(c) == 3 and c not in stop_codons]

        # Count codons
        codon_count = Counter(codons)
        row = {codon: codon_count.get(codon, 0) for codon in codon_table}
        row["Gene ID"] = gene_id
        row["Species"] = species
        codon_usage_rows.append(row)

# Create DataFrame
df = pd.DataFrame(codon_usage_rows)
df = df.set_index("Gene ID")
df.to_csv("codon_usage_matrix.csv")

print("Codon usage matrix generated: codon_usage_matrix.csv")
