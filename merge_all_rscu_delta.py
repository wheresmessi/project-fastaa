# Save this as merge_all_rscu_delta.py
import glob
import pandas as pd

# Load and merge all RSCU_high
rscu_files = sorted(glob.glob("*_RSCU_high.csv"))
df_merged = None

for file in rscu_files:
    df = pd.read_csv(file)
    if df_merged is None:
        df_merged = df
    else:
        df_merged = pd.merge(df_merged, df, on=["Codon", "Amino acid"], how="outer")

# Load and merge all Delta_RSCU
delta_files = sorted(glob.glob("*_Delta_RSCU.csv"))
for file in delta_files:
    df = pd.read_csv(file)
    df_merged = pd.merge(df_merged, df, on=["Codon", "Amino acid"], how="outer")

# Reorder columns
cols = ['Amino acid', 'Codon'] + [c for c in df_merged.columns if c not in ['Amino acid', 'Codon']]
df_merged = df_merged[cols]

# Save final formatted file
df_merged.to_csv("Formatted_RSCU_DeltaRSCU.csv", index=False)
print("✅ Final file saved: Formatted_RSCU_DeltaRSCU.csv")
