import pandas as pd
import prince
import matplotlib.pyplot as plt
from matplotlib.ticker import MultipleLocator
import os
import numpy as np

# === Load codon usage matrix with species ===
df = pd.read_csv("codon_usage_matrix.csv", index_col=0)

# Separate species column
species_info = df["Species"]
df = df.drop(columns=["Species"])

# Normalize codon counts per gene to relative frequency
df_rel = df.div(df.sum(axis=1), axis=0)
df_rel["Species"] = species_info

# Output directory for styled plots
os.makedirs("COA_Plots_Styled", exist_ok=True)

# Loop through each species
for species in df_rel["Species"].unique():
    subset = df_rel[df_rel["Species"] == species].drop(columns=["Species"])

    if len(subset) < 3:
        print(f"Skipping {species} — not enough genes for COA.")
        continue

    coa = prince.CA(n_components=2, n_iter=10, random_state=42)
    try:
        coa = coa.fit(subset)
        coords = coa.row_coordinates(subset)

        # Calculate variance explained manually
        variances = coords.var(axis=0)
        total_var = variances.sum()
        var1 = round((variances[0] / total_var) * 100, 1)
        var2 = round((variances[1] / total_var) * 100, 1)

    except Exception as e:
        print(f"COA failed for {species}: {e}")
        continue

    # === Plot ===
    fig, ax = plt.subplots(figsize=(5, 5))

    # Add species name as title
    ax.set_title(species, fontsize=12, fontweight='bold', pad=12)

    ax.scatter(coords[0], coords[1], color="green", s=40)

    # Center axis at zero
    ax.spines["left"].set_position("zero")
    ax.spines["bottom"].set_position("zero")
    ax.spines["top"].set_color("none")
    ax.spines["right"].set_color("none")

    # Ticks and limits
    ax.set_xlim(-1, 1)
    ax.set_ylim(-1, 1)
    ax.set_xticks(np.round(np.arange(-1, 1.1, 0.2), 2))
    ax.set_yticks(np.round(np.arange(-1, 1.1, 0.2), 2))
    ax.xaxis.set_major_locator(MultipleLocator(0.2))
    ax.yaxis.set_major_locator(MultipleLocator(0.2))

    # X-axis label (slightly above axis line)
    ax.text(0.5, -0.08, f"Axis 1 ({var1}%)", transform=ax.transAxes,
            ha='center', va='top', fontsize=11)

    # Y-axis label (rotated, to the left)
    ax.text(-0.10, 0.5, f"Axis 2 ({var2}%)", transform=ax.transAxes,
            ha='right', va='center', fontsize=11, rotation=90)

    # === Save Plot and Coordinates ===
    safe_name = species.replace(" ", "_")
    plt.tight_layout()
    plt.savefig(f"COA_Plots_Styled/{safe_name}_COA_plot_styled.png", dpi=300)
    plt.close()

    coords.to_csv(f"COA_Plots_Styled/{safe_name}_COA_coordinates.csv")
    print(f"Saved COA plot and coordinates for {species}")
