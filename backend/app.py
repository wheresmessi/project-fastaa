from flask import Flask, request, jsonify, send_file
from werkzeug.utils import secure_filename
from flask_cors import CORS
import os
from filter_valid_cds import filter_fasta
from Bio import SeqIO
import io
from collections import Counter

app = Flask(__name__)
CORS(app)
UPLOAD_FOLDER = 'uploads'
FILTERED_FOLDER = 'filtered'
os.makedirs(UPLOAD_FOLDER, exist_ok=True)
os.makedirs(FILTERED_FOLDER, exist_ok=True)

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

if __name__ == '__main__':
    app.run(debug=True, host='0.0.0.0')
