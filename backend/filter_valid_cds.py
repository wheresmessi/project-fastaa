# filter_valid_cds.py
from Bio import SeqIO
from Bio.Seq import Seq

def verify_cds(seq_record):
    seq = str(seq_record.seq).upper()
    errors = []

    if len(seq) <= 300:
        errors.append(f"Length {len(seq)} is not >300 bp")
    if not seq.startswith("ATG"):
        errors.append("Does not start with ATG")
    if seq[-3:] not in ["TAA", "TAG", "TGA"]:
        errors.append("Does not end with valid stop codon")
    if len(seq) % 3 != 0:
        errors.append("Length is not divisible by 3")
    if "*" in str(Seq(seq).translate(to_stop=False))[:-1]:
        errors.append("Contains internal stop codon")

    return len(errors) == 0, errors

def filter_fasta(input_path, output_path):
    valid_records = []
    invalid_records = []

    for record in SeqIO.parse(input_path, "fasta"):
        valid, errors = verify_cds(record)
        if valid:
            valid_records.append(record)
        else:
            invalid_records.append({
                "id": record.id,
                "errors": errors
            })

    SeqIO.write(valid_records, output_path, "fasta")
    
    return {
        "original_count": len(valid_records) + len(invalid_records),
        "filtered_count": len(valid_records),
        "filtered_path": output_path,
        "invalid_records": invalid_records
    }