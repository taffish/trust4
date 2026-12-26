#!/usr/bin/env python3
"""显式准备一个物种的固定 IMGT 参考；不在分析阶段自动下载。"""
import argparse
from contextlib import ExitStack
import ctypes
import stat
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


def check_regular(path):
    info = path.lstat()
    if not stat.S_ISREG(info.st_mode) or info.st_nlink != 1:
        raise ValueError(f'expected a regular file with one link at {path.name}')


def pin_directory(stack, path):
    fd = os.open(path, os.O_DIRECTORY | os.O_NOFOLLOW | os.O_RDONLY)
    stack.callback(os.close, fd)
    return Path(f'/proc/self/fd/{fd}')


def unchanged(path, pinned):
    if not os.path.samestat(path.lstat(), pinned.stat()):
        raise ValueError(f'resource path changed during preparation: {path.name}')


def publish(source, destination):
    # Linux RENAME_NOREPLACE protects even a concurrently created empty directory.
    renameat2 = ctypes.CDLL(None, use_errno=True).renameat2
    if renameat2(-100, os.fsencode(source), -100, os.fsencode(destination), 1):
        error = ctypes.get_errno()
        raise OSError(error, os.strerror(error), destination.name)


def verify(dest, args):
    for name in ('manifest.json', 'reference.fa', 'NOTICE.txt'):
        check_regular(dest / name)
    m = json.loads((dest / 'manifest.json').read_text())
    if (not isinstance(m, dict) or type(m.get('schema')) is not int or m['schema'] != 1 or m.get('status') != 'ready'
            or m.get('selection_policy') != SELECTION_POLICY
            or m.get('snapshot') != args.snapshot or m.get('species') != args.species
            or m.get('source_sha256') != args.sha256
            or m.get('reference_sha256') != digest(dest / 'reference.fa')
            or m.get('notice_sha256') != digest(dest / 'NOTICE.txt')
            or m.get('source_url') != URL or m.get('license') != LICENSE
            or any(type(m.get(key)) is not int or m[key] < 1
                   for key in ('source_size', 'records', 'bases'))):
        raise ValueError('existing member is incomplete, corrupt, or has a different identity; do not overwrite it')
    data = (dest / 'reference.fa').read_text().splitlines()
    if (sum(line.startswith('>') for line in data) != m['records']
            or sum(len(line.replace('.', '')) for line in data if not line.startswith('>')) != m['bases']):
        raise ValueError('existing member has inconsistent counts')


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
                    # Preserve the literal parenthesized token found in public headers.
                    if not re.fullmatch(r'[A-Za-z0-9*._/-]+(?:\([A-Za-z0-9]+\)[A-Za-z0-9*._/-]*)?', gene):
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
    root = a.db_root.absolute()
    if '..' in root.parts:
        p.error('use a direct resource path without parent traversal')
    dest = root / a.snapshot / a.species
    plan = dict(schema=1, snapshot=a.snapshot, species=a.species, source_url=URL,
                selection_policy=SELECTION_POLICY,
                source_sha256=a.sha256, license=LICENSE, destination=str(dest),
                source_size='unknown for mutable remote URL; approximately 6.4 MB in September 2026',
                space_policy='require 64 MiB free; retain one checksum-keyed original for reuse')
    if a.dry_run:
        print(json.dumps(plan, indent=2))
        return
    os.umask(0o022)
    create = bool(a.source_file or a.download) and not a.verify
    with ExitStack() as stack:
        # Pin ancestors and keep all writes relative to open directories.
        base = Path('/')
        guards = []
        for name in root.parts[1:]:
            path = base / name
            if create:
                path.mkdir(exist_ok=True)
            base = pin_directory(stack, path)
            guards.append((path, base))

        def check_paths():
            for path, pinned in guards:
                unchanged(path, pinned)

        parent = base / a.snapshot

        def existing():
            if not os.path.lexists(parent):
                return False
            folder = pin_directory(stack, parent)
            guards.append((parent, folder))
            member = folder / a.species
            if not os.path.lexists(member):
                return False
            pinned = pin_directory(stack, member)
            guards.append((member, pinned))
            verify(pinned, a)
            check_paths()
            print(f'verified: {dest / "reference.fa"}')
            return True

        if existing():
            return
        if a.verify:
            raise ValueError('prepared member is missing')
        if not create:
            p.error('new installation requires --source-file or explicit --download')
        cache_dir = base / '.cache'
        cache_dir.mkdir(mode=0o700, exist_ok=True)
        cache = pin_directory(stack, cache_dir)
        guards.append((cache_dir, cache))
        lock = cache / 'prepare.lock'
        flags = os.O_RDWR | os.O_CREAT | os.O_NOFOLLOW | os.O_NONBLOCK

        def open_private(path):
            if os.path.lexists(path):
                check_regular(path)
            fd = os.open(path, flags, 0o600)
            stack.callback(os.close, fd)
            check_regular(path)
            pinned = Path(f'/proc/self/fd/{fd}')
            unchanged(path, pinned)
            return fd, pinned

        locked, lockfile = open_private(lock)
        guards.append((lock, lockfile))
        try:
            fcntl.flock(locked, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError:
            raise ValueError('another preparation holds the lock; retry after it finishes') from None
        check_paths()
        if existing():
            return
        if shutil.disk_usage(base).free < 64 * 1024 * 1024:
            raise ValueError('less than 64 MiB free in resource root')
        original = cache / (a.sha256 + '.fasta')
        if os.path.lexists(original):
            check_regular(original)
            if digest(original) != a.sha256:
                raise ValueError(f'corrupt verified cache: {original.name}; quarantine this exact file before retrying')
        elif a.source_file:
            if digest(a.source_file) != a.sha256:
                raise ValueError('source checksum mismatch; nothing installed')
            with tempfile.NamedTemporaryFile(dir=cache, prefix='import-', delete=False) as tmp:
                part = Path(tmp.name)
            try:
                shutil.copyfile(a.source_file, part)
                if digest(part) != a.sha256:
                    raise ValueError('source changed during import')
                check_paths()
                publish(part, original)
            finally:
                part.unlink(missing_ok=True)
        else:
            part = cache / (a.sha256 + '.part')
            fd, partial = open_private(part)
            if digest(partial) != a.sha256:
                # Keep the lock held even if the parent is interrupted during curl.
                result = subprocess.run(['curl', '--disable', '--fail', '--location', '--proto', '=https',
                                         '--proto-redir', '=https', '--retry', '3', '--retry-delay', '5',
                                         '--connect-timeout', '30', '--max-time', '600', '--continue-at', '-',
                                         '--output', str(partial), URL], pass_fds=(locked, fd))
                if result.returncode:
                    raise ValueError(f'download failed ({result.returncode}); partial retained at .cache/{part.name}. If server refuses resume, quarantine that exact file and retry.')
            check_paths()
            unchanged(part, partial)
            check_regular(part)
            if digest(partial) != a.sha256:
                raise ValueError(f'download checksum mismatch (the URL can change); quarantine .cache/{part.name} and obtain an approved snapshot identity')
            publish(part, original)
        check_paths()
        parent.mkdir(exist_ok=True)
        folder = pin_directory(stack, parent)
        guards.append((parent, folder))
        with tempfile.TemporaryDirectory(dir=folder, prefix='.staging-') as stage_name:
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
            verify(stage, a)
            check_paths()
            if digest(original) != a.sha256:
                raise ValueError('source changed during preparation')
            publish(stage, folder / a.species)
        if not existing():
            raise ValueError('prepared member disappeared')


if __name__ == '__main__':
    try:
        main()
    except (OSError, ValueError, KeyError) as exc:
        print(f'trust4-reference: {exc}', file=sys.stderr)
        sys.exit(1)
