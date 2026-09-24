# trust4

`trust4` packages [TRUST4](https://github.com/liulab-dfci/TRUST4) for TAFFISH.

Package identity: `trust4`, command `taf-trust4`, kind `tool`, version
`1.1.10-r1`, TAFFISH packaging license Apache-2.0. Upstream tag `v1.1.10`,
commit `4032f90b82b3cca6d56aaa7645cc7ee51dd3889c`, runtime banner `v1.1.10-r639`.
Container: `ghcr.io/taffish/trust4:1.1.10-r1`. After publication and Hub indexing,
install the fixed app with `taf install taf-trust4-v1.1.10-r1`.

## What This App Packages

TRUST4 reconstructs T-cell/B-cell receptor repertoires from bulk and single-cell
sequencing. The thin wrapper defaults to `run-trust4` and preserves automatic
command mode. C++ programs are compiled from the fixed source on native Linux
amd64 and arm64. No GPU, desktop or web server is needed.

## Scope

Included: BAM and plain/gzip FASTQ extraction, receptor assembly and annotation,
paired/single-end input, barcode/UMI and read-layout options, SMART-seq orchestration,
AIRR/per-barcode reports, diversity statistics, clustering, full-length extraction,
reference construction, human/mouse reference files and official tiny examples.
All upstream root Perl scripts and `scripts/` helpers remain available.

Not included: a read aligner, the SAMtools command suite, CRAM support, full reference
genomes, external epitope predictors or scientific validation of arbitrary datasets.
Upstream recommends TCRMatch as an independently invoked downstream consumer,
including its external web portal; it is not a TRUST4 GUI/plugin/runtime dependency.
The pinned distribution has no package extras, GUI entry points or required GUI
companion. Therefore the GUI/service checklist is not applicable.

## Container Contents

| Contents | Purpose |
| --- | --- |
| `run-trust4`, `trust4`, `bam-extractor`, `fastq-extractor`, `annotator` | Main pipeline and four native components |
| `trust-airr.pl`, `trust-barcoderep.pl`, `trust-simplerep.pl`, `trust-smartseq.pl` | Report conversion and SMART-seq |
| `BuildDatabaseFa.pl`, `BuildImgtAnnot.pl`, `BuildImgtVquestAnnot.pl` | Upstream reference preparation |
| `FilterAnnotatedAssembly.pl`, all eight scripts in `/opt/trust4/scripts` | Original post-analysis interfaces, with legacy boundaries below |
| `trust4-reference` | Explicit checksum-pinned single-species reference preparation |
| Perl, Python 3 standard library, zlib, libstdc++, curl, wget, core shell utilities | Complete runtime dependencies; no pip/Conda stack |
| `/opt/trust4/{example,mouse,licenses,provenance}` | Examples, mouse references, attribution and source/reference checksums |

The old SAMtools 0.1.19 `libbam` is statically linked into `bam-extractor`; its MIT
notice is preserved. Compiler/headers/static archives/build source do not enter
the runtime stage. `trust-cluster.py` has its existing shebang moved from line 3
to line 1 so direct command mode works. Algorithms and reference bytes are unchanged.

## Usage

Start in a writable directory containing your input reads:

```sh
taf-trust4 run-trust4 -f /opt/trust4/hg38_bcrtcr.fa \
  --ref /opt/trust4/human_IMGT+C.fa -1 reads_1.fq.gz -2 reads_2.fq.gz \
  -t 4 --od results -o sample
taf-trust4 trust-stats.py -r results/sample_report.tsv
```

An executable example requiring no external data:

```sh
taf-trust4 run-trust4 -f /opt/trust4/hg38_bcrtcr.fa \
  --ref /opt/trust4/human_IMGT+C.fa -b /opt/trust4/example/example.bam \
  -t 1 --od example-results -o example
```

## Command Mode

`taf-trust4 run-trust4` prints the upstream usage and exact version banner and
exits nonzero by upstream design. It does **not** implement `--help` or `--version`.
`taf-trust4 -h`/`-v` are wrapper help/version. Option-leading default arguments
also work (`taf-trust4 -f ...`); explicit `run-trust4` makes the command boundary
unambiguous. `taf-trust4 COMMAND ...` exposes other included executables.

## Inputs

| Input | Meaning | Boundary |
| --- | --- | --- |
| `-b sample.bam` | Mapped/unmapped sequencing reads | Match genome coordinates in `-f`; no CRAM |
| `-1 R1 -2 R2` or `-u reads` | Paired/single FASTQ | gzip accepted; keep paired reads synchronized |
| `-f receptor.fa` | Receptor sequences; genomic coordinates required for BAM | FASTQ can instead use IMGT here; human hg19/hg38 and mouse GRCm38/GRCm39 included |
| `--ref reference.fa` | Detailed IMGT receptor annotation | Human/mouse included; explicit custom species is optional |
| `--barcode`, `--UMI`, `--readFormat` | Tags for BAM or read-matched sequence files/layout | Use the upstream interface for the experimental protocol |

## Output Notes

`--od DIR -o PREFIX` writes report TSV, AIRR TSV, annotated FASTA and intermediate
files under DIR. Barcode runs also produce a barcode report. Use a new prefix:
upstream can overwrite existing files. `--clean` changes intermediate retention;
`--stage` requires consistent existing intermediates and is not an automatic resume
manager. SMART-seq uses `tmp_smartseq_*` in its current directory: use a private run
directory for each invocation. No output/index/cache is required beside `/opt/trust4`.

## Resources, Databases, and Platform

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

The official mutable bulk GENE-DB source is approximately 6.4 MB (September 2026).
This is the smallest transport unit available at that URL; only the selected
species is installed, never an automatic whole-family installation. A cached
original is shared among subsequent species selections with the same digest.

Personal preparation (place the original GENE-DB file in this directory first):

```sh
ROOT="$HOME/.local/share/taffish/databases/trust4"
mkdir -p "$ROOT"
cd "$ROOT"
# Set SNAPSHOT and SHA to the approved original source's identity.
taf-trust4 trust4-reference --db-root . --snapshot "$SNAPSHOT" \
  --species Homo_sapiens --sha256 "$SHA" --source-file imgt-original.fa --dry-run
# Remove --dry-run to install. Explicit --download can replace --source-file.
```

Output: `ROOT/SNAPSHOT/SPECIES/{reference.fa,manifest.json,NOTICE.txt}`. The manifest
records source URL/digest/bytes, output digest, species, selection policy, changes and license. Existing
members are verified and skipped, never overwritten; `--verify` works on read-only
mounts. Corrupt/mismatched members fail closed. Use a new snapshot ID for new data.
Selection isolates species, merges only the chosen accession's fragments for each
consecutive allele, and rejects empty selected sequences before installation.
An older preparation without this selection-policy identity is rejected; prepare
into a new snapshot directory, never silently overwrite the old member.
The digest must come from a trusted saved snapshot; computing it from an unreviewed
download records identity, not authenticity. The fixed source URL is printed by
`--dry-run`; HTTPS only, no mirror/access-control bypass. `--download` is opt-in.

Preparation serializes via a nonblocking lock; it requires 64 MiB free, uses a
private cache/staging area, validates before atomic promotion, and sets public
directories to 0755 and prepared files to 0644. curl has bounded retries/timeouts
and resumable `.part` downloads. A server refusing ranges requires removal or
quarantine of that exact partial file; checksum mismatch never becomes ready.
There is no destructive `--force` or automatic cache prune. Owners may remove
the specific `.cache/SHA.fasta` or `.part` after checking no preparation is active;
prepared references do not depend on those cached originals.

For site use, an administrator performs the same operation in
`/usr/local/share/taffish/databases/trust4` or `/opt/taffish/databases/trust4`, with
traversable parent directories. Ordinary users only need the prepared member,
not write access or another download. Shared filesystem identity/mount permissions
remain site policy. We test the equivalent read-only prepared-root mechanism in
a private directory; no production root-owned system installation is claimed.

## Backend Usage and Capability Matrix

Core commands work identically on Docker, Podman and Apptainer. Set
`TAFFISH_CONTAINER_BACKEND` to choose one. Native platforms are Linux amd64/arm64.
Optional shared roots use explicit mounts; there is intentionally no automatic
host discovery, environment override or disable switch: the thin entry point does
not auto-select references and the built-in references are already offline.
`--db-root` selects installation storage and `-f`/`--ref` select analysis files.
This manual fallback is always available, including for personal prepared roots.
Resolve a symlinked host ROOT with `cd "$ROOT" && pwd -P` before mounting it;
prepared members are regular files, and files outside the selected bind are not visible.

Set ROOT to the chosen host root, then select one backend and run from your data
directory with `--ref /references/SNAPSHOT/SPECIES/reference.fa`:

| Backend | Selection and read-only resource mount |
| --- | --- |
| Docker | `export TAFFISH_CONTAINER_BACKEND=docker; export TAFFISH_DOCKER_RUN_ARGS="--volume=$ROOT:/references:ro"` |
| Podman | `export TAFFISH_CONTAINER_BACKEND=podman; export TAFFISH_PODMAN_RUN_ARGS="--volume=$ROOT:/references:ro"` |
| Apptainer | `export TAFFISH_CONTAINER_BACKEND=apptainer; export TAFFISH_APPTAINER_RUN_ARGS="--bind=$ROOT:/references:ro"` |

These are optional site policy flags, not an intrinsic app requirement. Installation
runs from a writable bound root; analysis uses read-only resources and writes to the
current data/output directory. There is no implicit network fallback on missing data.

## Boundaries

- Upstream builds shell command strings internally: paths/prefixes must not contain
  whitespace or shell metacharacters. Work with safe relative names in your data directory.
- `FilterAnnotatedAssembly.pl` accepts an older annotated format, not modern
  `*_annot.fa`; use current `GetFullLengthAssembly.pl` for the modern full-length task.
- `BuildImgtAnnot.pl` retains its original mutable download and temporary-file behavior.
  `BuildImgtVquestAnnot.pl` retains its legacy HTTP recursive-download workflow.
  Both remain available but are not the reproducible/offline preparation route;
  live V-QUEST service compatibility is not validated. Prefer `trust4-reference`.
- TCRMatch, genome alignment and manuscript evaluation pipelines are separate steps.
  Large cohorts, every species, all barcode protocols and scientific accuracy are
  outside tiny packaging smoke. No unsupported claim of GUI functionality is made.

## Troubleshooting

- Upstream usage exits nonzero: expected with no arguments; do not pass unsupported
  `--help`/`--version`. Wrapper help is `taf-trust4 -h`.
- Missing file in container: keep inputs under the current bound directory or use
  explicit backend mounts. Do not assume arbitrary host paths are visible.
- Empty/incorrect repertoire: verify input quality, species, genome build, protocol
  and reference completeness. Packaging tests are not biological validation.
- Reference checksum/permission error: preserve the diagnostic and fix the approved
  source or root ownership; do not weaken validation or make system roots world-writable.

## Testing

Nine independent offline modes cover identity, help, BAM, paired gzip/single FASTQ,
barcode/UMI plus report conversion, post-processing, SMART-seq, reference preparation
and negative inputs. Each uses fresh scratch, never another mode's outputs. Combined
exist and all 36 individual exist probes are separate. The BAM comparison keeps
all report columns while normalizing the pinned example's tied IGHJ6*03/*04 allele
assignment and row order; it does not require architecture-dependent ordering.

Candidate validation covers native amd64/arm64 builds and Docker functional smoke.
On amd64, Docker and Podman normal/read-only smoke and actual ordinary-user
Apptainer SIF smoke pass independently. Real wrappers for all three backends verify
help/version/compile, BAM output and read-only resource bind/write rejection.
The final checklist and exact receipts are maintained separately from the app;
this is a prepared candidate, not a published release. No backend exception is used.
Arm64 Podman/Apptainer are `not separately validated`: backend behavior is generic,
with no architecture-specific runtime args, device, GPU or GUI coupling. Publication
must still produce both manifests and pass the Hub's current backend checks.

The explicit download and import of the 6,341,997-byte IMGT source snapshot with
Last-Modified 2026-09-19 were tested; source SHA256 is
`8832ba5de4fdf97a927aa0bcbe907a1e5a88d26dbbe9d219be62bc2d891e0355`.
The prepared human member contains 1,487 records and works with the tiny example
through all three backends. This is representative resource compatibility, not
qualification of every species, the entire catalog or scientific accuracy.

Image inspect size: amd64 164.1 MB, arm64 190.5 MB (uncompressed engine accounting).
The app itself occupies about 3 MB. Multi-stage compilation, stripping and removal
of apt/bytecode caches exclude known build-only material without dropping runtime
helpers, references, examples or license files; no significant safe reduction was
identified. Layer and directory profiles were reviewed.

## License and Citation

TAFFISH packaging: Apache-2.0. TRUST4 and linked SAMtools library: MIT. Runtime
component notices remain installed. IMGT data are separately CC BY 4.0 under the
[current IMGT terms](https://www.imgt.org/about/termsofuse.php), effective July 2026;
respect the [automated-access policy](https://www.imgt.org/IMGTinformation/botpolicy.php).
Source/checksum and attribution notices are installed under `/opt/trust4` and copied
into prepared resources. No IMGT tool license or endorsement is implied.

Cite Song et al., TRUST4, Nature Methods (2021),
[doi:10.1038/s41592-021-01142-2](https://doi.org/10.1038/s41592-021-01142-2), and the
[appropriate IMGT references](https://www.imgt.org/about/CitingIMGT.php), including
Sanou et al., IMGT at scale (2025), doi:10.1093/nar/gkaf1024.
