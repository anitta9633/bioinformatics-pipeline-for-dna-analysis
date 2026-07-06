import os
import re
import subprocess
import numpy as np

BASE_APP_DIR = os.path.dirname(os.path.abspath(__file__))
PROJECT_ROOT = os.path.dirname(BASE_APP_DIR)

BASE_OUTPUT_DIR = os.path.join(PROJECT_ROOT, "media", "outputs")

# ── Tool paths ────────────────────────────────────────────────────────────────
# All tools live under the same root folder as your Django project
BASE_DIR      = PROJECT_ROOT

# FASTQC_PATH = os.path.join(BASE_DIR, r"FastQC\run_fastqc.bat")
# FASTQC_DIR  = os.path.join(BASE_DIR, r"FastQC")
CLUSTALO_PATH = os.path.join(BASE_DIR, "clustal-omega", "clustalo.exe")
PRODIGAL_PATH = os.path.join(BASE_DIR, "prodigal", "prodigal.exe")   # fixed: was prodigal.exe.exe
BLASTN_PATH   = os.path.join(BASE_DIR, "blast-2.17.0+", "bin", "blastn.exe")
BLAST_DB      = os.path.join(BASE_DIR, "blast-2.17.0+", "db", "testdb")

# CNN model — update if you moved cnn_mutation_model_v2.h5
CNN_MODEL_PATH = os.path.join(BASE_APP_DIR, "cnn_mutation_model_v2.h5")


# ── Helpers ───────────────────────────────────────────────────────────────────

# def run_command(cmd):
#     print("RUNNING:", " ".join(f'"{c}"' if " " in str(c) else str(c) for c in cmd))
#     try:
#         result = subprocess.run(
#             cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, check=False
#         )
#         output = result.stdout + "\n" + result.stderr
#         if result.returncode != 0:
#             print(f"  ⚠️  Exit code {result.returncode}: {result.stderr[:300]}")
#         return output, result.returncode
#     except FileNotFoundError:
#         msg = f"ERROR: Tool not found -> {cmd[0]}"
#         print(msg)
#         return msg, 1
#     except Exception as e:
#         msg = f"ERROR: {e}"
#         print(msg)
#         return msg, 1




def run_command(cmd):
    cmd_str = " ".join(f'"{c}"' if " " in str(c) else str(c) for c in cmd)
    print("RUNNING:", cmd_str)
    try:
        result = subprocess.run(
            cmd_str, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
            text=True, check=False, shell=True
        )
        output = result.stdout + "\n" + result.stderr
        if result.returncode != 0:
            print(f"  ⚠️  Exit code {result.returncode}: {result.stderr[:300]}")
        return output, result.returncode
    except Exception as e:
        msg = f"ERROR: {e}"
        print(msg)
        return msg, 1




def _tool_check(path, label):
    """Return True if the tool exists, otherwise print a clear fix message."""
    if os.path.exists(path):
        return True
    print(f"⚠️  {label} not found at:\n   {path}")
    print(f"   → Make sure the executable is placed at that path.")
    return False


# -------------------------------------------------
# 1. FastQC
# -------------------------------------------------
# def run_fastqc(input_file, output_dir):
#     os.makedirs(output_dir, exist_ok=True)
#     exe = FASTQC_PATH if _tool_check(FASTQC_PATH, "FastQC") else "fastqc"
#     output, rc = run_command([exe, input_file, "-o", output_dir])
#     return output if rc == 0 else f"FastQC warning (non-fatal):\n{output}"




# def run_fastqc(input_file, output_dir):
#     os.makedirs(output_dir, exist_ok=True)

#     # Find all jars in FastQC folder
#     jars = [f for f in os.listdir(FASTQC_DIR) if f.endswith('.jar')]
#     classpath = ";".join(os.path.join(FASTQC_DIR, j) for j in jars)

#     cmd = [
#         "java", "-Xmx512m",
#         "-classpath", classpath,
#         "uk.ac.babraham.FastQC.FastQCApplication",
#         input_file,
#         "-o", output_dir,
#         "--noextract"
#     ]
#     output, rc = run_command(cmd)
#     if rc == 0:
#         print("✅ FastQC completed successfully")
#         return output
#     else:
#         return f"FastQC warning (non-fatal):\n{output}"





def run_fastqc(input_file, output_dir):
    os.makedirs(output_dir, exist_ok=True)
    try:
        # Check if file is binary (e.g. an image)
        with open(input_file, 'rb') as f_bin:
            chunk = f_bin.read(1024)
            if b'\x00' in chunk or chunk.startswith(b'\xff\xd8'): # Basic check for binary or JPEG
                return (
                    "[ERROR] Invalid file format.\n"
                    "The uploaded file appears to be a binary file (like an image).\n"
                    "Please upload a plain-text DNA sequence file in FASTA or FASTQ format."
                )

        from Bio import SeqIO
        # Using a more permissive parser to handle comments at the start of the file
        with open(input_file, "r", encoding="utf-8", errors="ignore") as f:
            # Try pearson format first as it allows comments, if failed try standard fasta
            try:
                records = list(SeqIO.parse(f, "fasta-2way")) # 'fasta-2way' is often more permissive in some biopython versions
            except:
                f.seek(0)
                records = list(SeqIO.parse(f, "fasta"))

        if not records:
             # Try one more: pearson
             f.seek(0)
             records = list(SeqIO.parse(f, "fasta-pearson"))

        total = len(records)
        if total == 0:
            return "[WARNING] No sequences found in file. Please ensure it is in FASTA format."

        lengths = [len(r.seq) for r in records]
        avg_len = sum(lengths) / total
        min_len = min(lengths)
        max_len = max(lengths)

        gc_list = []
        n_list  = []
        for r in records:
            s = str(r.seq).upper()
            gc = (s.count('G') + s.count('C')) / len(s) * 100 if len(s) > 0 else 0
            n  = s.count('N') / len(s) * 100 if len(s) > 0 else 0
            gc_list.append(gc)
            n_list.append(n)

        avg_gc = sum(gc_list) / len(gc_list)
        avg_n  = sum(n_list)  / len(n_list)

        # Quality flags
        flags = []
        if avg_gc < 35 or avg_gc > 65: flags.append("[WARNING] GC content out of normal range (35-65%)")
        if avg_n > 5:                  flags.append("[WARNING] High N content (>5%) - possible sequencing issues")
        if min_len < 50:               flags.append("[WARNING] Very short sequences detected (<50 bp)")
        if not flags:                  flags.append("[OK] All quality checks passed")

        report = "\n".join([
            "SEQUENCE QUALITY REPORT (Python QC)",
            "=" * 60,
            f"  Total sequences : {total}",
            f"  Avg length      : {avg_len:.1f} bp",
            f"  Min length      : {min_len} bp",
            f"  Max length      : {max_len} bp",
            f"  Avg GC content  : {avg_gc:.1f}%",
            f"  Avg N content   : {avg_n:.2f}%",
            "",
            "Quality Flags:",
            *flags,
            "=" * 60,
        ])
        print("✅ Quality report generated")
        return report

    except ImportError:
        return "[WARNING] Biopython not installed. Run: pip install biopython"
    except Exception as e:
        return f"Quality check error: {str(e)}\n\n(Tip: Ensure you uploaded a valid FASTA sequence file, not an image or binary file.)"





# -------------------------------------------------
# 2. Clustal Omega Alignment
# -------------------------------------------------
def run_clustal_alignment(input_fasta, output_file):
    if not _tool_check(CLUSTALO_PATH, "Clustal Omega"):
        return "Clustal Omega not found — skipping alignment.", 1
    output, rc = run_command([CLUSTALO_PATH, "-i", input_fasta, "-o", output_file, "--force"])
    if rc == 0 and os.path.exists(output_file):
        print(f"✅ Alignment file created: {output_file}")
    else:
        print("❌ Alignment failed.")
    return output, rc


# -------------------------------------------------
# 3. Prodigal Gene Prediction
# -------------------------------------------------
# def run_prodigal(input_fasta, output_genes_file):
#     if not _tool_check(PRODIGAL_PATH, "Prodigal"):
#         return "Prodigal not found — skipping gene prediction.", 1

#     # Auto-switch to meta mode for sequences > 30 MB (avoids the "too long" error)
#     mode = "meta" if os.path.getsize(input_fasta) > 30_000_000 else "single"
#     if mode == "meta":
#         print("ℹ️  Large sequence detected — using Prodigal meta mode")

#     output, rc = run_command([PRODIGAL_PATH, "-i", input_fasta, "-a", output_genes_file, "-p", mode])
#     if rc == 0 and os.path.exists(output_genes_file):
#         print(f"✅ Gene prediction file created: {output_genes_file}")
#     else:
#         print(f"❌ Gene prediction failed (code {rc}).")
#     return output, rc



def run_prodigal(input_fasta, output_genes_file):
    if not _tool_check(PRODIGAL_PATH, "Prodigal"):
        return "Prodigal not found — skipping gene prediction.", 1

    os.makedirs(os.path.dirname(output_genes_file), exist_ok=True)

    size = os.path.getsize(input_fasta)

    # Read first 500 chars to detect low-complexity/telomeric sequences
    with open(input_fasta, encoding='utf-8', errors='ignore') as f:
        f.readline()  # skip header
        sample = f.read(500).upper().replace('\n', '')

    # Check for telomeric repeat (CCCTAA/TTAGGG)
    repeat_count = sample.count('CCTAAC') + sample.count('TTAGGG')
    if repeat_count > 5:
        msg = "ℹ️  Telomeric/low-complexity sequence detected — skipping Prodigal (no coding sequences expected)."
        print(msg)
        return msg, 0

    mode = "meta" if size < 100_000 or size > 30_000_000 else "single"
    print(f"ℹ️  Sequence size: {size} bytes — using Prodigal '{mode}' mode")

    output, rc = run_command([PRODIGAL_PATH, "-i", input_fasta,
                              "-a", output_genes_file, "-p", mode])
    if rc == 0 and os.path.exists(output_genes_file):
        print(f"✅ Gene prediction file created: {output_genes_file}")
    else:
        print(f"❌ Gene prediction failed (code {rc}).")
    return output, rc


# -------------------------------------------------
# 4. BLAST
# -------------------------------------------------
def run_blast(input_fasta, blast_output_file, db_name=None):
    if not _tool_check(BLASTN_PATH, "BLASTN"):
        return "BLASTN not found — skipping BLAST.", 1

    db = db_name or BLAST_DB

    # Check that at least one DB index file exists
    db_ok = any(os.path.exists(db + ext) for ext in [".nhr", ".nin", ".nsq", ".nal", ".nsi", ".nsd"])
    if not db_ok:
        msg = (
            f"❌ BLAST database not found: {db}\n"
            f"   Build it with:\n"
            f"   makeblastdb -in your_seqs.fasta -dbtype nucl -out \"{db}\""
        )
        print(msg)
        return msg, 1

    cmd = [
        BLASTN_PATH,
        "-query",           input_fasta,
        "-db",              db,
        "-out",             blast_output_file,
        "-outfmt",          "6 qseqid sseqid pident length mismatch gapopen evalue bitscore stitle",
        "-max_target_seqs", "10",
        "-num_threads",     "2",
    ]
    output, rc = run_command(cmd)
    if rc == 0 and os.path.exists(blast_output_file):
        print(f"✅ BLAST output created: {blast_output_file}")
    else:
        print("❌ BLAST failed.")
    return output, rc


# -------------------------------------------------
# 5. Annotation (parse BLAST TSV)
# -------------------------------------------------
def parse_blast_annotation(blast_output_file):
    if not os.path.exists(blast_output_file) or os.path.getsize(blast_output_file) == 0:
        return "BLAST output is empty — no significant hits found."

    lines = open(blast_output_file).readlines()
    if not lines:
        return "No significant BLAST hits found."

    rows = ["FUNCTIONAL ANNOTATION REPORT", "=" * 60, f"\nFound {len(lines)} BLAST hit(s)\n"]
    for i, line in enumerate(lines[:10], 1):
        p = line.strip().split("\t")
        if len(p) < 9:
            continue
        rows += [
            f"Hit #{i}:",
            f"  Query ID : {p[0]}",
            f"  Match    : {p[8]}",
            f"  Identity : {p[2]}%",
            f"  E-value  : {p[6]}",
            f"  Bit Score: {p[7]}",
            "-" * 60,
        ]
    return "\n".join(rows)


# -------------------------------------------------
# 6. CNN Pathogenicity Prediction
# -------------------------------------------------
_cnn_model   = None
_DNA_MAP     = {'A':[1,0,0,0],'C':[0,1,0,0],'G':[0,0,1,0],'T':[0,0,0,1]}
_TRANSITIONS = {('A','G'),('G','A'),('C','T'),('T','C')}


def _get_cnn_model():
    global _cnn_model
    if _cnn_model is None:
        if not os.path.exists(CNN_MODEL_PATH):
            print(f"⚠️  CNN model not found at {CNN_MODEL_PATH}")
            return None
        try:
            from tensorflow.keras.models import load_model
            _cnn_model = load_model(CNN_MODEL_PATH)
            print("✅ CNN model loaded")
        except Exception as e:
            print(f"❌ CNN load error: {e}")
    return _cnn_model


def _features(name, var_type="single nucleotide variant"):
    vt            = var_type.lower()
    is_snv        = int('single' in vt or 'snv' in vt)
    is_del        = int('del' in vt or 'deletion' in vt)
    is_ins        = int('ins' in vt or 'insertion' in vt)
    is_dup        = int('dup' in vt or 'indel' in vt)
    is_splice     = int(bool(re.search(r'[+-]\d+', name)))
    is_frameshift = int('fs' in name or 'del' in name)
    is_nonsense   = int('Ter' in name or '*' in name)

    m = re.search(r'([ACGT])>([ACGT])', name)
    if m:
        r, a          = m.group(1), m.group(2)
        ref_enc       = _DNA_MAP[r]
        alt_enc       = _DNA_MAP[a]
        is_transition = int((r, a) in _TRANSITIONS)
    else:
        ref_enc = alt_enc = [0,0,0,0]
        is_transition = 0

    dm         = re.search(r'(\d+)_(\d+)del', name)
    indel_size = (int(dm.group(2)) - int(dm.group(1)) + 1) / 100.0 if dm else 0.0
    has_prot   = int(bool(re.search(r'\(p\.', name)))

    scalars = [is_snv, is_del, is_ins, is_dup,
               is_transition, is_frameshift, is_nonsense, is_splice]
    seq = []
    for i in range(20):
        if   i == 0: seq.append(ref_enc + scalars[:4])
        elif i == 1: seq.append(alt_enc + scalars[4:])
        else:        seq.append([indel_size, has_prot, is_transition,
                                  is_frameshift, is_nonsense, is_splice, float(i%2), 0.0])
    return np.array(seq, dtype='float32')


def _var_type_from_title(title):
    t = title.lower()
    if 'deletion' in t or 'del' in t:   return 'deletion'
    if 'insertion' in t or 'ins' in t:  return 'insertion'
    if 'duplication' in t or 'dup' in t: return 'duplication'
    return 'single nucleotide variant'


def run_pathogenicity_prediction(blast_output_file):
    model = _get_cnn_model()
    rows  = ["", "PATHOGENICITY PREDICTION REPORT (CNN Model)", "=" * 60]

    if model is None:
        rows.append("⚠️  CNN model unavailable — skipping.")
        return "\n".join(rows)

    if not os.path.exists(blast_output_file) or os.path.getsize(blast_output_file) == 0:
        rows.append("No BLAST hits to predict.")
        return "\n".join(rows)

    lines = open(blast_output_file).readlines()
    rows.append(f"Analysing {min(len(lines), 10)} BLAST hit(s)...\n")

    n_path = n_ben = 0
    for i, line in enumerate(lines[:10], 1):
        p = line.strip().split("\t")
        if len(p) < 9:
            continue
        stitle = p[8]
        try:
            feat  = _features(stitle, _var_type_from_title(stitle)).reshape(1,20,8)
            score = float(model.predict(feat, verbose=0)[0][0])
            label = "Pathogenic" if score > 0.5 else "Benign"
            conf  = score if label == "Pathogenic" else 1 - score
            n_path += label == "Pathogenic"
            n_ben  += label == "Benign"
            flag   = "⚠️ " if label == "Pathogenic" else "✅"
            note   = ("High confidence"   if conf >= 0.85 else
                      "Moderate confidence" if conf >= 0.65 else
                      "Low confidence — borderline")
            rows += [
                f"Hit #{i}: {flag} {label}  ({conf*100:.1f}%  {note})",
                f"  Query   : {p[0]}",
                f"  Match   : {stitle[:80]}",
                f"  Identity: {p[2]}%   Raw score: {score:.4f}",
                "-" * 60,
            ]
        except Exception as e:
            rows += [f"Hit #{i}: Prediction error — {e}", "-"*60]

    rows += [
        "", "SUMMARY", "=" * 60,
        f"  Total analysed  : {n_path + n_ben}",
        f"  ⚠️  Pathogenic   : {n_path}",
        f"  ✅ Benign        : {n_ben}",
        "",
        ("  ⚠️  Pathogenic variant(s) detected — please review and consult a specialist."
         if n_path > 0 else
         "  ✅ No Pathogenic variants detected."),
    ]
    return "\n".join(rows)


# -------------------------------------------------
# FULL PIPELINE
# -------------------------------------------------
def run_full_pipeline(input_file, analysis_id):
    print(f"\n{'='*60}\nPipeline start — ID: {analysis_id}\nFile: {input_file}\n{'='*60}\n")

    out = os.path.join(BASE_OUTPUT_DIR, f"analysis_{analysis_id}")
    os.makedirs(out, exist_ok=True)

    results = dict(fastqc_report="", alignment_file="", gene_prediction_file="",
                   blast_output_file="", annotation_report="", pathogenicity_report="",
                   output_folder=out)

    # 1. FastQC
    print("Step 1: FastQC...")
    try:    results["fastqc_report"] = run_fastqc(input_file, os.path.join(out, "fastqc"))
    except Exception as e: results["fastqc_report"] = f"FastQC error: {e}"

    # 2. Alignment
    print("\nStep 2: Clustal Omega...")
    aln = os.path.join(out, "alignment.aln.fasta");  results["alignment_file"] = aln
    try:    run_clustal_alignment(input_file, aln)
    except Exception as e: print(f"Alignment error: {e}")

    # 3. Gene Prediction
    print("\nStep 3: Prodigal...")
    genes = os.path.join(out, "predicted_genes.faa"); results["gene_prediction_file"] = genes
    try:    run_prodigal(input_file, genes)
    except Exception as e: print(f"Prodigal error: {e}")

    # 4. BLAST
    print("\nStep 4: BLAST...")
    blast = os.path.join(out, "blast_results.tsv");   results["blast_output_file"] = blast
    try:    run_blast(input_file, blast)
    except Exception as e: print(f"BLAST error: {e}")

    # 5. Annotation
    print("\nStep 5: Annotation...")
    try:    results["annotation_report"] = parse_blast_annotation(blast)
    except Exception as e: results["annotation_report"] = f"Annotation error: {e}"

    # 6. CNN Prediction
    print("\nStep 6: CNN pathogenicity prediction...")
    try:    results["pathogenicity_report"] = run_pathogenicity_prediction(blast)
    except Exception as e:
        results["pathogenicity_report"] = f"CNN prediction error: {e}"
        print(f"CNN error: {e}")

    print(f"\n{'='*60}\nPipeline done — ID: {analysis_id}\n{'='*60}\n")
    return results
















    