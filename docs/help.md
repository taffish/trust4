trust4 1.1.11-r1
Usage: Run the bundled TRUST4 example in a fresh, private, writable directory.
  taf-trust4 run-trust4 -f /opt/trust4/hg38_bcrtcr.fa \
    --ref /opt/trust4/human_IMGT+C.fa -b /opt/trust4/example/example.bam \
    -t 1 --od example-results -o example
  Use run-trust4 (default) for BAM. Direct trust4 lists -b but exits 1 on -b.
  Replace -b FILE with -1 reads_1.fq.gz -2 reads_2.fq.gz or -u reads.fq.gz.
  FASTQ can be plain or gzip. Check all input counts and record order first.
  Match -f to BAM coordinates (no CRAM). FASTQ also accepts IMGT. See README.
  --ref FILE adds detail. See /opt/trust4 (hg19/hg38) and mouse (GRCm38/GRCm39).
  --barcode X --UMI X   BAM tags or synchronized FASTA/FASTQ files.
  -t N --od DIR -o PREFIX   Threads, output directory and unique file prefix.
  Look in example-results for example_report.tsv, example_airr.tsv,
  example_annot.fa and intermediates. Barcode runs add a barcode report.
  taf-trust4 trust-stats.py -r example-results/example_report.tsv
  trust-stats.py ignores --ntaa. Both --ntaa nt and invalid values can exit 0.
  Both formats group by amino acid. Avoid this switch for nucleotide grouping.
  taf-trust4 combinatorial-barcode-whitelistgen.py --help
Option pitfalls
  In BAM mode run-trust4 joined --abnormalUnmapFlag --mateIdSuffixLen 0 as
  -u--mateIdSuffixLen 0 for bam-extractor. Tests saw run-trust4 exit 1 and 2.
  Put --mateIdSuffixLen first among extra BAM extraction options and check
  SYSTEM CALL in stderr. Other combinations may also merge arguments.
  run-trust4 rejects --read-format. Use --readFormat for read layout.
  annotator rejects --needReveserComplement and --imgtAddtionalGap. Use
  --needReverseComplement and --imgtAdditionalGap respectively. Check warnings.
  bam-extractor reported unknown options and exited 139 on --help and
  --version. Run taf-trust4 bam-extractor alone for usage. Suite version below.
Output safety (avoid whitespace and shell syntax as both layers use a shell)
  Isolate originals. run-trust4 can overwrite or leave stale or partial files.
  On Mac Docker, annotator --readAssignment FILE truncated FILE during parsing
  even on a later error. Without -r it exited 0 with FILE empty. Even with
  valid -r, an empty name, missing parent or unwritable path can cause a silent
  open failure. FILE may be missing or unchanged at exit 0. Use matching -r,
  a new nonempty name and a private writable dir. Verify FILE is new with rows.
  run-trust4 --outputReadAssignment --skipReadRealign left PREFIX_assign.out
  empty at exit 0. Omit the skip flag and check the rows.
  On Mac Docker a leading - in the prefix sent direct trust4 output to stdout
  and left auxiliary files. Without --od, run-trust4 -o - printed data, left
  files and exited 139. Use a fresh prefix starting with a letter.
  With -t 1 (default), fastq-extractor can ignore extra trailing mate, barcode
  or UMI records and run-trust4 can return 0 with reports. Fix any mismatch.
  Counts cannot prove pairing. --noExtraction uses just the first file per
  stream. Supply one per stream. Multithreaded sorting may use more RAM.
  Use --stage 1-3 only with matching intermediates. Missing files can cause an
  empty annotation at 2 or header-only success at 3. Stage 4 can skip all work.
  Prefer a fresh stage 0 run. Check stderr and rows, even after exit 0.
  --clean 2 can delete old files. --clean 1 can leave single-end _toassemble.fq.
  trust-smartseq.pl needs -1 LIST even for single-end. On Mac Docker, omitting
  -1 gave exit 255 before opening outputs. A missing LIST gave a "readline()
  on closed filehandle FP1" warning and ran no child. If a file in LIST was
  missing, a child failed. Either way, the script can exit 0 and overwrite
  results with only a report header and empty AIRR and annotation files.
  Verify a readable nonempty LIST, each input and all outputs. Run alone in a
  new directory. Cleanup can delete tmp_smartseq_*. Omit unsupported --cgeneEnd.
  FilterAnnotatedAssembly.pl rejects modern _annot.fa. Use legacy input only.
  trust-example-test.sh can report a mismatch and exit 0. Use the example above
  and check its tables. Run the script only in a fresh writable install copy.
  combinatorial-barcode-whitelistgen.py materializes the full product. Keep it
  small. Empty inputs can succeed empty. Duplicate keys can collapse in the map.
  Use unique, nonempty keys. Check line counts, stdout, exit and map together.
  --translate-output overwrites files and can fail after printing the list.
  BuildImgt*.pl can leave partial files from mutable URLs. Pin GENE-DB below.
Optional IMGT GENE-DB pinning (offline bundled files, no automatic downloads)
  Use real directories without links. Set SNAPSHOT and approved SHA256 in SHA.
  ROOT="$HOME/.local/share/taffish/databases/trust4"
  mkdir -p "$ROOT" && cd "$ROOT"
  Save the original here as imgt-original.fa. Use one writer per physical root.
  Mac host and VM locks may differ. With Docker holding the lock, Podman still
  prepared another snapshot. No damage seen. Share read-only once complete.
  taf-trust4 trust4-reference --db-root . --species Homo_sapiens \
    --snapshot "$SNAPSHOT" --sha256 "$SHA" --source-file imgt-original.fa
  Use --dry-run to preview or --verify to check a prepared member. Explicit
  --download can replace --source-file. The mutable URL must match the SHA.
  Keep old members intact. Use a new snapshot name if verification fails.
  Prepared file is $ROOT/$SNAPSHOT/Homo_sapiens/reference.fa.
  Admins can use /usr/local/share/taffish/databases/trust4 or
  /opt/taffish/databases/trust4 for read-only reuse by ordinary users.
Read-only sharing (ROOT = prepared host root, ONE pair in your data directory)
    export TAFFISH_CONTAINER_BACKEND=docker
    export TAFFISH_DOCKER_RUN_ARGS="--volume=$ROOT:/references:ro"
    export TAFFISH_CONTAINER_BACKEND=podman
    export TAFFISH_PODMAN_RUN_ARGS="--volume=$ROOT:/references:ro"
    export TAFFISH_CONTAINER_BACKEND=apptainer
    export TAFFISH_APPTAINER_RUN_ARGS="--bind=$ROOT:/references:ro"
  Use --ref /references/$SNAPSHOT/Homo_sapiens/reference.fa. No auto-mount.
More help at https://github.com/taffish/trust4
  taf-trust4 run-trust4  v1.1.11-r660 usage, nonzero. Rejects --help, --version.
  taf-trust4 --help (-h) or --version (-v) shows app help or package version.
  taf-trust4 --compile    Print generated wrapper shell.
