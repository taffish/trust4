# TRUST4

TRUST4 reconstructs T-cell and B-cell receptor sequences from bulk or single-cell sequencing data.

TRUST4 is developed by the [TRUST4 project](https://github.com/liulab-dfci/TRUST4). [TAFFISH](https://taffish.com) maintains this package and its container images.

> If you find TAFFISH useful in your research, please [cite our paper](https://doi.org/10.1093/bioinformatics/btag825).

**TAFFISH Tool** · `trust4` · `1.1.11-r1`

📖 **Usage guide** — See how to install and use this version on [TAFFISH Hub](https://taffish.github.io/en/apps/trust4/1.1.11-r1/).\
📦 **Container images** — Available on [Docker Hub](https://hub.docker.com/r/taffish/trust4) and [GHCR](https://github.com/taffish/trust4/pkgs/container/trust4).

**[Installation](#installation) · [Data and Databases](#data-and-databases) · [Quick Start](#quick-start) · [Usage](#usage) · [Inputs and Outputs](#inputs-and-outputs) · [Technical Details](#technical-details) · [Citation](#license-and-citation)**

## What's Included

**TRUST4 1.1.11** includes human and mouse receptor reference files. Select a program after the TAFFISH launcher.

- **Reconstruction and annotation** include `run-trust4`, `trust4`, `bam-extractor`, `fastq-extractor` and `annotator`. For BAM input, use `run-trust4`. Direct `trust4` rejects its advertised `-b` option.
- **Reports and statistics** include `trust-simplerep.pl`, `trust-airr.pl`, `airr-imgtgap.py`, `trust-cluster.py` and `trust-stats.py`. The statistics script groups by amino acid even when given `--ntaa nt`.
- **Barcode utilities** include `trust-barcoderep.pl`, `barcoderep-expand.py`, `barcoderep-filter.py`, `trust-barcoderep-to-10X.pl` and `combinatorial-barcode-whitelistgen.py`.
- **Assembly scripts** include `GetFullLengthAssembly.pl` and `FilterAnnotatedAssembly.pl`. The latter accepts legacy input only.
- **Reference tools** include `BuildDatabaseFa.pl` and `trust4-reference` for separately managed data. The legacy `BuildImgtAnnot.pl` and `BuildImgtVquestAnnot.pl` download mutable data and can leave partial files.

Use a fresh directory. `run-trust4` can overwrite results, and `--clean 2` can delete old files. `trust-smartseq.pl` can replace reports after a child failure and delete existing `tmp_smartseq_*` files during cleanup. Verify outputs even after a successful exit.

## Installation

New to TAFFISH? [Install TAFFISH](https://github.com/taffish/taffish-docs/blob/main/en/quick-start.en.md#install-taffish) and prepare a supported container backend first.

Container platforms: `linux/amd64`, `linux/arm64`.

```sh
taf update
taf install trust4 1.1.11-r1
```

## Data and Databases

<details>
<summary>Resources, Databases, and Platform</summary>

Bundled human/mouse receptor FASTA/list data are about 1.7 MB, fixed by the source
archive and per-file SHA256 inventory. They need no download or shared host cache.
Genome FASTA/GTF and custom genomic `-f` files are project-specific inputs, not
automatically acquired. For mouse CDR1/2 annotation use `--imgtAdditionalGap TRAV:7,83`.

Optional IMGT GENE-DB data form a selectable species family. `trust4-reference`
exists because the legacy downloaders lack pinning, locking and atomic installation.
It requires an exact species, immutable local snapshot ID and approved original
source SHA256. It preserves IMGT gaps, selects IG/TR records and converts headers
using TRUST4's convention. This does not regenerate a genome-coordinate `-f` file
or promise that every species contains constant-region data needed by your analysis.

The official mutable bulk GENE-DB source is approximately 6.4 MB (December 2026).
This is the smallest transport unit available at that URL. Only the selected
species is installed, never an automatic whole-family installation. A cached
original is shared among subsequent species selections with the same digest.

For a personal installation, place the approved original in the chosen directory.

```sh
ROOT="$HOME/.local/share/taffish/databases/trust4"
mkdir -p "$ROOT" && cd "$ROOT"
# Set SNAPSHOT and SHA to the approved original source's identity.
taf-trust4 trust4-reference --db-root . --snapshot "$SNAPSHOT" \
  --species Homo_sapiens --sha256 "$SHA" --source-file imgt-original.fa --dry-run
# Remove --dry-run to install. Explicit --download can replace --source-file.
```

Look for `ROOT/SNAPSHOT/SPECIES/{reference.fa,manifest.json,NOTICE.txt}`. The manifest
records source URL/digest/bytes, output digest, species, selection policy, changes and license. Existing
members are verified and skipped, never overwritten. `--verify` works on read-only
mounts. Corrupt/mismatched members fail closed. Use a new snapshot ID for new data.
Selection isolates species, merges only the chosen accession's fragments for each
consecutive allele, and rejects empty selected sequences before installation.
The selection policy stays `exact-species-first-accession-v1`. A single balanced
parenthesized alphanumeric token in a public identifier is now preserved literally.
Members without this policy identity fail verification. Prepare into a new snapshot
directory and keep the old member intact.
The digest must come from a trusted saved snapshot. Computing it from an unreviewed
download cannot establish authenticity. The fixed source URL is printed by
`--dry-run`. Use HTTPS and respect upstream access controls. `--download` is opt-in.

Use real directories without `..`, with a private writable `.cache`. The helper
rejects links along the resource path and expects single-link regular files.
Use a Linux backend with `/proc/self/fd`, file locking and atomic no-replace
renames on the chosen filesystem. A plan previews paths and identity only.
`--verify` checks a prepared member against local metadata and the specified
identity. Protect that metadata and keep the original approved digest separately.

Prepare one snapshot at a time from one environment per physical `--db-root`.
Share completed members read-only. Preparation requires 64 MiB free. Its
nonblocking lock only coordinates writers that share a working file lock.
On the tested Mac, a host lock did not block either VM. With the Docker VM
holding the lock, the Podman VM could prepare a different snapshot in the same
root. Contention inside either VM was rejected. We did not test the reverse
direction or concurrent writes to one member. We saw no damage.

The helper validates staged content before atomic installation. The member has
mode 0755 and its files have mode 0644. curl has bounded retries/timeouts
and resumable `.part` downloads. A server refusing ranges requires removal or
quarantine of that exact partial file. A checksum mismatch stops installation.
There is no destructive `--force` or automatic cache prune. After a crash,
leave unverified staging files aside. Owners may remove
the specific `.cache/SHA.fasta` or `.part` after checking no preparation is active.
Prepared references do not depend on those cached originals.

For site use, an administrator performs the same operation in
`/usr/local/share/taffish/databases/trust4` or `/opt/taffish/databases/trust4`, with
traversable parent directories. Ordinary users only need the prepared member,
not write access or another download. Shared filesystem identity/mount permissions
remain site policy. We test the equivalent read-only prepared-root mechanism in
a private directory. Production root-owned installations were outside this test.

</details>

## Quick Start

Use an existing TRUST4 report at `results/sample_report.tsv`.

```sh
taf-trust4-v1.1.11-r1 trust-stats.py -r results/sample_report.tsv
```

Read the statistics printed for that report.

## Usage

Start in a private writable directory with a fresh output prefix.

```sh
taf-trust4 run-trust4 -f /opt/trust4/hg38_bcrtcr.fa \
  --ref /opt/trust4/human_IMGT+C.fa -1 reads_1.fq.gz -2 reads_2.fq.gz \
  -t 4 --od results -o sample
taf-trust4 trust-stats.py -r results/sample_report.tsv
```

`trust-stats.py` groups by amino acid within each chain in both supported
formats. It accepts `--ntaa` but ignores its value. The default, `--ntaa aa`,
`--ntaa nt` and even `--ntaa not-a-mode` all exited 0 with identical output
on the bundled report. The script uses the fourth field in `TRUST4_report`
and the sixth comma-separated field of each chain entry in
`TRUST4_barcode_report`. Avoid this switch for nucleotide-level grouping.

Try the bundled example offline.

```sh
taf-trust4 run-trust4 -f /opt/trust4/hg38_bcrtcr.fa \
  --ref /opt/trust4/human_IMGT+C.fa -b /opt/trust4/example/example.bam \
  -t 1 --od example-results -o example
```

Use `run-trust4` (also the default) for `-b`. The direct `trust4` program
lists `-b` in its usage but rejected the BAM with exit 1.

In BAM mode, place `--mateIdSuffixLen` before the other extra extraction
options. With `--abnormalUnmapFlag --mateIdSuffixLen 0`, `run-trust4` passed
`-u--mateIdSuffixLen 0` to `bam-extractor`. The driver exited 2 in a test
with the example's explicit thread, directory and prefix options and 1 in
another test without those options. Treat any nonzero status as a failure.
Reversing the order or using `--mateIdSuffixLen 0` alone produced a report.
The way the command is assembled also puts preceding `--barcode` or `--UMI`
values at risk of merging with that option. Those orders were not tested.
Check the `SYSTEM CALL` line on stderr for separate arguments.

### Command Mode

`taf-trust4 run-trust4` prints the upstream usage and exact version banner and
exits nonzero. Upstream rejects `--help` and `--version`.
`taf-trust4 -h`/`-v` are wrapper help/version. Option-leading default arguments
also work (`taf-trust4 -f ...`). Explicit `run-trust4` makes the command boundary
unambiguous. `taf-trust4 COMMAND ...` exposes other included executables.
`--` ends wrapper option parsing and still permits command dispatch, for example
`taf-trust4 -- combinatorial-barcode-whitelistgen.py --help`.
`taf-trust4 --compile` previews the generated shell. Use simple file names and
arguments, without whitespace, substitutions or shell metacharacters. Both the
launcher and upstream use shell text. Keep original files outside run directories.

For `bam-extractor` usage, run `taf-trust4 bam-extractor` without arguments
(stderr, exit 0). Each of `--help` and `--version` produced an unknown-option
diagnostic and exit 139. For the suite version use the `taf-trust4 run-trust4`
banner above.

Three spellings in upstream examples or usage text fail in this version.

| Command | Rejected spelling | Exit | Accepted spelling |
| --- | --- | --- | --- |
| `run-trust4` | `--read-format` | 255 | `--readFormat` |
| `annotator` | `--needReveserComplement` | 1 | `--needReverseComplement` |
| `annotator` | `--imgtAddtionalGap` | 1 | `--imgtAdditionalGap` |

The first two appear in the upstream README and the last in `annotator`
usage. Check stderr even with the accepted forms. In particular,
`--imgtAdditionalGap` can produce a warning and still exit 0.

### Backend Usage and Capability Matrix

Choose the backend with `TAFFISH_CONTAINER_BACKEND`. Both native architectures
run Docker and Podman. The amd64 checks also cover Apptainer. Select storage
with `--db-root` and analysis files with `-f` and `--ref`. The wrapper has no
reference auto-discovery or implicit download. Use these explicit mounts for a
shared or personal root. Resolve ROOT to a physical path before mounting it.
Check site permissions and other backend mounts, including the home directory.

Set ROOT on the host. From the data directory choose one backend and provide
`--ref /references/SNAPSHOT/SPECIES/reference.fa` using the prepared member.

| Backend | Selection and read-only resource mount |
| --- | --- |
| Docker | `export TAFFISH_CONTAINER_BACKEND=docker; export TAFFISH_DOCKER_RUN_ARGS="--volume=$ROOT:/references:ro"` |
| Podman | `export TAFFISH_CONTAINER_BACKEND=podman; export TAFFISH_PODMAN_RUN_ARGS="--volume=$ROOT:/references:ro"` |
| Apptainer | `export TAFFISH_CONTAINER_BACKEND=apptainer; export TAFFISH_APPTAINER_RUN_ARGS="--bind=$ROOT:/references:ro"` |

Preparation needs a writable bound root. Ordinary use can read a read-only member
and write only to the working and output directories. If a file is missing, confirm
the bind and paths inside the container. Correct permissions or obtain the approved
snapshot before retrying. Keep shared storage protected.

### Other upstream limits

`FilterAnnotatedAssembly.pl` rejects modern `*_annot.fa` with `Wrong format`.
Use legacy input only. For the distinct modern full-length extraction task, use
`GetFullLengthAssembly.pl`. `BuildImgtAnnot.pl` downloads mutable files and
`BuildImgtVquestAnnot.pl` uses legacy recursive HTTP requests. Both can leave
partial files. Their online services were not tested. Use a new scratch directory
for legacy calls and `trust4-reference` for checksum-pinned GENE-DB snapshots.

### TAFFISH help

```sh
taf-trust4-v1.1.11-r1 --help
```

See [this release on TAFFISH Hub](https://taffish.github.io/en/apps/trust4/1.1.11-r1/) for the original help and, where available, structured guides, parameters and command previews.

## Inputs and Outputs

### Inputs

| Input | Meaning | Boundary |
| --- | --- | --- |
| `-b sample.bam` | Mapped/unmapped sequencing reads | Match genome coordinates in `-f`. CRAM is unsupported |
| `-1 R1 -2 R2` or `-u reads` | Paired/single FASTQ | gzip accepted. Keep paired reads synchronized |
| `-f receptor.fa` | Receptor sequences with genome coordinates for BAM | FASTQ can instead use IMGT here. Human hg19/hg38 and mouse GRCm38/GRCm39 included |
| `--ref reference.fa` | Detailed IMGT receptor annotation | Human/mouse included. Explicit custom species is optional |
| `--barcode`, `--UMI`, `--readFormat` | Tags for BAM or read-matched sequence files/layout | Use the upstream interface for the experimental protocol |

### Check the inputs and results

- Verify counts **and record order** across reads, mates, barcodes and UMIs before
  running. With `run-trust4`'s default `-t 1`, `fastq-extractor` can stop at
  the end of the primary stream and ignore extra trailing R2, barcode or UMI
  records. Affected runs returned 0 with the same report bytes as corrected
  inputs. Neither that report nor the exit code reveals the loss. Counting
  the original records detects unequal lengths but cannot prove correct
  pairing. Stop, fix the files from originals and rerun in a clean directory.
  Changing threads is no guarantee.
- `--noExtraction` uses only the first file in each supplied stream. Supply one
  per stream. A successful run with extra files can silently omit data.
- Look under `--od DIR` for `PREFIX_report.tsv`, `PREFIX_airr.tsv`,
  `PREFIX_annot.fa` and intermediates. Barcode runs add barcode tables. Check
  stderr, nonempty rows, headers and matching files for this run. A failure can
  leave older results in place. Reusing `-o PREFIX` can overwrite files.
- **Protect assignment files.** Give `annotator --readAssignment FILE` a
  nonempty, unused filename in a private directory writable by the running
  process. It tries to open the file for writing during option parsing.
  In native and wrapped Mac Docker tests, opening an existing writable file
  truncated it to zero bytes even when a later misspelled option caused exit 1.
  Without `-r`, another test exited 0 with an empty file.
  Even with valid `-r` input, an empty filename, a missing parent directory or
  a path without write access led to exit 0 with no warning about the failed
  open. Other output looked normal, but no new assignment file appeared.
  An existing file on a read-only mount stayed unchanged. Keep originals
  separate and use matching `-r` input from the same run. A new writable path
  produced assignment rows. Verify that **this run** created the file and
  that it contains the expected rows before using it.
- For `run-trust4 --outputReadAssignment`, use a fresh prefix and omit
  `--skipReadRealign` when you need assignments. With both flags the wrapped
  Mac Docker example exited 0 but left `PREFIX_assign.out` empty. The run
  without the skip flag produced rows. Keep originals separate and check the
  actual assignment rows even after exit 0.
- Choose a fresh prefix starting with a letter. On Mac Docker, when the
  effective prefix started with `-` (`-o -` or `-o -stem`), direct `trust4`
  wrote to stdout and still created an `_assembled_reads.fa` file. With no
  `--od`, `run-trust4 -o -` exited 139 in both native and wrapped tests,
  leaving nonempty stdout, intermediate files and an empty annotation.
  Discard partial results. A new ordinary prefix restored report generation.
- Use `--stage 1`, `2` or `3` only with the matching intermediates. Missing inputs
  can fail at stage 1, leave an empty annotation at 2 or produce only headers
  with exit 0 at 3. Stage 4 can exit 0 without doing any work. Restart at 0 in
  a fresh directory when provenance is uncertain. `--clean 1` can leave the
  single-end `_toassemble.fq`. `--clean 2` can delete other files matching the
  prefix, including older `_toassemble*` files. Isolate each run.
- `trust-smartseq.pl` requires `-1 LIST` even for single-end runs. In native
  and wrapped Mac Docker tests, omitting `-1` caused exit 255 before the
  script opened any output. All three existing files stayed intact.
  Giving a nonexistent list path triggered a `readline() on closed filehandle FP1`
  warning on stderr and launched no child. When the list was readable but a
  listed file was missing, a child ran and failed. In both cases the script
  exited 0 and overwrote the old report with just its header, leaving empty
  AIRR and annotation files. Check that the list exists, is readable and
  nonempty, then verify every listed path. Run alone in a fresh directory.
  Check stderr, child diagnostics and the contents of all three outputs.
  Successful cleanup can delete pre-existing `tmp_smartseq_*` files.
  Omit `--cgeneEnd`, which this script lists in its usage but rejects.
- `combinatorial-barcode-whitelistgen.py` materializes the Cartesian product.
  Use small nonempty lists. Check the expected product and uniqueness before
  using stdout. Empty input can succeed with empty output. With `--input-translate`,
  duplicate keys or identical concatenations can shrink the translation map.
  `--translate-output` overwrites its destination and may fail after the list
  reaches stdout. Use a new writable path and check exit, row counts and the
  map together. Discard incomplete output.
- `trust-example-test.sh` can print a comparison failure with exit 0. Only run
  it in a fresh writable copy of the installation. Prefer the explicit bundled
  example above and inspect the actual files. No installation-directory writes
  are required by the main commands.

## Technical Details

Release: [v1.1.11-r1](https://github.com/taffish/trust4/tree/v1.1.11-r1) · [Package manifest](https://github.com/taffish/trust4/blob/4730fc2872f8010376e5690e8351a42588dd5d12/taffish.toml) · Image: `ghcr.io/taffish/trust4:1.1.11-r1`

<details>
<summary>Package overview</summary>

`trust4` packages [TRUST4](https://github.com/liulab-dfci/TRUST4) for TAFFISH.

The `trust4` tool provides `taf-trust4`. This release pairs
[TRUST4 v1.1.11](https://github.com/liulab-dfci/TRUST4/releases/tag/v1.1.11)
(commit `7083058bbf9ecbe61b57cf029df657389909185e`, banner `v1.1.11-r660`)
with TAFFISH package `1.1.11-r1` and image `ghcr.io/taffish/trust4:1.1.11-r1`.
Install the fixed version with
`taf install trust4 1.1.11-r1`.

Relative to 1.1.10, upstream changes J annotation and read sorting, adds count
checks in the main program and supplies `combinatorial-barcode-whitelistgen.py`.
Existing commands and references stay available. Allow extra memory for
multithreaded sorts. Check file synchronization before running. Extraction
can drop trailing records before the main program checks the counts.

</details>

<details>
<summary>What This App Packages</summary>

TRUST4 reconstructs T-cell/B-cell receptor repertoires from bulk and single-cell
sequencing. The thin wrapper defaults to `run-trust4` and preserves automatic
command mode. C++ programs are compiled from the fixed source on native Linux
amd64 and arm64. No GPU, desktop or web server is needed.

</details>

<details>
<summary>Scope</summary>

The app supports BAM and plain/gzip FASTQ extraction, receptor assembly and annotation,
paired/single-end input, barcode/UMI and read-layout options, SMART-seq orchestration,
AIRR/per-barcode reports, diversity statistics, clustering, full-length extraction,
reference construction, human/mouse reference files and official tiny examples.
All upstream root Perl scripts and `scripts/` helpers remain available.

Supply any alignment tools, full genomes and external prediction tools separately.
The package has no SAMtools CLI, CRAM reader, plugin, GUI or required web service.

</details>

<details>
<summary>Container Contents</summary>

| Contents | Purpose |
| --- | --- |
| `run-trust4`, `trust4`, `bam-extractor`, `fastq-extractor`, `annotator` | Main pipeline and four native components |
| `trust-airr.pl`, `trust-barcoderep.pl`, `trust-simplerep.pl`, `trust-smartseq.pl` | Report conversion and SMART-seq |
| `BuildDatabaseFa.pl`, `BuildImgtAnnot.pl`, `BuildImgtVquestAnnot.pl` | Upstream reference preparation |
| `FilterAnnotatedAssembly.pl`, all nine scripts in `/opt/trust4/scripts` | Original post-analysis interfaces, with legacy boundaries below |
| `trust4-reference` | Explicit checksum-pinned single-species reference preparation |
| Perl, Python 3 standard library, zlib, libstdc++, curl, wget, core shell utilities | Runtime support without pip or Conda |
| `/opt/trust4/{example,mouse,licenses,provenance}` | Examples, mouse references, attribution and source/reference checksums |

The old SAMtools 0.1.19 `libbam` is statically linked into `bam-extractor`. Its MIT
notice is preserved with the component notices. Compiler/headers/static archives/build source do not enter
the runtime stage. `trust-cluster.py` has its existing shebang moved from line 3
to line 1 so direct command mode works. The package preserves the pinned upstream algorithms and reference files.

</details>

<details>
<summary>Testing</summary>

Ten independent offline smoke modes cover identity, help, BAM, paired gzip and
single FASTQ, barcode/UMI files and reports, postprocessing, SMART-seq,
reference handling, the new combinations script and negative inputs. Each uses
fresh scratch. The combined existence check covers 37 commands. The bundled
BAM comparison checks all columns and normalizes row order and the example's
tied IGHJ6*03/*04 choice. The checks cover file formats and command behavior.
They do not assess biological accuracy, every protocol, species or cohort size.

Native Linux amd64 and arm64 builds passed normal, read-only and unprivileged
read-only Docker and Podman smoke. An ordinary user tested a read-only amd64
Apptainer SIF. All five combinations ran the generated wrapper and read-only
resource tests. Of 90 unequal-count cases, 75 failed as expected. The other 15
showed the single-threaded trailing-record problem described above.

The December 2026 public GENE-DB test file (6,378,182 bytes) had SHA256
`04253da6e818fb76460c615bcf32f56c797fcf3549ebdff250298891cdfeeb5a`.
Explicit import and download produced the same 1,512-record human member.
The bundled example read it from a read-only bind on each tested backend.
These figures identify a fixed test snapshot. The live URL can change.

Docker reports 171,601,313 bytes for amd64 and 198,265,986 bytes for arm64.
`/opt/trust4` uses roughly 3 MiB. Multi-stage compilation, stripping and
same-layer cache cleanup keep build tools and temporary downloads out of the
runtime image. Remaining libraries, interpreters, examples and notices support
the documented commands and redistribution.

</details>

## License and Citation

TAFFISH packaging: `Apache-2.0`.

Upstream license information: MIT; SAMtools libbam and klib components: MIT, RAZF: BSD-2-Clause; IMGT reference data: CC-BY-4.0.

TAFFISH packaging uses Apache-2.0. TRUST4, linked SAMtools libbam, klib and
BGZF use MIT terms. RAZF uses BSD-2-Clause. Component notices remain installed.
IMGT data are provided under CC BY 4.0 according to the
[current IMGT terms](https://www.imgt.org/about/termsofuse.php), effective July 2026.
Respect the [automated-access policy](https://www.imgt.org/IMGTinformation/botpolicy.php).
Source/checksum and attribution notices are installed under `/opt/trust4` and copied
into prepared resources. No IMGT tool license or endorsement is implied.

Cite Song et al., TRUST4, Nature Methods (2021),
[doi:10.1038/s41592-021-01142-2](https://doi.org/10.1038/s41592-021-01142-2), and the
[appropriate IMGT references](https://www.imgt.org/about/CitingIMGT.php), including
Sanou et al., IMGT at scale (2025), doi:10.1093/nar/gkaf1024.

### Citing TAFFISH

Han K et al. [TAFFISH: shell-native command-level reproducibility for bioinformatics](https://doi.org/10.1093/bioinformatics/btag825). *Bioinformatics*. 2026;42(12):btag825.
