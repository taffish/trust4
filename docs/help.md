trust4 1.1.10-r1

Purpose:
  Reconstruct T/B-cell receptor sequences from bulk or single-cell sequencing.
  This is a command-line app; no GUI, aligner or epitope predictor is included.

Usage: paired-end human FASTQ (plain or gzip)
  Work in a writable directory containing your reads; use a new output prefix.
  taf-trust4 run-trust4 -f /opt/trust4/hg38_bcrtcr.fa \
    --ref /opt/trust4/human_IMGT+C.fa -1 reads_1.fq.gz -2 reads_2.fq.gz \
    -t 4 --od results -o sample
  Single-end: replace -1/-2 with -u reads.fq.gz.
  BAM: replace -1/-2 with -b sample.bam; match -f to the BAM genome build.
  hg19: /opt/trust4/hg19_bcrtcr.fa
  Mouse: /opt/trust4/mouse/GRCm39_bcrtcr.fa (GRCm38 also included), with
  --ref /opt/trust4/mouse/mouse_IMGT+C.fa --imgtAdditionalGap TRAV:7,83

Try the bundled tiny example; no personal sequencing data are needed:
  taf-trust4 run-trust4 -f /opt/trust4/hg38_bcrtcr.fa \
    --ref /opt/trust4/human_IMGT+C.fa -b /opt/trust4/example/example.bam \
    -t 1 --od example-results -o example

Required inputs and common options:
  -f FILE        Receptor FASTA; BAM requires matching genome coordinates.
  --ref FILE     Detailed IMGT receptor reference; recommended for annotation.
  -b / -1 -2 / -u  BAM, paired-end FASTQ, or single-end FASTQ, respectively.
  --barcode X --UMI X  BAM field tags or separate read-matched FASTA/FASTQ files.
  --readFormat X      Explicit read/barcode/UMI slicing; see upstream usage.
  -t N --od DIR -o PREFIX  Threads, output directory and unique output prefix.
  --stage N      Resume only with the required matching intermediate files.

Key outputs under the output directory:
  sample_report.tsv: clonotype counts, CDR3 sequences and V/D/J/C assignments.
  sample_airr.tsv and sample_annot.fa: AIRR table and annotated assemblies.
  sample_barcode_report.tsv: per-barcode chains when barcodes are supplied.
  Intermediates remain by default. Reusing a prefix can overwrite prior results.

Post-processing and custom references:
  taf-trust4 trust-stats.py -r results/sample_report.tsv
  taf-trust4 trust-airr.pl results/sample_report.tsv results/sample_annot.fa
  taf-trust4 BuildDatabaseFa.pl genome.fa genes.gtf gene-names.txt > receptor.fa
  taf-trust4 trust-smartseq.pl   (shows list-of-files interface; exits nonzero)
  SMART-seq needs its own private working directory (fixed temporary filenames).

Optional extra IMGT species (not needed for the bundled human/mouse references):
  Obtain an approved original IMGT GENE-DB snapshot and its SHA256 first.
  ROOT="$HOME/.local/share/taffish/databases/trust4"
  mkdir -p "$ROOT"; cd "$ROOT"
  Place the original file here as imgt-original.fa; set SNAPSHOT and SHA.
  taf-trust4 trust4-reference --db-root . --species Homo_sapiens \
    --snapshot "$SNAPSHOT" --sha256 "$SHA" --source-file imgt-original.fa
  Use --dry-run to preview, --verify to check, or explicit --download instead
  of --source-file. The mutable official URL must still match the supplied SHA.
  Prepared file: $ROOT/$SNAPSHOT/Homo_sapiens/reference.fa.
  An administrator can prepare once in /usr/local/share/taffish/databases/trust4
  or /opt/taffish/databases/trust4; others reuse it read-only. See README.

Backend-specific shared reference use (set ROOT to that prepared host root):
  Docker:
    export TAFFISH_CONTAINER_BACKEND=docker
    export TAFFISH_DOCKER_RUN_ARGS="--volume=$ROOT:/references:ro"
  Podman:
    export TAFFISH_CONTAINER_BACKEND=podman
    export TAFFISH_PODMAN_RUN_ARGS="--volume=$ROOT:/references:ro"
  Apptainer:
    export TAFFISH_CONTAINER_BACKEND=apptainer
    export TAFFISH_APPTAINER_RUN_ARGS="--bind=$ROOT:/references:ro"
  Then run from your data directory, replacing --ref above with
  /references/$SNAPSHOT/Homo_sapiens/reference.fa. No automatic mount/download.

Immediate notes:
  Use paths/prefixes without spaces or shell metacharacters: upstream constructs
  shell commands internally. CRAM is not supported. Use matching local references.
  For FASTQ, an IMGT member can also be used as -f; BAM needs genomic -f.

More help:
  taf-trust4 run-trust4   (upstream usage/version banner; nonzero is expected)
  Upstream has no --help/--version switches. Wrapper -h/-v remain available.
  https://github.com/taffish/trust4

Wrapper options:
  taf-trust4 --help       Show this installed-app help.
  taf-trust4 --version    Show TAFFISH package version, not the upstream banner.
  taf-trust4 --compile    Print generated wrapper shell.
