from flask import Flask, request, jsonify, send_file
from werkzeug.utils import secure_filename
from flask_cors import CORS
import os
from filter_valid_cds import filter_fasta
from Bio import SeqIO
import io
from collections import Counter
import matplotlib
matplotlib.use('Agg')  # Use non-GUI backend for server
import matplotlib.pyplot as plt
import numpy as np
import csv
import tempfile
from enc_analysis import process_species_file, generate_combined_frequency_plot
import zipfile
import base64
from rscu_analysis import process_rscu_analysis, create_rscu_visualizations, save_rscu_data_files

app = Flask(__name__)
CORS(app)
UPLOAD_FOLDER = 'uploads'
FILTERED_FOLDER = 'filtered'
os.makedirs(UPLOAD_FOLDER, exist_ok=True)
os.makedirs(FILTERED_FOLDER, exist_ok=True)

species_colors = {
    "Panicum_miliaceum": "blue",
    "Panicum_sumatrense": "green",
    "Paspalum_scrobiculatum": "red",
    "Pennisetum_glaucum": "purple",
    "Setaria_italica": "orange",
    "Sorghum_bicolor": "cyan",
    "Echinochloa_esculenta": "magenta",
    "Eleusine_coracana": "brown",
}

@app.route('/upload', methods=['POST'])
def upload_fasta():
    if 'file' not in request.files:
        return jsonify({"success": False, "message": "No file uploaded"}), 400

    file = request.files['file']
    filename = secure_filename(file.filename)
    input_path = os.path.join(UPLOAD_FOLDER, filename)
    file.save(input_path)

    output_path = os.path.join(FILTERED_FOLDER, f"{filename.rsplit('.', 1)[0]}_filtered.fasta")

    try:
        result = filter_fasta(input_path, output_path)
        result.update({"success": True, "message": "File processed successfully"})
        return jsonify(result)
    except Exception as e:
        return jsonify({"success": False, "message": str(e)}), 500

@app.route('/health', methods=['GET'])
def health_check():
    return "Backend is healthy", 200

def calculate_gc(seq):
    seq = seq.upper()
    gc_count = seq.count('G') + seq.count('C')
    total = len(seq)
    return (gc_count / total * 100) if total > 0 else 0

def calculate_gc_codon_positions(seq):
    seq = seq.upper()
    codons = [seq[i:i+3] for i in range(0, len(seq), 3) if len(seq[i:i+3]) == 3]
    total_codons = len(codons)
    if total_codons == 0:
        return (0, 0, 0)
    gc1 = sum(1 for codon in codons if codon[0] in "GC")
    gc2 = sum(1 for codon in codons if codon[1] in "GC")
    gc3 = sum(1 for codon in codons if codon[2] in "GC")
    return (gc1 / total_codons * 100, gc2 / total_codons * 100, gc3 / total_codons * 100)

@app.route('/analyze/gc', methods=['POST'])
def analyze_gc():
    data = request.get_json()
    filtered_path = data.get('filtered_path')
    if not filtered_path or not os.path.exists(filtered_path):
        return jsonify({"success": False, "message": "Filtered file not found"}), 400

    records = list(SeqIO.parse(filtered_path, "fasta"))
    num_cds = len(records)
    overall_gc_list, gc1_list, gc2_list, gc3_list = [], [], [], []

    for record in records:
        seq = str(record.seq)
        overall_gc_list.append(calculate_gc(seq))
        gc1, gc2, gc3 = calculate_gc_codon_positions(seq)
        gc1_list.append(gc1)
        gc2_list.append(gc2)
        gc3_list.append(gc3)

    avg_overall_gc = sum(overall_gc_list) / len(overall_gc_list) if overall_gc_list else 0
    avg_gc1 = sum(gc1_list) / len(gc1_list) if gc1_list else 0
    avg_gc2 = sum(gc2_list) / len(gc2_list) if gc2_list else 0
    avg_gc3 = sum(gc3_list) / len(gc3_list) if gc3_list else 0

    # Prepare CSV in memory
    csv_output = io.StringIO()
    csv_output.write("Num_CDS,Overall_GC%,GC1%,GC2%,GC3%\n")
    csv_output.write(f"{num_cds},{avg_overall_gc:.2f},{avg_gc1:.2f},{avg_gc2:.2f},{avg_gc3:.2f}\n")
    csv_output.seek(0)

    return jsonify({
        "success": True,
        "num_cds": num_cds,
        "avg_overall_gc": avg_overall_gc,
        "avg_gc1": avg_gc1,
        "avg_gc2": avg_gc2,
        "avg_gc3": avg_gc3,
        "csv": csv_output.getvalue()
    })

def analyze_nucleotide_composition(file):
    overall_counts = Counter()
    third_counts = Counter()
    total_aa = 0

    for record in SeqIO.parse(file, "fasta"):
        seq = str(record.seq).upper()
        overall_counts.update(seq)
        if len(seq) >= 3 and seq[-3:] in ["TAA", "TAG", "TGA"]:
            aa_length = (len(seq) // 3) - 1
        else:
            aa_length = len(seq) // 3
        total_aa += aa_length
        codons = [seq[i:i+3] for i in range(0, len(seq), 3) if len(seq[i:i+3]) == 3]
        for codon in codons:
            third_counts[codon[2]] += 1

    bases = ['A', 'T', 'C', 'G']
    overall_total = sum(overall_counts[base] for base in bases)
    overall_percentages = {
        base: (overall_counts[base] / overall_total * 100) if overall_total > 0 else 0
        for base in bases
    }
    third_total = sum(third_counts[base] for base in bases)
    third_percentages = {
        base: (third_counts[base] / third_total * 100) if third_total > 0 else 0
        for base in bases
    }
    return overall_counts, overall_percentages, third_counts, third_percentages, total_aa

@app.route('/analyze/nucleotide', methods=['POST'])
def analyze_nucleotide():
    data = request.get_json()
    filtered_path = data.get('filtered_path')
    if not filtered_path or not os.path.exists(filtered_path):
        return jsonify({"success": False, "message": "Filtered file not found"}), 400

    overall_counts, overall_percentages, third_counts, third_percentages, total_aa = analyze_nucleotide_composition(filtered_path)
    # Prepare CSV
    csv_header = "A_count,T_count,C_count,G_count,A%,T%,C%,G%,A3_count,T3_count,C3_count,G3_count,A3%,T3%,C3%,G3%,L_aa"
    csv_row = (
        f"{overall_counts['A']},{overall_counts['T']},{overall_counts['C']},{overall_counts['G']},"
        f"{overall_percentages['A']:.2f},{overall_percentages['T']:.2f},{overall_percentages['C']:.2f},{overall_percentages['G']:.2f},"
        f"{third_counts['A']},{third_counts['T']},{third_counts['C']},{third_counts['G']},"
        f"{third_percentages['A']:.2f},{third_percentages['T']:.2f},{third_percentages['C']:.2f},{third_percentages['G']:.2f},"
        f"{total_aa}"
    )
    csv = csv_header + "\n" + csv_row

    # Prepare table data for frontend
    table_data = {
        "A_count": overall_counts['A'],
        "T_count": overall_counts['T'],
        "C_count": overall_counts['C'],
        "G_count": overall_counts['G'],
        "A%": f"{overall_percentages['A']:.2f}",
        "T%": f"{overall_percentages['T']:.2f}",
        "C%": f"{overall_percentages['C']:.2f}",
        "G%": f"{overall_percentages['G']:.2f}",
        "A3_count": third_counts['A'],
        "T3_count": third_counts['T'],
        "C3_count": third_counts['C'],
        "G3_count": third_counts['G'],
        "A3%": f"{third_percentages['A']:.2f}",
        "T3%": f"{third_percentages['T']:.2f}",
        "C3%": f"{third_percentages['C']:.2f}",
        "G3%": f"{third_percentages['G']:.2f}",
        "L_aa": total_aa
    }

    return jsonify({
        "success": True,
        "csv": csv,
        "table_data": table_data
    })

def compute_PR2_ratios(seq):
    seq = seq.upper().strip()
    codons = [seq[i:i+3] for i in range(0, len(seq), 3) if len(seq[i:i+3]) == 3]
    if not codons:
        return None
    A3 = T3 = G3 = C3 = 0
    for codon in codons:
        base = codon[2]
        if base == 'A':
            A3 += 1
        elif base == 'T':
            T3 += 1
        elif base == 'G':
            G3 += 1
        elif base == 'C':
            C3 += 1
    if (A3 + T3) == 0 or (G3 + C3) == 0:
        return None
    A_ratio = A3 / (A3 + T3)
    G_ratio = G3 / (G3 + C3)
    return A_ratio, G_ratio

@app.route('/analyze/pr2', methods=['POST'])
def analyze_pr2():
    data = request.get_json()
    filtered_path = data.get('filtered_path')
    if not filtered_path or not os.path.exists(filtered_path):
        return jsonify({"success": False, "message": "Filtered file not found"}), 400

    # Use filename (without extension) as species name
    species = os.path.basename(filtered_path).replace("_filtered.fasta", "")
    gene_results = []

    for record in SeqIO.parse(filtered_path, "fasta"):
        gene_id = record.id
        seq = str(record.seq)
        if len(seq) >= 3 and seq[-3:] in ["TAA", "TAG", "TGA"]:
            seq = seq[:-3]
        ratios = compute_PR2_ratios(seq)
        if ratios is not None:
            gene_results.append((gene_id, ratios[0], ratios[1]))

    if not gene_results:
        return jsonify({"success": False, "message": "No valid CDS for PR2 plot"}), 400

    # Save CSV (optional, for download)
    csv_output = io.StringIO()
    writer = csv.writer(csv_output)
    writer.writerow(["Gene_ID", "A_ratio", "G_ratio"])
    for gene_id, A_ratio, G_ratio in gene_results:
        writer.writerow([gene_id, f"{A_ratio:.2f}", f"{G_ratio:.2f}"])
    csv_output.seek(0)

    # Prepare arrays for plotting
    A_ratios = np.array([x[1] for x in gene_results])
    G_ratios = np.array([x[2] for x in gene_results])

    # Create the scatter plot
    plt.figure(figsize=(8, 6))
    color = species_colors.get(species, "black")
    plt.scatter(G_ratios, A_ratios, color=color, alpha=0.6, label=species)
    plt.axhline(0.5, color="black", linestyle="-")
    plt.axvline(0.5, color="black", linestyle="-")
    plt.xlim(0, 1)
    plt.ylim(0, 1)
    plt.xlabel("G3/(G3 + C3)")
    plt.ylabel("A3/(A3 + T3)")
    plt.title(f"PR2 Plot for {species}")
    plt.legend()

    # Save plot to a BytesIO buffer
    img_buf = io.BytesIO()
    plt.savefig(img_buf, format='png', dpi=150)
    plt.close()
    img_buf.seek(0)

    # Return both the plot (as bytes) and the CSV (as string)
    return send_file(
        img_buf,
        mimetype='image/png',
        as_attachment=True,
        download_name=f"{species}_PR2_plot.png"
    )

@app.route('/analyze/enc', methods=['POST'])
def analyze_enc():
    data = request.get_json()
    filtered_path = data.get('filtered_path')
    if not filtered_path or not os.path.exists(filtered_path):
        return jsonify({"success": False, "message": "Filtered file not found"}), 400

    with tempfile.TemporaryDirectory() as tmpdir:
        process_species_file(filtered_path, output_dir=tmpdir)
        generate_combined_frequency_plot(output_dir=tmpdir)

        # Use the full filename for output
        species_file = os.path.basename(filtered_path)
        csv_path = os.path.join(tmpdir, f"{species_file}_ENC_data.csv")
        scatter_path = os.path.join(tmpdir, f"{species_file}_ENC_GC3s_plot.png")
        freq_csv_path = os.path.join(tmpdir, "Amaranthus_ENC_Frequency_Distribution.csv")
        freq_plot_path = os.path.join(tmpdir, "Amaranthus_ENC_Frequency_Distribution_Final.png")

        with open(csv_path, "r") as f:
            enc_csv = f.read()
        with open(scatter_path, "rb") as f:
            enc_plot = f.read()
        with open(freq_csv_path, "r") as f:
            freq_csv = f.read()
        with open(freq_plot_path, "rb") as f:
            freq_plot = f.read()

    species = species_file.replace("_filtered.fasta", "")
    return jsonify({
        "success": True,
        "enc_csv": enc_csv,
        "enc_plot": base64.b64encode(enc_plot).decode(),
        "freq_csv": freq_csv,
        "freq_plot": base64.b64encode(freq_plot).decode(),
        "species": species
    })

import glob
import numpy as np
import matplotlib.pyplot as plt

def compute_gc_positions(seq):
    seq = seq.upper().strip()
    codons = [seq[i:i+3] for i in range(0, len(seq), 3) if len(seq[i:i+3]) == 3]
    if not codons:
        return 0.0, 0.0, 0.0
    gc1 = np.mean([1 if codon[0] in "GC" else 0 for codon in codons])
    gc2 = np.mean([1 if codon[1] in "GC" else 0 for codon in codons])
    gc3 = np.mean([1 if codon[2] in "GC" else 0 for codon in codons])
    return gc1, gc2, gc3

@app.route('/analyze/neutrality', methods=['POST'])
def analyze_neutrality():
    data = request.get_json()
    filtered_path = data.get('filtered_path')
    if not filtered_path or not os.path.exists(filtered_path):
        return jsonify({"success": False, "message": "Filtered file not found"}), 400

    species = os.path.basename(filtered_path).replace("_filtered.fasta", "")
    gc12_list = []
    gc3_list = []

    for record in SeqIO.parse(filtered_path, "fasta"):
        seq = str(record.seq)
        if len(seq) >= 3 and seq[-3:] in ["TAA", "TAG", "TGA"]:
            seq = seq[:-3]
        gc1, gc2, gc3 = compute_gc_positions(seq)
        gc12 = (gc1 + gc2) / 2.0
        gc12_list.append(gc12)
        gc3_list.append(gc3)

    gc12_arr = np.array(gc12_list)
    gc3_arr = np.array(gc3_list)

    # Fit linear regression: GC12 = m * GC3 + b.
    m, b = np.polyfit(gc3_arr, gc12_arr, 1)
    r_squared = np.corrcoef(gc3_arr, gc12_arr)[0, 1] ** 2

    # Create the scatter plot.
    plt.figure(figsize=(8, 6))
    plt.scatter(gc3_arr, gc12_arr, color="#882D17", edgecolor="black", alpha=0.8)
    plt.plot(gc3_arr, m * gc3_arr + b, color="black", linewidth=1.5)
    plt.xlim(0.0, 0.6)
    plt.ylim(0.0, 0.6)
    plt.xlabel("GC3", fontsize=14, fontweight="bold")
    plt.ylabel("GC12", fontsize=14, fontweight="bold")
    plt.text(0.35, 0.1, f"$y = {m:.4f}x + {b:.4f}$\n$R^2 = {r_squared:.4f}$", fontsize=12, ha="left", style="italic")
    plt.title(f"Neutrality Plot: {species}", fontsize=16, fontweight="bold")

    buf = io.BytesIO()
    plt.savefig(buf, format='png', dpi=300, bbox_inches="tight")
    plt.close()
    buf.seek(0)
    img_b64 = base64.b64encode(buf.read()).decode()

    return jsonify({
        "success": True,
        "plot": img_b64,
        "filename": f"{species}_neutrality_plot.png",
        "slope": m,
        "r_squared": r_squared
    })

@app.route('/analyze/coa', methods=['POST'])
def analyze_coa():
    import shutil, glob, subprocess, sys, base64, os
    data = request.get_json()
    filtered_path = data.get('filtered_path')
    coa_folder = os.path.abspath(os.path.join(os.path.dirname(__file__), 'coa'))
    output_dir = os.path.abspath("coa_output")
    coa_dir = os.path.join(output_dir, "COA_Plots_Styled")
    os.makedirs(output_dir, exist_ok=True)
    os.makedirs(coa_dir, exist_ok=True)
    
    # Clean up any existing files that might interfere
    for f in glob.glob("*_valid.fasta") + glob.glob("*_valid.fa") + glob.glob("*_valid.txt"):
        try:
            os.remove(f)
        except:
            pass
    if os.path.exists("codon_usage_matrix.csv"):
        try:
            os.remove("codon_usage_matrix.csv")
        except:
            pass
    if os.path.exists("COA_Plots_Styled"):
        try:
            shutil.rmtree("COA_Plots_Styled")
        except:
            pass
    
    # Copy input file to working dir as *_valid.fasta
    base_name = os.path.basename(filtered_path)
    if base_name.endswith('_filtered.fasta'):
        safe_name = base_name.replace('_filtered.fasta', '_valid.fasta')
    elif base_name.endswith('_filtered.fa'):
        safe_name = base_name.replace('_filtered.fa', '_valid.fa')
    elif base_name.endswith('_filtered.txt'):
        safe_name = base_name.replace('_filtered.txt', '_valid.txt')
    elif base_name.endswith('.fasta'):
        safe_name = base_name.replace('.fasta', '_valid.fasta')
    elif base_name.endswith('.fa'):
        safe_name = base_name.replace('.fa', '_valid.fa')
    elif base_name.endswith('.txt'):
        safe_name = base_name.replace('.txt', '_valid.txt')
    else:
        safe_name = base_name + '_valid.fasta'
    working_fasta = os.path.join(os.getcwd(), safe_name)
    shutil.copy2(filtered_path, working_fasta)
    # Step 1: Generate codon usage matrix
    matrix_script = os.path.join(coa_folder, "generate_codon_usage_matrix (1).py")
    result_matrix = subprocess.run([sys.executable, matrix_script], cwd=os.getcwd(), capture_output=True, text=True)
    if result_matrix.returncode != 0:
        return jsonify({"success": False, "message": "Codon usage matrix generation failed.", "error": result_matrix.stderr}), 500
    # Step 2: Run COA
    coa_script = os.path.join(coa_folder, "run_species_wise_coa_final (1).py")
    result_coa = subprocess.run([sys.executable, coa_script], cwd=os.getcwd(), capture_output=True, text=True)
    if result_coa.returncode != 0:
        return jsonify({"success": False, "message": "COA step failed.", "error": result_coa.stderr}), 500
    # Step 3: Move outputs to output_dir
    for f in glob.glob("COA_Plots_Styled/*"):
        dest_file = os.path.join(coa_dir, os.path.basename(f))
        if os.path.exists(dest_file):
            os.remove(dest_file)
        shutil.move(f, coa_dir)
    if os.path.exists("codon_usage_matrix.csv"):
        dest_matrix = os.path.join(output_dir, "codon_usage_matrix.csv")
        if os.path.exists(dest_matrix):
            os.remove(dest_matrix)
        shutil.move("codon_usage_matrix.csv", output_dir)
    # Step 4: Collect outputs
    def encode_img(path):
        with open(path, "rb") as f:
            return base64.b64encode(f.read()).decode()
    plot_files = glob.glob(os.path.join(coa_dir, "*_COA_plot_styled.png"))
    coords_files = glob.glob(os.path.join(coa_dir, "*_COA_coordinates.csv"))
    codon_matrix_path = os.path.join(output_dir, "codon_usage_matrix.csv")
    response = {
        "success": True,
        "plots": [encode_img(p) for p in plot_files],
        "plot_filenames": [os.path.basename(p) for p in plot_files],
        "coords_csvs": [open(p).read() for p in coords_files],
        "coords_filenames": [os.path.basename(p) for p in coords_files],
        "codon_matrix": open(codon_matrix_path).read() if os.path.exists(codon_matrix_path) else None,
        "codon_matrix_filename": os.path.basename(codon_matrix_path) if os.path.exists(codon_matrix_path) else None,
        "stdout_matrix": result_matrix.stdout,
        "stdout_coa": result_coa.stdout
    }
    return jsonify(response)

@app.route('/download/coa_zip', methods=['POST'])
def download_coa_zip():
    data = request.get_json()
    filtered_path = data.get('filtered_path')
    if not filtered_path or not os.path.exists(filtered_path):
        return jsonify({"success": False, "message": "Filtered file not found"}), 400

    # Use the COA analysis logic to generate files
    import shutil, glob, subprocess, sys
    coa_folder = os.path.abspath(os.path.join(os.path.dirname(__file__), 'coa'))
    output_dir = os.path.abspath("coa_output")
    coa_dir = os.path.join(output_dir, "COA_Plots_Styled")
    os.makedirs(output_dir, exist_ok=True)
    os.makedirs(coa_dir, exist_ok=True)
    
    # Clean up and prepare input file
    for f in glob.glob("*_valid.fasta") + glob.glob("*_valid.fa") + glob.glob("*_valid.txt"):
        try:
            os.remove(f)
        except:
            pass
    
    base_name = os.path.basename(filtered_path)
    if base_name.endswith('_filtered.fasta'):
        safe_name = base_name.replace('_filtered.fasta', '_valid.fasta')
    elif base_name.endswith('_filtered.fa'):
        safe_name = base_name.replace('_filtered.fa', '_valid.fa')
    elif base_name.endswith('_filtered.txt'):
        safe_name = base_name.replace('_filtered.txt', '_valid.txt')
    elif base_name.endswith('.fasta'):
        safe_name = base_name.replace('.fasta', '_valid.fasta')
    elif base_name.endswith('.fa'):
        safe_name = base_name.replace('.fa', '_valid.fa')
    elif base_name.endswith('.txt'):
        safe_name = base_name.replace('.txt', '_valid.txt')
    else:
        safe_name = base_name + '_valid.fasta'
    working_fasta = os.path.join(os.getcwd(), safe_name)
    shutil.copy2(filtered_path, working_fasta)

    # Run COA pipeline
    matrix_script = os.path.join(coa_folder, "generate_codon_usage_matrix (1).py")
    result_matrix = subprocess.run([sys.executable, matrix_script], cwd=os.getcwd(), capture_output=True, text=True)
    if result_matrix.returncode != 0:
        return jsonify({"success": False, "message": "COA analysis failed"}), 500
    
    coa_script = os.path.join(coa_folder, "run_species_wise_coa_final (1).py")
    result_coa = subprocess.run([sys.executable, coa_script], cwd=os.getcwd(), capture_output=True, text=True)
    if result_coa.returncode != 0:
        return jsonify({"success": False, "message": "COA analysis failed"}), 500

    # Move outputs
    for f in glob.glob("COA_Plots_Styled/*"):
        dest_file = os.path.join(coa_dir, os.path.basename(f))
        if os.path.exists(dest_file):
            os.remove(dest_file)
        shutil.move(f, coa_dir)
    if os.path.exists("codon_usage_matrix.csv"):
        dest_matrix = os.path.join(output_dir, "codon_usage_matrix.csv")
        if os.path.exists(dest_matrix):
            os.remove(dest_matrix)
        shutil.move("codon_usage_matrix.csv", output_dir)

    # Create zip with actual generated files
    plot_files = glob.glob(os.path.join(coa_dir, "*_COA_plot_styled.png"))
    coords_files = glob.glob(os.path.join(coa_dir, "*_COA_coordinates.csv"))
    codon_matrix_path = os.path.join(output_dir, "codon_usage_matrix.csv")

    mem_zip = io.BytesIO()
    with zipfile.ZipFile(mem_zip, 'w') as zf:
        for plot_file in plot_files:
            zf.write(plot_file, arcname=os.path.basename(plot_file))
        for coords_file in coords_files:
            zf.write(coords_file, arcname=os.path.basename(coords_file))
        if os.path.exists(codon_matrix_path):
            zf.write(codon_matrix_path, arcname=os.path.basename(codon_matrix_path))

    mem_zip.seek(0)
    species_name = os.path.basename(filtered_path).split('.')[0].replace('_filtered', '')
    return send_file(mem_zip, mimetype='application/zip', as_attachment=True, download_name=f"{species_name}_COA_results.zip")

@app.route('/analyze/rscu', methods=['POST'])
def analyze_rscu():
    """Analyze RSCU (Relative Synonymous Codon Usage) for the filtered FASTA file."""
    data = request.get_json()
    filtered_path = data.get('filtered_path')
    
    if not filtered_path or not os.path.exists(filtered_path):
        return jsonify({"success": False, "message": "Filtered file not found"}), 400
    
    try:
        # Run RSCU analysis
        results = process_rscu_analysis(filtered_path)
        
        if not results:
            return jsonify({"success": False, "message": "No valid sequences found for RSCU analysis"}), 400
        
        species = results['species']
        
        # Create output directory
        output_dir = os.path.join('rscu_output', species)
        os.makedirs(output_dir, exist_ok=True)
        
        # Generate visualization
        fig = create_rscu_visualizations(results)
        plot_path = os.path.join(output_dir, f"{species}_RSCU_analysis.png")
        fig.savefig(plot_path, dpi=300, bbox_inches='tight')
        plt.close(fig)
        
        # Save data files
        data_files = save_rscu_data_files(results, output_dir)
        
        # Read plot as blob
        with open(plot_path, 'rb') as f:
            plot_data = f.read()
        
        # Read CSV files as blobs
        with open(data_files['rscu_high_file'], 'rb') as f:
            rscu_high_data = f.read()
        
        with open(data_files['delta_rscu_file'], 'rb') as f:
            delta_rscu_data = f.read()
        
        with open(data_files['summary_file'], 'rb') as f:
            summary_data = f.read()
        
        return jsonify({
            "success": True,
            "message": "RSCU analysis completed successfully",
            "species": species,
            "num_genes": results['num_genes'],
            "high_freq_codons_count": len(results['high_freq_codons']),
            "high_freq_codons": results['high_freq_codons'],
            "optimal_codons_count": len(results['optimal_codons']),
            "optimal_codons": results['optimal_codons'],
            "plot_data": base64.b64encode(plot_data).decode('utf-8'),
            "plot_filename": f"{species}_RSCU_analysis.png",
            "rscu_high_data": base64.b64encode(rscu_high_data).decode('utf-8'),
            "rscu_high_filename": f"{species}_RSCU_high.csv",
            "delta_rscu_data": base64.b64encode(delta_rscu_data).decode('utf-8'),
            "delta_rscu_filename": f"{species}_Delta_RSCU.csv",
            "summary_data": base64.b64encode(summary_data).decode('utf-8'),
            "summary_filename": f"{species}_RSCU_summary.csv"
        })
        
    except Exception as e:
        return jsonify({"success": False, "message": f"RSCU analysis failed: {str(e)}"}), 500

@app.route('/download/rscu_zip', methods=['POST'])
def download_rscu_zip():
    """Download all RSCU analysis results as a ZIP file."""
    data = request.get_json()
    filtered_path = data.get('filtered_path')
    
    if not filtered_path or not os.path.exists(filtered_path):
        return jsonify({"success": False, "message": "Filtered file not found"}), 400
    
    try:
        # Get species name from the file path
        species_name = os.path.basename(filtered_path).split('.')[0].replace('_filtered', '')
        output_dir = os.path.join('rscu_output', species_name)
        
        if not os.path.exists(output_dir):
            return jsonify({"success": False, "message": "RSCU analysis not found. Please run analysis first."}), 400
        
        # Create ZIP file in memory
        mem_zip = io.BytesIO()
        with zipfile.ZipFile(mem_zip, 'w') as zf:
            # Add all files from the output directory
            for root, dirs, files in os.walk(output_dir):
                for file in files:
                    file_path = os.path.join(root, file)
                    arcname = os.path.relpath(file_path, output_dir)
                    zf.write(file_path, arcname)
        
        mem_zip.seek(0)
        return send_file(mem_zip, mimetype='application/zip', as_attachment=True, download_name=f"{species_name}_RSCU_results.zip")
        
    except Exception as e:
        return jsonify({"success": False, "message": f"Download failed: {str(e)}"}), 500

if __name__ == '__main__':
    app.run(debug=True, host='0.0.0.0')
