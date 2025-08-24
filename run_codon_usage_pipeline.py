import os
import sys
import glob
import shutil
import subprocess
from datetime import datetime

def log(msg):
    print(f"[{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}] {msg}")

def safe_mkdir(path):
    if not os.path.exists(path):
        os.makedirs(path)

def run_script(script, args, cwd=None):
    log(f"Running: {script} {' '.join(args)}")
    try:
        result = subprocess.run(
            [sys.executable, script] + args,
            cwd=cwd,
            capture_output=True,
            text=True,
            check=True
        )
        log(f"Output:\n{result.stdout}")
        return True
    except subprocess.CalledProcessError as e:
        log(f"ERROR in {script}: {e.stderr}")
        return False

def copy_files(pattern, dest_folder):
    for f in glob.glob(pattern):
        shutil.copy2(f, dest_folder)

def main(input_folder):
    # Setup output folders
    results_dir = os.path.abspath("results")
    coa_dir = os.path.join(results_dir, "coa")
    optimal_dir = os.path.join(results_dir, "optimal_codons")
    safe_mkdir(results_dir)
    safe_mkdir(coa_dir)
    safe_mkdir(optimal_dir)

    # Step 1: Gather input files
    fasta_files = glob.glob(os.path.join(input_folder, "*.fasta")) + glob.glob(os.path.join(input_folder, "*.fa")) + glob.glob(os.path.join(input_folder, "*.txt"))
    if not fasta_files:
        log("No valid FASTA or TXT files found in input folder.")
        sys.exit(1)
    log(f"Found {len(fasta_files)} input files.")

    # Step 2: COA Pipeline
    log("=== COA Pipeline ===")
    # Copy input files to working dir if needed
    for f in fasta_files:
        shutil.copy2(f, os.getcwd())
    if run_script("generate_codon_usage_matrix.py", []):
        log("Codon usage matrix generated.")
        if run_script("run_species_wise_coa_final.py", []):
            log("COA plots and coordinates generated.")
            # Move COA outputs to results/coa/
            copy_files("COA_Plots_Styled/*", coa_dir)
            copy_files("codon_usage_matrix.csv", coa_dir)
        else:
            log("COA step failed.")
    else:
        log("Codon usage matrix generation failed.")

    # Step 3: Optimal Codons Pipeline
    log("=== Optimal Codons Pipeline ===")
    if run_script("generate_species_rscu_delta.py", []):
        log("Species RSCU and ΔRSCU files generated.")
        if run_script("merge_all_rscu_delta.py", []):
            log("Merged RSCU and ΔRSCU file generated.")
            copy_files("*_RSCU_high.csv", optimal_dir)
            copy_files("*_Delta_RSCU.csv", optimal_dir)
            copy_files("Formatted_RSCU_DeltaRSCU.csv", optimal_dir)
        else:
            log("Merging RSCU/ΔRSCU files failed.")
    else:
        log("Species RSCU/ΔRSCU generation failed.")

    # Step 4: Codon Usage Summary
    log("=== Codon Usage Summary ===")
    if run_script("summary_codon_usage.py", []):
        log("Codon usage summary generated.")
        copy_files("codon_usage_table_summary.csv", optimal_dir)
    else:
        log("Codon usage summary step failed.")

    log("=== Pipeline Complete ===")
    log(f"Results organized in: {results_dir}")

if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("Usage: python run_codon_usage_pipeline.py <input_folder>")
        sys.exit(1)
    main(sys.argv[1])