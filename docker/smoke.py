#!/usr/bin/env python3
"""每个模式独立使用只读安装内容和全新 /tmp scratch，不依赖另一测试。"""
import csv
import fcntl
import gzip
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

ROOT = Path('/opt/trust4')
EXAMPLE = ROOT / 'example'


def run(*args, ok=True):
    result = subprocess.run([str(x) for x in args], text=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE, timeout=150)
    if (result.returncode == 0) != ok:
        raise AssertionError(f'{args}: exit={result.returncode}\n{result.stdout[-2000:]}\n{result.stderr[-6000:]}')
    return result.stdout + result.stderr if not ok else result.stdout


def table(path):
    with Path(path).open() as f:
        rows = list(csv.reader(f, delimiter='\t'))
    assert len(rows) > 1, path
    assert len(rows[0]) > 3, path
    assert all(len(r) == len(rows[0]) for r in rows[1:]), path
    return rows


def pipeline(*args):
    run('run-trust4', '-f', ROOT / 'hg38_bcrtcr.fa', '--ref', ROOT / 'human_IMGT+C.fa', '-t', '1', '-o', 'test', *args)
    table('test_report.tsv')
    airr = table('test_airr.tsv')
    assert 'sequence_id' in airr[0] and 'junction' in airr[0]
    assert Path('test_annot.fa').read_text().startswith('>')


def identity():
    text = run('run-trust4', ok=False)
    assert 'TRUST4 v1.1.11-r660 usage:' in text, text[:300]
    for binary in ('trust4', 'bam-extractor', 'fastq-extractor', 'annotator'):
        result = subprocess.run([binary], stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
        assert '[OPTIONS]' in result.stdout, (binary, result.stdout[:300])
    for path in list(ROOT.glob('*.pl')) + list((ROOT / 'scripts').glob('*.pl')):
        run('perl', '-c', path)
    for path in (ROOT / 'scripts').glob('*.py'):
        compile(path.read_text(), str(path), 'exec')
    source = (ROOT / 'provenance/source.txt').read_text()
    assert 'upstream_commit=7083058bbf9ecbe61b57cf029df657389909185e\n' in source


def help_checks():
    assert 'SMART-seq' in run('trust-smartseq.pl', ok=False)
    assert 'species' in run('trust4-reference', '--help')
    assert 'repertoire' in run('trust-stats.py', '-h')
    assert 'IMGT' in run('airr-imgtgap.py', '-h')
    for script in ('barcoderep-filter.py', 'barcoderep-expand.py'):
        assert 'usage:' in run(script, '-h')
    assert 'usage:' in run('trust-cluster.py', ok=False)


def bam():
    pipeline('-b', EXAMPLE / 'example.bam')
    expected = table(EXAMPLE / 'TRUST_example_report.tsv')
    actual = table('test_report.tsv')
    # 固定示例中的等分 IGHJ6*03/*04 选择可随平台变化；保留完整 CDR3、计数和其它基因断言。
    def stable(rows):
        return sorted(tuple(r[:6] + [r[6].replace('IGHJ6*04', 'IGHJ6*03')] + r[7:]) for r in rows[1:])
    assert stable(actual) == stable(expected)


def fastq():
    for mate in (1, 2):
        with gzip.open(f'reads_{mate}.fq.gz', 'wb') as out:
            out.write((EXAMPLE / f'example_{mate}.fq').read_bytes())
    pipeline('-1', 'reads_1.fq.gz', '-2', 'reads_2.fq.gz')
    Path('single').mkdir()
    os.chdir('single')
    pipeline('-u', EXAMPLE / 'example_1.fq')


def barcode():
    lines = (EXAMPLE / 'example_1.fq').read_text().splitlines()
    with Path('barcode.fa').open('w') as bc, Path('umi.fa').open('w') as umi:
        for i in range(0, len(lines), 4):
            name = lines[i][1:]
            bc.write(f'>{name}\nAAAAAAAAAAAAAAAA\n')
            # 不同 read 获得不同 UMI，避免人工 fixture 全部折叠。
            value = i // 4
            seq = ''.join('ACGT'[(value >> (2 * k)) & 3] for k in range(12))
            umi.write(f'>{name}\n{seq}\n')
    pipeline('-1', EXAMPLE / 'example_1.fq', '-2', EXAMPLE / 'example_2.fq', '--barcode', 'barcode.fa', '--UMI', 'umi.fa')
    table('test_barcode_report.tsv')
    for script in ('barcoderep-filter.py', 'barcoderep-expand.py'):
        assert 'AAAAAAAA' in run(script, '-b', 'test_barcode_report.tsv')
    run('trust-barcoderep-to-10X.pl', 'test_barcode_report.tsv', 'tenx')
    exported = []
    for chain in ('t', 'b'):
        with Path(f'tenx_{chain}.csv').open() as stream:
            rows = list(csv.reader(stream))
        assert rows[0][0] == 'barcode' and 'cdr3_nt' in rows[0]
        assert all(len(row) == len(rows[0]) for row in rows[1:])
        exported.extend(rows[1:])
    assert exported and all(row[0] == 'AAAAAAAAAAAAAAAA' for row in exported)


def postprocess():
    report, annot = EXAMPLE / 'TRUST_example_report.tsv', EXAMPLE / 'TRUST_example_annot.fa'
    airr = run('trust-airr.pl', report, annot)
    Path('airr.tsv').write_text(airr)
    table('airr.tsv')
    assert 'sequence_id' in run('airr-imgtgap.py', '-i', ROOT / 'human_IMGT+C.fa', '-a', 'airr.tsv')
    assert 'Clonality' in run('trust-stats.py', '-r', report)
    assert len(run('trust-cluster.py', report, '--format', 'simplerep').splitlines()) > 1
    legacy = '>legacy 10 1 * * * CDR3(0-9):100.00=ACGT\nACGT\n'
    Path('legacy.out').write_text(legacy)
    assert run('FilterAnnotatedAssembly.pl', 'legacy.out') == legacy
    assert 'Wrong format' in run('FilterAnnotatedAssembly.pl', annot, ok=False)
    # 官方 tiny 样本没有符合 full-length 条件的记录；另用满足各坐标门的精确 fixture。
    full = ('>full 20 10 TRAV1(10):(0-9):(0-9):100 * TRAJ1(6):(10-15):(0-5):100 '
            'TRAC(4):(16-19):(0-3):100 CDR1(1-3):100=ACG CDR2(4-6):100=TAC '
            'CDR3(7-12):100.00=TACGTA\nACGTACGTACGTACGTACGT\n')
    Path('full.fa').write_text(full)
    assert run('GetFullLengthAssembly.pl', 'full.fa') == full
    assert run('GetFullLengthAssembly.pl', annot) == ''
    assert run('AddSequenceToCDR3File.pl', EXAMPLE / 'TRUST_example_cdr3.out', annot)


def smartseq():
    Path('r1.txt').write_text(str(EXAMPLE / 'example_1.fq') + '\n')
    Path('r2.txt').write_text(str(EXAMPLE / 'example_2.fq') + '\n')
    run('trust-smartseq.pl', '-1', 'r1.txt', '-2', 'r2.txt', '-f', ROOT / 'hg38_bcrtcr.fa', '--ref', ROOT / 'human_IMGT+C.fa', '-o', 'smart', '-t', '1')
    table('smart_report.tsv')
    table('smart_airr.tsv')
    assert not list(Path('.').glob('tmp_smartseq*'))


def references():
    Path('genome.fa').write_text('>chr1\nACGTTGCAACGT\n')
    Path('genes.txt').write_text('TRAV1\n')
    Path('annot.gtf').write_text('chr1\tsmoke\texon\t2\t7\t.\t+\t.\tgene_name "TRAV1"; transcript_name "TRAV1-201";\n')
    assert run('BuildDatabaseFa.pl', 'genome.fa', 'annot.gtf', 'genes.txt') == '>TRAV1 chr1 2 7 +\nCGTTGC\n'
    original = Path('imgt.fa')
    original.write_text('>A|TRAV1*01|Homo sapiens|F\nacgt..acgt\n>B|TRAV2*01|Mus musculus|F\nttgg\n')
    sha = hashlib.sha256(original.read_bytes()).hexdigest()
    args = ['trust4-reference', '--db-root', 'db', '--species', 'Homo_sapiens', '--snapshot', 'fixture-v1', '--sha256', sha]
    plan = json.loads(run(*args, '--dry-run'))
    assert plan['species'] == 'Homo_sapiens' and not Path('db').exists()
    assert 'verified:' in run(*args, '--source-file', original)
    dest = Path('db/fixture-v1/Homo_sapiens')
    assert (dest / 'reference.fa').read_text() == '>TRAV1*01\nACGT..ACGT\n'
    assert dest.stat().st_mode & 0o777 == 0o755
    assert (dest / 'reference.fa').stat().st_mode & 0o777 == 0o644
    before = (dest / 'manifest.json').stat().st_mtime_ns
    run(*args)
    assert (dest / 'manifest.json').stat().st_mtime_ns == before
    run(*args, '--verify')
    manifest = dest / 'manifest.json'
    prepared = manifest.read_text()
    legacy = json.loads(prepared)
    del legacy['selection_policy']
    manifest.write_text(json.dumps(legacy))
    assert 'different identity' in run(*args, '--verify', ok=False)
    manifest.write_text(prepared)
    with Path('db/.cache/prepare.lock').open('a') as lock:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        assert 'lock' in run(*args, '--snapshot', 'locked', '--source-file', original, ok=False)
    assert not Path('db/locked').exists()
    assert 'checksum' in run(*args, '--snapshot', 'bad', '--sha256', '0' * 64, '--source-file', original, ok=False)
    assert 'no usable' in run(*args, '--species', 'Missing_species', '--source-file', original, ok=False)
    assert not Path('db/fixture-v1/Missing_species').exists()
    # 其它物种的同名 allele 不能吞掉目标物种；另一个 accession 的多片段不能串入。
    original.write_text('>M|TRAV1*01|Mus musculus|F\nTT\n'
                        '>H|TRAV1*01|Homo sapiens|F\nAC\n'
                        '>H|TRAV1*01|Homo sapiens|F\nGT\n'
                        '>X|TRAV1*01|Homo sapiens|F\nTT\n'
                        '>X|TRAV1*01|Homo sapiens|F\nCC\n'
                        '>J|TRAV2*01|Homo sapiens|F\nGG\n')
    updated_sha = hashlib.sha256(original.read_bytes()).hexdigest()
    run(*args, '--snapshot', 'edge', '--sha256', updated_sha, '--source-file', original)
    assert Path('db/edge/Homo_sapiens/reference.fa').read_text() == '>TRAV1*01\nAC\nGT\n>TRAV2*01\nGG\n'
    for data in ('>H|TRAV1*01|Homo sapiens|F\n>J|TRAV2*01|Homo sapiens|F\nGT\n',
                 '>H|TRAV1*01|Homo sapiens|F\nAC\n>J|TRAV2*01|Homo sapiens|F\n..\n'):
        original.write_text(data)
        bad_sha = hashlib.sha256(original.read_bytes()).hexdigest()
        assert 'empty selected sequence' in run(*args, '--snapshot', 'empty', '--sha256', bad_sha, '--source-file', original, ok=False)
        assert not Path('db/empty/Homo_sapiens').exists()
    for token, valid in [('TR(1)-2*01', True), ('TR(1-2*01', False), ('TR()-2*01', False)]:
        original.write_text(f'>H|{token}|Homo sapiens|F\nAC\n')
        checksum = hashlib.sha256(original.read_bytes()).hexdigest()
        result = run(*args, '--snapshot', 'name' + str(valid), '--sha256', checksum,
                     '--source-file', original, ok=valid)
        if valid:
            member = Path('db/nameTrue/Homo_sapiens/reference.fa')
            assert member.read_text() == f'>{token}\nAC\n'
        else:
            assert 'unsafe allele identifier' in result and not Path('db/nameFalse/Homo_sapiens').exists()
    (dest / 'reference.fa').write_text('broken')
    assert 'corrupt' in run(*args, '--verify', ok=False)
    assert not list(Path('db').rglob('.staging-*'))


def combinations():
    cmd = 'combinatorial-barcode-whitelistgen.py'
    Path('left').write_text('a:1\nb:2\n')
    Path('right').write_text('x:3\ny:4\n')
    result = run(cmd, '--input-translate', '--input-translate-delimiter', ':',
                 '--translate-output', 'map.tsv', 'left', 'right')
    assert result == '13\n14\n23\n24\n'
    assert Path('map.tsv').read_text() == 'a-x\t13\na-y\t14\nb-x\t23\nb-y\t24\n'
    assert 'Error:' in run(cmd, '--translate-output', 'bad', 'left', ok=False)
    assert not Path('bad').exists()


def negative():
    # The assembler, unlike the single-thread extractor, checks surplus input too.
    pair = (EXAMPLE / 'example_2.fq').read_bytes()
    Path('extra.fq').write_bytes(pair + b''.join(pair.splitlines(True)[:4]))
    error = run('run-trust4', '--noExtraction', '-1', EXAMPLE / 'example_1.fq',
                '-2', 'extra.fq', '-f', ROOT / 'hg38_bcrtcr.fa', '-o', 'counts', ok=False)
    assert 'different number of reads' in error and not Path('counts_report.tsv').exists()
    assert 'Unknown parameter' in run('run-trust4', '--unknown-option', ok=False)
    text = run('run-trust4', '-f', ROOT / 'hg38_bcrtcr.fa', '-b', 'missing.bam', '-o', 'missing', ok=False)
    assert text and not Path('missing_report.tsv').exists()


MODES = dict(identity=identity, help=help_checks, bam=bam, fastq=fastq, barcode=barcode,
             postprocess=postprocess, smartseq=smartseq, references=references, combinations=combinations, negative=negative)
if __name__ == '__main__':
    if len(sys.argv) != 2 or sys.argv[1] not in MODES:
        sys.exit('choose exactly one mode: ' + ', '.join(MODES))
    with tempfile.TemporaryDirectory(prefix='trust4-smoke-') as scratch:
        os.chdir(scratch)
        MODES[sys.argv[1]]()
    print('PASS ' + sys.argv[1])
