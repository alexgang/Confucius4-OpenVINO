#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""Build Special MVP v1.0-sp6 from read-only sp5 + latest committed App/EXT code.

Scope (user request, 2026-11-30):
  * copy sp5 to a NEW sp6 directory; never overwrite/delete old directories or zips;
  * sync only tracked live_caption/*.py that already have a package app counterpart;
  * upgrade embedded EXT from v0.4.16 to reviewer-checked v0.4.25 commit 4868a29;
  * keep models, factory device placement and CUDA TTS backend unchanged;
  * static acceptance only; no inference, no timing, no MACHINE_LOCK.
"""
from __future__ import annotations

import ast
import fnmatch
import hashlib
import io
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import time
import zipfile

HOME = Path(r'C:\Users\Trekker-PTL')
REPO = HOME / 'confucius4-openvino'
DEV = REPO / 'live_caption'
RESULTS = REPO / 'results' / 'app'
SP5_NAME = 'Confucius4_LiveCaption_SpecialMVP_v1.0-sp5'
SP6_NAME = 'Confucius4_LiveCaption_SpecialMVP_v1.0-sp6'
SP5 = HOME / SP5_NAME
SP6 = HOME / SP6_NAME
VERSION = '1.0-sp6'
MINIMVP_ZIP = HOME / 'LiveCaption_MiniMVP_v1.2.1.zip'
OLD_SP1_ZIP = HOME / 'shared' / 'specialmvp' / (SP5_NAME.replace('sp5', 'sp1') + '.zip')
NEW_ZIP = HOME / 'shared' / 'specialmvp' / (SP6_NAME + '.zip')
EXT_REPO = HOME / 'live_dub_ext'
EXT_COMMIT = '4868a29'
EXT_VERSION = '0.4.25'
BUILD_REPORT = RESULTS / 'specialmvp_sp6_build.json'
ACCEPT = RESULTS / 'specialmvp_sp6_acceptance.json'
TEXT_EXTS = {'.py', '.js', '.json', '.md', '.txt', '.html', '.css', '.bat', '.cfg', '.ini'}
BINARY_EXTS = {'.png', '.jpg', '.jpeg', '.gif', '.ico', '.wav', '.bin', '.xml', '.safetensors', '.npz', '.npy'}
BLACKLIST = ['bridge_token*', '*.pid', '*.log']

ev = {
    'pkg': str(SP6), 'from_pkg': str(SP5), 'version': VERSION,
    'pkg_name': SP6_NAME, 'started': time.strftime('%Y-%m-%d %H:%M:%S'),
    'actions': [], 'gates': {}, 'scope': {
        'models_unchanged': True,
        'factory_devices_unchanged': True,
        'tts_backend_unchanged': True,
        'ext_uncommitted_work_excluded': True,
        'inference_or_timing': False,
    },
}
t0 = time.time()


def sha256_file(p: Path) -> str:
    h = hashlib.sha256()
    with p.open('rb') as f:
        for chunk in iter(lambda: f.read(1 << 22), b''):
            h.update(chunk)
    return h.hexdigest()


def bytes_sha(b: bytes) -> str:
    return hashlib.sha256(b).hexdigest()


def read_bytes(p: Path) -> bytes:
    return p.read_bytes()


def write_bytes(p: Path, b: bytes) -> None:
    p.parent.mkdir(parents=True, exist_ok=True)
    tmp = p.with_name(p.name + '.tmp')
    tmp.write_bytes(b)
    os.replace(tmp, p)


def crlf(b: bytes) -> bytes:
    return b.replace(b'\r\n', b'\n').replace(b'\n', b'\r\n')


def lf_hash(b: bytes) -> str:
    return bytes_sha(b.replace(b'\r\n', b'\n'))


def dir_stats(root: Path):
    n, total = 0, 0
    for dp, _dn, fns in os.walk(root):
        for f in fns:
            try:
                total += os.path.getsize(os.path.join(dp, f))
                n += 1
            except OSError:
                pass
    return n, total


def metadata(root: Path):
    out = []
    for dp, _dn, fns in os.walk(root):
        for f in fns:
            p = Path(dp) / f
            st = p.stat()
            out.append([str(p.relative_to(root)).replace('\\', '/'), st.st_size, st.st_mtime_ns])
    return sorted(out)


def git(*args):
    return subprocess.check_output(['git', '-C', str(REPO)] + list(args))


def git_ext(*args):
    return subprocess.check_output(['git', '-C', str(EXT_REPO)] + list(args))


def replace_exact(p: Path, old: bytes, new: bytes, expect_min=1):
    raw = read_bytes(p)
    cnt = raw.count(old)
    if cnt < expect_min:
        raise RuntimeError('path repoint missed: %s hits=%d' % (p, cnt))
    write_bytes(p, raw.replace(old, new))
    return cnt


def text_replace(p: Path, replacements, regex_blocks=()):
    raw = read_bytes(p)
    eol = b'\r\n' if raw.count(b'\r\n') > 0 else b'\n'
    txt = raw.decode('utf-8').replace('\r\n', '\n')
    for old, new, minimum in replacements:
        cnt = txt.count(old)
        if cnt < minimum:
            raise RuntimeError('README replacement missed in %s: %r hits=%d' % (p.name, old[:60], cnt))
        txt = txt.replace(old, new)
    for pattern, new, label in regex_blocks:
        txt2, cnt = re.subn(pattern, new, txt, flags=re.S)
        if cnt != 1:
            raise RuntimeError('README block replacement %s in %s hits=%d' % (label, p.name, cnt))
        txt = txt2
    out = txt.replace('\n', eol.decode('ascii')).encode('utf-8')
    write_bytes(p, out)
    return {'bytes': len(out), 'eol': 'CRLF' if eol == b'\r\n' else 'LF'}


def patch_size_line(p: Path, nfiles: int, nbytes: int, marker: str, zh: bool):
    raw = read_bytes(p)
    eol = b'\r\n' if raw.count(b'\r\n') > 0 else b'\n'
    txt = raw.decode('utf-8').replace('\r\n', '\n')
    lines = txt.split('\n')
    hits = [i for i, ln in enumerate(lines) if ln.startswith(marker)]
    if len(hits) != 1:
        raise RuntimeError('%s size line hits=%d' % (p.name, len(hits)))
    if zh:
        lines[hits[0]] = ('* **包体积（实测）**：解压后 **%d 个文件 / %d B（%.3f GiB）**；'
                          'zip **待打包**（本版按用户通知生成 zip）。'
                          % (nfiles, nbytes, nbytes / 1024.0 ** 3))
    else:
        lines[hits[0]] = ('* **Package size (measured)**: extracted **%d files / %d B '
                          '(%.3f GiB)**; the final zip size is recorded in README_zh.md.'
                          % (nfiles, nbytes, nbytes / 1024.0 ** 3))
    out = '\n'.join(lines).replace('\n', eol.decode('ascii')).encode('utf-8')
    write_bytes(p, out)


def check_model_binding(pkg: Path):
    manifest = json.loads(read_bytes(pkg / 'app' / 'MANIFEST.json').decode('utf-8'))
    root = pkg / 'models'
    registered = {}
    problems = []
    for key, info in manifest.get('models', {}).items():
        d = root / key.replace('/', os.sep)
        is_dir = d.is_dir()
        for fe in (info or {}).get('files', []):
            name, want = fe.get('name'), fe.get('sha256')
            if not name or not want:
                problems.append('missing name/sha256 in %s' % key)
                continue
            fp = d / name if is_dir else d
            rel = str(fp.relative_to(root)).replace('\\', '/')
            registered[rel] = want
            if not fp.is_file() or sha256_file(fp) != want:
                problems.append(rel)
    actual = set()
    for dp, _dn, fns in os.walk(root):
        for f in fns:
            actual.add(str((Path(dp) / f).relative_to(root)).replace('\\', '/'))
    reg = set(registered)
    return {
        'n_models': len(manifest.get('models', {})),
        'n_registered': len(reg), 'n_actual': len(actual),
        'missing': sorted(reg - actual), 'unregistered': sorted(actual - reg),
        'content_mismatches': problems, 'ok': not problems and reg == actual,
    }


def pkg_py(pkg: Path):
    app = pkg / 'app'
    return sorted(str(p.relative_to(pkg)).replace('\\', '/')
                  for p in app.rglob('*.py'))


def main():
    if not SP5.is_dir():
        raise RuntimeError('sp5 missing: %s' % SP5)
    if SP6.exists() or NEW_ZIP.exists():
        raise RuntimeError('sp6 dir or zip already exists; refuse overwrite')
    if not MINIMVP_ZIP.is_file():
        raise RuntimeError('reviewer-checked MiniMVP v1.2.1 zip missing')
    free = shutil.disk_usage(str(HOME)).free
    if free < 40 * 1024 ** 3:
        raise RuntimeError('insufficient free bytes: %d' % free)
    ext_commit_full = git_ext('rev-parse', EXT_COMMIT).decode().strip()
    repo_head = git('rev-parse', 'HEAD').decode().strip()
    ev['ext_commit_full'] = ext_commit_full
    ev['repo_head'] = repo_head

    sp5_before_meta = metadata(SP5)
    sp5_before_stats = dir_stats(SP5)
    old_zip_before = [OLD_SP1_ZIP.stat().st_size, OLD_SP1_ZIP.stat().st_mtime_ns] if OLD_SP1_ZIP.exists() else None
    ev['sp5_before'] = {'n_files': sp5_before_stats[0], 'bytes': sp5_before_stats[1],
                        'metadata_sha256': bytes_sha(json.dumps(sp5_before_meta).encode())}
    ev['old_sp1_zip_before'] = old_zip_before

    # 1. Copy sp5 -> sp6 (robocopy /E; no /MIR, no deletion).
    cmd = ['robocopy', str(SP5), str(SP6), '/E', '/XF', '*.pyc', '/XD', '__pycache__',
           '/R:1', '/W:1', '/MT:16', '/NFL', '/NDL', '/NJH', '/NJS', '/NP']
    r = subprocess.run(cmd, capture_output=True, text=True, timeout=7200)
    if r.returncode >= 8:
        raise RuntimeError('robocopy rc=%d: %s %s' % (r.returncode, r.stdout[-500:], r.stderr[-500:]))
    ev['actions'].append('robocopy sp5->sp6 rc=%d, /E only, no deletion' % r.returncode)

    # 2. Repoint exact absolute package paths in metadata files.
    repoint = []
    for rel, cnt in [
        ('cuda_env/pyvenv.cfg', replace_exact(SP6 / 'cuda_env' / 'pyvenv.cfg',
                                              SP5_NAME.encode(), SP6_NAME.encode(), 3)),
        ('app/MANIFEST.json', replace_exact(SP6 / 'app' / 'MANIFEST.json',
                                            SP5_NAME.encode(), SP6_NAME.encode(), 1)),
    ]:
        repoint.append({'file': rel, 'n_replaced': cnt})
    for p in SP6.rglob('*'):
        rel = str(p.relative_to(SP6)).replace('\\', '/')
        if not p.is_file() or p.stat().st_size >= 2_000_000:
            continue
        if rel.startswith(('models/', 'cuda_env/Lib/', 'python/')):
            continue
        if rel in ('cuda_env/pyvenv.cfg', 'app/MANIFEST.json', 'release.json', 'ext/release.json'):
            continue
        if p.suffix.lower() not in TEXT_EXTS:
            continue
        raw = read_bytes(p)
        if SP5_NAME.encode() in raw:
            cnt = raw.count(SP5_NAME.encode())
            write_bytes(p, raw.replace(SP5_NAME.encode(), SP6_NAME.encode()))
            repoint.append({'file': rel, 'n_replaced': cnt})
    ev['path_repoint'] = repoint

    # 3. Copy reviewer-checked EXT v0.4.25 files from MiniMVP v1.2.1 zip.
    ext_written = []
    with zipfile.ZipFile(MINIMVP_ZIP, 'r') as z:
        base = z.namelist()[0].split('/')[0]
        prefix = base + '/ext/'
        for name in sorted(n for n in z.namelist() if n.startswith(prefix) and not n.endswith('/')):
            rel = name[len(prefix):]
            if rel.startswith('/') or '..' in rel.split('/'):
                raise RuntimeError('unsafe ext zip path: %s' % rel)
            b = z.read(name)
            write_bytes(SP6 / 'ext' / rel.replace('/', os.sep), b)
            ext_written.append({'file': 'ext/' + rel, 'bytes': len(b), 'sha256': bytes_sha(b)})
    if len(ext_written) < 40:
        raise RuntimeError('unexpectedly few ext files: %d' % len(ext_written))
    for shim in ('ext/app_root.py', 'ext/utf8_io.py', 'ext/version.py', 'ext/USER_GUIDE.md'):
        if not (SP6 / shim.replace('/', os.sep)).is_file():
            raise RuntimeError('sp5 App shim missing after copy: %s' % shim)

    # Root USER_GUIDE.md from the exact EXT commit, desensitised in v0.4.25.
    ug = crlf(git_ext('show', EXT_COMMIT + ':USER_GUIDE.md'))
    write_bytes(SP6 / 'ext' / 'USER_GUIDE.md', ug)
    engine_zip = read_bytes(SP6 / 'ext' / 'bridge' / 'engine_runtime.py')
    engine_repo = git_ext('show', EXT_COMMIT + ':ext/engine_runtime.py')
    ver_py = read_bytes(SP6 / 'ext' / 'bridge' / 'version.py').decode('utf-8', 'replace')
    got_ver = next((ln.split('=')[1].strip().strip('"\'') for ln in ver_py.splitlines()
                    if ln.strip().startswith('EXT_VERSION')), None)
    ext_manifest = json.loads(read_bytes(SP6 / 'ext' / 'extension' / 'manifest.json').decode('utf-8'))
    player = read_bytes(SP6 / 'ext' / 'extension' / 'player.js').decode('utf-8', 'replace')
    if got_ver != EXT_VERSION or ext_manifest.get('version') != EXT_VERSION:
        raise RuntimeError('EXT version mismatch: bridge=%r manifest=%r' % (got_ver, ext_manifest.get('version')))
    if lf_hash(engine_zip) != lf_hash(engine_repo):
        raise RuntimeError('engine_runtime.py not equivalent to EXT commit')
    if player.count('\ufffd') != 0:
        raise RuntimeError('player.js U+FFFD count != 0')

    # Rebuild ext/release.json for sp6 (do not delete old files, including App shims).
    ext_files = []
    for p in sorted((SP6 / 'ext').rglob('*')):
        if p.is_file():
            rel = str(p.relative_to(SP6)).replace('\\', '/')
            if rel == 'ext/release.json':
                continue
            ext_files.append({'file': rel, 'bytes': p.stat().st_size, 'sha256': sha256_file(p)})
    ext_release = {
        'version': EXT_VERSION,
        'commit': ext_commit_full,
        'source': 'reviewer-checked LiveCaption_MiniMVP_v1.2.1.zip ext tree; engine_runtime.py LF-equivalent to git show 4868a29:ext/engine_runtime.py',
        'embedded_at': time.strftime('%Y-%m-%dT%H:%M:%S'),
        'embedded_by': 'SpecialMVP sp6 build (user-requested new version)',
        'n_files': len(ext_files), 'files': ext_files,
        'shims_kept': ['ext/app_root.py', 'ext/utf8_io.py', 'ext/version.py',
                       'ext/bridge/__main__.py'],
        'deleted_files': [],
    }
    write_bytes(SP6 / 'ext' / 'release.json',
                (json.dumps(ext_release, ensure_ascii=False, indent=1) + '\n').encode('utf-8'))
    ext_files.append({'file': 'ext/release.json',
                      'bytes': (SP6 / 'ext' / 'release.json').stat().st_size,
                      'sha256': sha256_file(SP6 / 'ext' / 'release.json')})
    ev['ext'] = {
        'version': EXT_VERSION, 'commit': ext_commit_full,
        'n_zip_entries_copied': len(ext_written),
        'new_files_vs_sp5': ['ext/bridge/bg_separator.py', 'ext/bridge/tts_cuda_sidecar_ext.py'],
        'engine_lf_hash': lf_hash(engine_zip), 'player_ufffd': player.count('\ufffd'),
        'n_ext_files_final': len(ext_files),
    }
    ev['actions'].append('EXT v0.4.16 -> v0.4.25 (%s), %d files copied, shims kept'
                         % (ext_commit_full[:7], len(ext_written)))

    # 4. Sync only tracked dev app/*.py with an existing package counterpart.
    sync = {'synced': [], 'n_same': 0, 'kept_without_tracked_dev': [], 'mismatch': []}
    for rel in pkg_py(SP6):
        fn = Path(rel).name
        dev = DEV / fn
        pkgp = SP6 / rel.replace('/', os.sep)
        tracked = subprocess.run(['git', '-C', str(REPO), 'ls-files', '--error-unmatch',
                                  '--', 'live_caption/' + fn], capture_output=True).returncode == 0
        if not tracked or not dev.is_file():
            sync['kept_without_tracked_dev'].append(rel)
            continue
        dev_sha, pkg_sha = sha256_file(dev), sha256_file(pkgp)
        if dev_sha == pkg_sha:
            sync['n_same'] += 1
            continue
        b = read_bytes(dev)
        write_bytes(pkgp, b)
        sync['synced'].append({'file': rel, 'dev_sha256': dev_sha,
                               'pkg_sha256_after': sha256_file(pkgp), 'bytes': len(b)})
    for rel in pkg_py(SP6):
        fn = Path(rel).name
        dev = DEV / fn
        if dev.is_file() and sha256_file(dev) != sha256_file(SP6 / rel.replace('/', os.sep)):
            sync['mismatch'].append(rel)
    if sync['mismatch']:
        raise RuntimeError('app/dev mismatch after sync: %s' % sync['mismatch'])
    ev['app_sync'] = sync
    ev['actions'].append('tracked dev app sync: %d rewritten, %d already same, %d kept'
                         % (len(sync['synced']), sync['n_same'], len(sync['kept_without_tracked_dev'])))

    # 5. release.json identity and sp6 changes.
    rel_path = SP6 / 'release.json'
    rel = json.loads(read_bytes(rel_path).decode('utf-8'))
    rel['version'] = VERSION
    rel['ext'] = {'version': EXT_VERSION, 'commit': ext_commit_full,
                  'note': 'EXT v0.4.25 automatically adapts to the shipped Qwen3-ASR 0.6B model family'}
    rel['source_repo_head'] = repo_head
    rel['sp6_changes'] = [
        '用户 2026-11-30 要求 SpecialMVP 按最新已落盘改动出新版本：基于 sp5 复制到全新的 v1.0-sp6 目录，sp5 及旧 zip 不覆盖、不删除、不原地修改。',
        '同步 %d 个已跟踪且有包内对应文件的 dev app Python 文件（仓库 HEAD %s）；不加入未跟踪诊断脚本。'
        % (len(sync['synced']), repo_head[:7]),
        '内嵌 EXT 由 v0.4.16（7a92f12）升到经 reviewer 从 v1.2.1 zip 复核的 v0.4.25（%s）；engine_runtime.py 与提交源码 LF 归一化后逐字节一致，player.js 的 U+FFFD 数为 0。'
        % ext_commit_full[:7],
        'README 中残留的 sp4/MiniMVP rc11 版本身份、EXT v0.4.8 以及「EXT ASR 不支持 0.6B」旧说明已按 v0.4.25 更正。',
        '模型资产、出厂默认设备（ASR=GPU.0 / MT=NPU / TTS=CUDA）与 CUDA PyTorch TTS 后端均保持不变；未纳入 EXT v0.4.26/0.4.27 未验收工作。',
        '本版只做静态包内容与哈希验收，未跑设备推理、计时或整链冒烟，未取 MACHINE_LOCK，未签 ACCEPTED。',
    ]
    write_bytes(rel_path, (json.dumps(rel, ensure_ascii=False, indent=1) + '\n').encode('utf-8'))

    nfiles, nbytes = dir_stats(SP6)
    zh_size = patch_size_line(SP6 / 'README_zh.md', nfiles, nbytes, '* **包体积（实测）**', True)
    en_size = patch_size_line(SP6 / 'README_en.md', nfiles, nbytes, '* **Package size (measured)**', False)
    if zh_size or en_size:
        pass

    zh_warning = (
        r'> ⚠️ \*\*本版（MiniMVP 1\.0-rc11）里 EXT 的 ASR 不可用\*\*.*?EXT v0\.4\.(?:8|25).*?'
        r'> （Qwen3-TTS，预设音色 A）\*\*不受影响\*\*。'
    )
    zh_new = (
        '> ✅ **本版 EXT v0.4.25 已按包内 Qwen3-ASR-0.6B（stateful）模型族自动适配**，无需 R2T2 资产。\n'
        '> `ext/bridge/engine_runtime.py` 与 EXT commit `4868a29` 的源码按 LF 归一化后逐字节一致；`player.js` 的 U+FFFD 数为 0。\n'
        '> 本版只完成静态包内容验收，未在设备上跑 EXT 整链冒烟；首次使用请先在目标机做一次功能检查。'
    )
    en_warning = (
        r'> ⚠️ \*\*In this build \(MiniMVP 1\.0-rc11\) the EXT ASR does NOT work\*\*.*?EXT v0\.4\.(?:8|25).*?'
        r'> app.s \*\*own speech output\*\* \(Qwen3-TTS, preset voice A\) is \*\*not affected\*\*\.'
    )
    en_new = (
        '> ✅ In this build, EXT v0.4.25 automatically supports the shipped Qwen3-ASR-0.6B (stateful) family; R2T2 assets are not required.\n'
        '> `ext/bridge/engine_runtime.py` is LF-equivalent to EXT commit `4868a29`, and `player.js` has zero U+FFFD characters.\n'
        '> Only static package verification was completed; no device-level EXT end-to-end smoke was run for this build.'
    )
    docs = {}
    docs['README_zh.md'] = text_replace(
        SP6 / 'README_zh.md',
        [('Special MVP 1.0-sp4', 'Special MVP 1.0-sp6', 1),
         ('EXT v0.4.8', 'EXT v0.4.25', 1)],
        [(zh_warning, zh_new, 'zh_ext_warning')],
    )
    docs['README_en.md'] = text_replace(
        SP6 / 'README_en.md',
        [
            ('# Confucius4 Live Caption - MiniMVP 1.0-rc11 (minimal customer package)',
             '# Confucius4 Live Caption - Special MVP 1.0-sp6 (CUDA customer package)', 1),
            ('**Independent product line (MiniMVP), versioned separately from v2.x.**',
             '**Independent product line (Special MVP), versioned separately from v2.x.**', 1),
            ('| Translation | **Hy-MT2-1.8B** (**INT8-CW**) | **INT8** (symmetric, per-channel weight) | Intel iGPU (GPU.0) |',
             '| Translation | **Hy-MT2-1.8B** (**INT8-CW**) | **INT8** (symmetric, per-channel weight) | Intel NPU |', 1),
            ('| Speech output | **Qwen3-TTS 0.6B** (INT8 weights, FP16 compute) | INT8/FP16 | Intel NPU |',
             '| Speech output | **Qwen3-TTS 0.6B** (PyTorch weights, bfloat16, true CUDA) | bfloat16 | CUDA (NVIDIA RTX 5050) |', 1),
            ('EXT v0.4.8', 'EXT v0.4.25', 1),
            ('* **Not included**: NVIDIA/CUDA & torch content, dev & test scripts,',
             '* **Included**: package-local CUDA runtime and PyTorch weights; **not included**: dev & test scripts,', 1),
            ('**Factory default devices**: **ASR=Intel iGPU (GPU.0), MT=Intel iGPU (GPU.0), TTS=CUDA (NVIDIA RTX 5050)**',
             '**Factory default devices**: **ASR=Intel iGPU (GPU.0), MT=Intel NPU, TTS=CUDA (NVIDIA RTX 5050)**', 1),
        ],
        [
            (r'> \*\*Measured on machine A \(every number states its device combination\)\*\*.*?> - \*\*Machine B \(Meteor Lake 155H\): pending measurement\*\*\.',
             '> **Device-level measurements for this static build**: pending; historical MiniMVP measurements removed because they do not describe Special MVP.',
             'en_historical_measurement'),
            (en_warning, en_new, 'en_ext_warning'),
        ],
    )
    ev['docs'] = docs

    # 6. Static gates: identity, profile, AST constants, U+FFFD, blacklists, models.
    g = {}
    prof = json.loads(read_bytes(SP6 / 'package_profile.json').decode('utf-8'))
    rel_now = json.loads(read_bytes(SP6 / 'release.json').decode('utf-8'))
    pv = read_bytes(SP6 / 'cuda_env' / 'pyvenv.cfg').decode('utf-8')
    mf = read_bytes(SP6 / 'app' / 'MANIFEST.json').decode('utf-8')
    g['release_version'] = rel_now.get('version')
    g['profile'] = prof.get('profile')
    g['allow_cuda'] = prof.get('allow_cuda')
    g['pyvenv_has_sp6'] = SP6_NAME in pv
    g['pyvenv_has_sp5'] = SP5_NAME in pv
    g['manifest_has_sp6'] = SP6_NAME in mf
    g['manifest_has_sp5'] = SP5_NAME in mf
    ts_ast = ast.parse(read_bytes(SP6 / 'app' / 'time_stretch.py').decode('utf-8'))
    consts = {}
    for node in ts_ast.body:
        if isinstance(node, ast.Assign):
            for target in node.targets:
                key = getattr(target, 'id', None)
                if key in ('SPEED_MAX', 'ZH_SPEED_MAX', 'SPEED_MIN', 'ZH_SPEED_MIN',
                           'LAG_DEADZONE_S', 'SPEED_PER_LAG_S', 'LAG_HYSTERESIS_S', 'MAX_STEP_CHANGE'):
                    consts[key] = ast.literal_eval(node.value)
    g['speed_max_ok'] = consts.get('SPEED_MAX') == 1.70 and consts.get('ZH_SPEED_MAX') == 1.70
    g['gain_curve_unchanged'] = (consts.get('LAG_DEADZONE_S') == 3.0
                                 and consts.get('SPEED_PER_LAG_S') == 0.025
                                 and consts.get('LAG_HYSTERESIS_S') == 2.0
                                 and consts.get('MAX_STEP_CHANGE') == 0.1)
    lca_ast = ast.parse(read_bytes(SP6 / 'app' / 'live_caption_app.py').decode('utf-8'))
    overflow = None
    for node in lca_ast.body:
        if isinstance(node, ast.Assign):
            for target in node.targets:
                if getattr(target, 'id', None) == '_TTS_QUEUE_OVERFLOW_S':
                    overflow = ast.literal_eval(node.value)
    g['queue_no_time_drop'] = overflow is None
    g['n_pyc'] = 0
    g['n_blacklist'] = 0
    g['n_ufffd'] = 0
    for p in SP6.rglob('*'):
        if not p.is_file():
            continue
        rel = str(p.relative_to(SP6)).replace('\\', '/')
        product_owned = not rel.startswith(('models/', 'cuda_env/Lib/', 'python/'))
        if p.suffix == '.pyc':
            g['n_pyc'] += 1
        if product_owned and any(fnmatch.fnmatch(p.name, pat) for pat in BLACKLIST):
            g['n_blacklist'] += 1
        if product_owned and p.suffix.lower() in TEXT_EXTS and p.stat().st_size < 2_000_000:
            g['n_ufffd'] += p.read_text(encoding='utf-8', errors='replace').count('\ufffd')
    g['model_binding'] = check_model_binding(SP6)
    g['sp5_metadata_unchanged'] = metadata(SP5) == sp5_before_meta
    g['sp1_zip_metadata_unchanged'] = ([OLD_SP1_ZIP.stat().st_size, OLD_SP1_ZIP.stat().st_mtime_ns]
                                       if OLD_SP1_ZIP.exists() else None) == old_zip_before
    nfinal, bfinal = dir_stats(SP6)
    g['n_files'] = nfinal
    g['dir_bytes'] = bfinal
    ev['gates'] = g
    ok = (g['release_version'] == VERSION and g['profile'] == 'specialmvp'
          and g['allow_cuda'] is True and g['pyvenv_has_sp6'] and not g['pyvenv_has_sp5']
          and g['manifest_has_sp6'] and not g['manifest_has_sp5']
          and g['speed_max_ok'] and g['gain_curve_unchanged'] and g['queue_no_time_drop']
          and g['n_pyc'] == 0 and g['n_blacklist'] == 0 and g['n_ufffd'] == 0
          and g['model_binding']['ok'] and g['sp5_metadata_unchanged']
          and g['sp1_zip_metadata_unchanged'] and not sync['mismatch'])
    if not ok:
        ev['verdict'] = 'FAIL'
        write_bytes(BUILD_REPORT, (json.dumps(ev, ensure_ascii=False, indent=1) + '\n').encode('utf-8'))
        return 1

    # 7. Acceptance evidence with content binding (README excluded: zip gate patches size line).
    binding_files = {}
    for rel in pkg_py(SP6) + [
        'release.json', 'package_profile.json', 'app/MANIFEST.json',
        'ext/bridge/version.py', 'ext/bridge/engine_runtime.py',
        'ext/extension/manifest.json', 'ext/extension/player.js',
        'ext/release.json', 'ext/USER_GUIDE.md', 'cuda_env/pyvenv.cfg',
    ]:
        rel = rel.replace('\\', '/')
        p = SP6 / rel.replace('/', os.sep)
        binding_files[rel] = sha256_file(p)
    tree = hashlib.sha256()
    for k in sorted(binding_files):
        tree.update(k.encode('utf-8') + b'\0' + binding_files[k].encode('ascii') + b'\n')
    checks = []
    for name, passed, detail in [
        ('release_version_sp6', g['release_version'] == VERSION, g['release_version']),
        ('profile_specialmvp_cuda', g['profile'] == 'specialmvp' and g['allow_cuda'] is True, prof),
        ('ext_v0425_commit', got_ver == EXT_VERSION and ext_manifest.get('version') == EXT_VERSION,
         {'bridge': got_ver, 'manifest': ext_manifest.get('version'), 'commit': ext_commit_full}),
        ('engine_runtime_lf_equivalent', lf_hash(engine_zip) == lf_hash(engine_repo), lf_hash(engine_zip)),
        ('player_js_ufffd_zero', player.count('\ufffd') == 0, player.count('\ufffd')),
        ('all_text_ufffd_zero', g['n_ufffd'] == 0, g['n_ufffd']),
        ('speed_cap_1_70', g['speed_max_ok'], consts),
        ('queue_no_time_drop', g['queue_no_time_drop'], overflow),
        ('app_dev_sync_zero_mismatch', not sync['mismatch'], len(sync['synced'])),
        ('model_binding_96', g['model_binding']['ok'], g['model_binding']),
        ('no_pyc_or_blacklist', g['n_pyc'] == 0 and g['n_blacklist'] == 0,
         {'pyc': g['n_pyc'], 'blacklist': g['n_blacklist']}),
        ('sp5_metadata_unchanged', g['sp5_metadata_unchanged'], ev['sp5_before']),
        ('old_sp1_zip_unchanged', g['sp1_zip_metadata_unchanged'], old_zip_before),
    ]:
        checks.append({'name': name, 'verdict': 'PASS' if passed else 'FAIL', 'detail': detail})
    accept = {
        'pkg': str(SP6), 'pkg_name': SP6_NAME, 'version': VERSION,
        'verdict': 'PASS（静态包内容验收；未跑设备推理/计时）',
        'open_issues': [
            {'id': 'NO_RUNTIME_SMOKE',
             'detail': 'No device-level runtime, timing, or end-to-end smoke was run; no MACHINE_LOCK and no ACCEPTED signature.'}
        ],
        'checks': checks,
        'pkg_content': {'n_files': len(binding_files), 'files': binding_files,
                        'tree_digest': tree.hexdigest()},
        'source_repo_head': repo_head, 'ext_commit': ext_commit_full,
        'sp5_untouched_metadata_sha256': ev['sp5_before']['metadata_sha256'],
        'n_files_dir': nfinal, 'dir_bytes': bfinal,
        'finished': time.strftime('%Y-%m-%d %H:%M:%S'),
    }
    write_bytes(ACCEPT, (json.dumps(accept, ensure_ascii=False, indent=1) + '\n').encode('utf-8'))
    ev['verdict'] = 'PASS'
    ev['acceptance'] = str(ACCEPT)
    ev['acceptance_tree_digest'] = tree.hexdigest()
    ev['finished'] = time.strftime('%Y-%m-%d %H:%M:%S')
    ev['elapsed_s'] = round(time.time() - t0, 1)
    write_bytes(BUILD_REPORT, (json.dumps(ev, ensure_ascii=False, indent=1) + '\n').encode('utf-8'))
    print(json.dumps({'verdict': ev['verdict'], 'n_files': nfinal, 'dir_bytes': bfinal,
                      'app_synced': len(sync['synced']), 'model_binding': g['model_binding']['ok'],
                      'acceptance': str(ACCEPT), 'build_report': str(BUILD_REPORT),
                      'elapsed_s': ev['elapsed_s']}, ensure_ascii=False))
    return 0


if __name__ == '__main__':
    sys.exit(main())
