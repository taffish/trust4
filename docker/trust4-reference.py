#!/usr/bin/env python3
"""显式准备一个物种的固定 IMGT 参考；不在分析阶段自动下载。"""
import argparse
import fcntl
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile

URL = ('https://www.imgt.org/download/GENE-DB/'
       'IMGTGENEDB-ReferenceSequences.fasta-nt-WithGaps-F+ORF+inframeP')
LICENSE = 'CC-BY-4.0; https://www.imgt.org/about/termsofuse.php'
SELECTION_POLICY = 'exact-species-first-accession-v1'


def digest(path):
    h = hashlib.sha256()
    with path.open('rb') as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b''):
            h.update(block)
    return h.hexdigest()


def verify(dest, args):
    m = json.loads((dest / 'manifest.json').read_text())
    if (m.get('schema') != 1 or m.get('status') != 'ready'
            or m.get('selection_policy') != SELECTION_POLICY
            or m.get('snapshot') != args.snapshot or m.get('species') != args.species
            or m.get('source_sha256') != args.sha256
            or m.get('reference_sha256') != digest(dest / 'reference.fa')
            or m.get('notice_sha256') != digest(dest / 'NOTICE.txt')
            or m.get('records', 0) < 1):
        raise ValueError('existing member is incomplete, corrupt, or has a different identity; do not overwrite it')
    print(f'verified: {dest / "reference.fa"}')


def select(source, output, species):
    # 同 allele 只合并首个选中 accession 的片段；其它物种/候选不能改变选中状态。
    # 物种使用精确匹配，避免上游正则选择误扩展到整个 family。
    previous = None
    enabled = False
    records = 0
    bases = 0
    record_bases = 0
    with source.open() as src, output.open('w') as dst:
        for line in src:
            line = line.strip()
            if not line:
                continue
            if line.startswith('>'):
                fields = line[1:].split('|')
                if len(fields) < 3:
                    raise ValueError('expected original IMGT GENE-DB pipe-delimited headers')
                accession, gene, organism = fields[:3]
                enabled = organism.replace(' ', '_') == species and gene.startswith(('IG', 'TR'))
                if not enabled:
                    continue
                same = previous and gene == previous[1]
                if same and accession != previous[0]:
                    enabled = False
                    continue
                if not same:
                    if records and not record_bases:
                        raise ValueError('empty selected sequence; no member installed')
                    if not re.fullmatch(r'[A-Za-z0-9*._/-]+', gene):
                        raise ValueError('unsafe allele identifier')
                    dst.write('>' + gene + '\n')
                    records += 1
                    record_bases = 0
                previous = accession, gene
            elif enabled:
                if not re.fullmatch(r'[ACGTNacgtn.]+', line):
                    raise ValueError('unexpected sequence alphabet')
                dst.write(line.upper() + '\n')
                bases += len(line.replace('.', ''))
                record_bases += len(line.replace('.', ''))
    if records and not record_bases:
        raise ValueError('empty selected sequence; no member installed')
    if not records or not bases:
        raise ValueError('no usable IG/TR sequence for this exact species; no member installed')
    return records, bases


def main():
    p = argparse.ArgumentParser(description='Prepare one explicitly selected, checksum-pinned IMGT GENE-DB species. Analysis never downloads data.')
    p.add_argument('--db-root', type=Path, default=Path('trust4-references'), help='persistent writable root (default: ./trust4-references)')
    p.add_argument('--species', required=True, help='exact name, e.g. Homo_sapiens')
    p.add_argument('--snapshot', required=True, help='immutable local snapshot identifier')
    p.add_argument('--sha256', required=True, help='approved SHA256 of the ORIGINAL GENE-DB source')
    source = p.add_mutually_exclusive_group()
    source.add_argument('--source-file', type=Path, help='import an already acquired original source')
    source.add_argument('--download', action='store_true', help='explicitly download the official source, with resume and bounded retries')
    p.add_argument('--dry-run', action='store_true', help='print resolved plan without writing or downloading')
    p.add_argument('--verify', action='store_true', help='verify a prepared member, including on read-only mounts')
    a = p.parse_args()
    for key in ('species', 'snapshot'):
        if not re.fullmatch(r'[A-Za-z0-9][A-Za-z0-9_.-]{0,127}', getattr(a, key)):
            p.error(f'{key} must be a safe single path component')
    if not re.fullmatch(r'[0-9a-fA-F]{64}', a.sha256):
        p.error('--sha256 requires a complete SHA256')
    a.sha256 = a.sha256.lower()
    root = a.db_root.resolve()
    dest = root / a.snapshot / a.species
    plan = dict(schema=1, snapshot=a.snapshot, species=a.species, source_url=URL,
                selection_policy=SELECTION_POLICY,
                source_sha256=a.sha256, license=LICENSE, destination=str(dest),
                source_size='unknown for mutable remote URL; approximately 6.4 MB in September 2026',
                space_policy='require 64 MiB free; retain one checksum-keyed original for reuse')
    if a.dry_run:
        print(json.dumps(plan, indent=2))
        return
    if dest.exists() or a.verify:
        verify(dest, a)
        return
    if not a.source_file and not a.download:
        p.error('new installation requires --source-file or explicit --download')
    # 本工具只管理新建目录；不会递归 chmod/chown 管理员已有路径。
    os.umask(0o022)
    root.mkdir(parents=True, exist_ok=True)
    cache = root / '.cache'
    cache.mkdir(mode=0o700, exist_ok=True)
    lock = cache / 'prepare.lock'
    with lock.open('a') as locked:
        try:
            fcntl.flock(locked, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError:
            raise ValueError('another preparation holds the lock; retry after it finishes') from None
        if dest.exists():
            verify(dest, a)
            return
        if shutil.disk_usage(root).free < 64 * 1024 * 1024:
            raise ValueError('less than 64 MiB free in resource root')
        original = cache / (a.sha256 + '.fasta')
        if original.exists():
            if digest(original) != a.sha256:
                raise ValueError(f'corrupt verified cache: {original}; quarantine this exact file before retrying')
        elif a.source_file:
            if digest(a.source_file) != a.sha256:
                raise ValueError('source checksum mismatch; nothing installed')
            with tempfile.NamedTemporaryFile(dir=cache, prefix='import-', delete=False) as tmp:
                part = Path(tmp.name)
            try:
                shutil.copyfile(a.source_file, part)
                if digest(part) != a.sha256:
                    raise ValueError('source changed during import')
                part.replace(original)
            finally:
                part.unlink(missing_ok=True)
        else:
            part = cache / (a.sha256 + '.part')
            result = subprocess.run(['curl', '--fail', '--location', '--proto', '=https',
                                     '--proto-redir', '=https', '--retry', '3', '--retry-delay', '5',
                                     '--connect-timeout', '30', '--max-time', '600', '--continue-at', '-',
                                     '--output', str(part), URL])
            if result.returncode:
                raise ValueError(f'download failed ({result.returncode}); partial retained at {part}. If server refuses resume, quarantine that exact file and retry; no alternate mirror or access-control bypass.')
            if digest(part) != a.sha256:
                raise ValueError(f'download checksum mismatch (the URL can change); quarantine {part} and obtain an approved snapshot identity')
            part.replace(original)
        dest.parent.mkdir(parents=True, exist_ok=True)
        with tempfile.TemporaryDirectory(dir=dest.parent, prefix='.staging-') as stage_name:
            stage = Path(stage_name)
            records, bases = select(original, stage / 'reference.fa', a.species)
            shutil.copyfile('/opt/trust4/licenses/THIRD-PARTY-NOTICES.txt', stage / 'NOTICE.txt')
            plan.update(status='ready', source_size=original.stat().st_size, records=records, bases=bases,
                        changes='exact species selection, TRUST4 allele headers, uppercase bases, retained IMGT gaps',
                        reference_sha256=digest(stage / 'reference.fa'), notice_sha256=digest(stage / 'NOTICE.txt'))
            (stage / 'manifest.json').write_text(json.dumps(plan, indent=2) + '\n')
            for file in stage.iterdir():
                file.chmod(0o644)
            stage.chmod(0o755)
            stage.rename(dest)
        verify(dest, a)


if __name__ == '__main__':
    try:
        main()
    except (OSError, ValueError, KeyError) as exc:
        print(f'trust4-reference: {exc}', file=sys.stderr)
        sys.exit(1)
