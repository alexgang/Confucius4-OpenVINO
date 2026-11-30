#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""Independent verification of Special MVP v1.0-sp6 folder + new zip."""
from __future__ import annotations

import fnmatch
import hashlib
import io
import json
import os
from pathlib import Path
import re
import time
import zipfile

HOME = Path(r'C:\Users\Trekker-PTL')
REPO = HOME / 'confucius4-openvino'
RESULTS = REPO / 'results' / 'app'
SP5_NAME = 'Confucius4_LiveCaption_SpecialMVP_v1.0-sp5'
SP6_NAME = 'Confucius4_LiveCaption_SpecialMVP_v1.0-sp6'
SP5 = HOME / SP5_NAME
SP6 = HOME / SP6_NAME
ZIP = HOME / 'shared' / 'specialmvp' / (SP6_NAME + '.zip')
OLD_ZIP = HOME / 'shared' / 'specialmvp' / (SP5_NAME.replace('sp5', 'sp1') + '.zip')
BUILD = RESULTS / 'specialmvp_sp6_build.json'
ACCEPT = RESULTS / 'specialmvp_sp6_acceptance.json'
ZIP_REPORT = RESULTS / 'specialmvp_sp6_zip.json'
RESULT = RESULTS / 'specialmvp_sp6_zip_verify.json'


def sha256_file(p: Path) -> str:
    h = hashlib.sha256()
    with p.open('rb') as f:
        for chunk in iter(lambda: f.read(1 << 22), b''):
            h.update(chunk)
    return h.hexdigest()


def write_json(p: Path, data):
    tmp = p.with_name(p.name + '.tmp')
    tmp.write_text(json.dumps(data, ensure_ascii=False, indent=1) + '\n',
                   encoding='utf-8', newline='\n')
    os.replace(tmp, p)


def dir_files(root: Path):
    out = {}
    for dp, _dn, fns in os.walk(root):
        for f in fns:
            p = Path(dp) / f
            out[str(p.relative_to(root)).replace('\\', '/')] = p.stat().st_size
    return out


def metadata_digest(root: Path):
    meta = []
    for dp, _dn, fns in os.walk(root):
        for f in fns:
            p = Path(dp) / f
            st = p.stat()
            meta.append([str(p.relative_to(root)).replace('\\', '/'), st.st_size, st.st_mtime_ns])
    return hashlib.sha256(json.dumps(sorted(meta)).encode()).hexdigest()


def main():
    for p in (ZIP, BUILD, ACCEPT, ZIP_REPORT):
        if not p.is_file():
            raise RuntimeError('missing expected artifact: %s' % p)
    build = json.loads(BUILD.read_text(encoding='utf-8'))
    accept = json.loads(ACCEPT.read_text(encoding='utf-8'))
    zr = json.loads(ZIP_REPORT.read_text(encoding='utf-8'))
    disk = dir_files(SP6)
    zip_sha = sha256_file(ZIP)
    with zipfile.ZipFile(ZIP, 'r') as z:
        names = z.namelist()
        bad_crc = z.testzip()
        base = names[0].split('/')[0]
        rel = json.loads(z.read(base + '/release.json'))
        ext_manifest = json.loads(z.read(base + '/ext/extension/manifest.json'))
        ver_py = z.read(base + '/ext/bridge/version.py').decode('utf-8')
        player = z.read(base + '/ext/extension/player.js').decode('utf-8', 'replace')
        zh = z.read(base + '/README_zh.md').decode('utf-8')
        en = z.read(base + '/README_en.md').decode('utf-8')
    ext_ver = next((ln.split('=')[1].strip().strip('"\'') for ln in ver_py.splitlines()
                    if ln.strip().startswith('EXT_VERSION')), None)

    # Acceptance content binding must still describe the final package.
    binding = accept['pkg_content']['files']
    binding_bad = []
    tree = hashlib.sha256()
    for r in sorted(binding):
        p = SP6 / r.replace('/', os.sep)
        if not p.is_file() or sha256_file(p) != binding[r]:
            binding_bad.append(r)
        tree.update(r.encode('utf-8') + b'\0' + binding[r].encode('ascii') + b'\n')

    expected_names = {SP6_NAME + '/' + r for r in disk}
    sizes = [int(x) for x in re.findall(r'zip pass \d+: (\d+) B', '\n'.join(zr.get('actions', [])))]
    zip_bytes = ZIP.stat().st_size
    zh_size_line = next((ln for ln in zh.splitlines() if ln.startswith('* **包体积（实测）**')), '')
    en_size_line = next((ln for ln in en.splitlines() if ln.startswith('* **Package size (measured)**')), '')
    checks = {
        'zip_exists_and_nonempty': zip_bytes > 0,
        'zip_crc_test_none': bad_crc is None,
        'zip_entry_count_matches_dir': len(names) == len(disk),
        'zip_name_set_matches_dir': set(names) == expected_names,
        'two_pass_sizes_converged': len(sizes) == 2 and len(set(sizes)) == 1 and sizes[-1] == zip_bytes,
        'zip_report_bytes_match': zr.get('verify', {}).get('zip_bytes') == zip_bytes,
        'release_version_sp6': rel.get('version') == '1.0-sp6',
        'ext_version_0425': ext_ver == '0.4.25' and ext_manifest.get('version') == '0.4.25',
        'player_js_ufffd_zero': player.count('\ufffd') == 0,
        'readme_zh_has_final_zip_bytes': format(zip_bytes, ',') in zh_size_line,
        'readme_en_no_pending_zip': 'zip **pending**' not in en_size_line,
        'acceptance_binding_unchanged': not binding_bad and tree.hexdigest() == accept['pkg_content']['tree_digest'],
        'no_pyc_in_zip': not [n for n in names if n.endswith('.pyc') or '__pycache__/' in n],
        'no_bridge_token_or_pid_in_zip': not [n for n in names if '/bridge_token' in n or n.endswith('.pid')],
        'sp5_metadata_unchanged': metadata_digest(SP5) == build['sp5_before']['metadata_sha256'],
        'old_sp1_zip_metadata_unchanged': [OLD_ZIP.stat().st_size, OLD_ZIP.stat().st_mtime_ns] == build['old_sp1_zip_before'],
        'new_zip_path_distinct_from_old': str(ZIP) != str(OLD_ZIP),
    }
    payload = {
        'verdict': 'PASS' if all(checks.values()) else 'FAIL',
        'created_at': time.strftime('%Y-%m-%d %H:%M:%S'),
        'pkg': str(SP6), 'zip': str(ZIP),
        'zip_bytes': zip_bytes,
        'zip_mtime': time.strftime('%Y-%m-%d %H:%M:%S', time.localtime(ZIP.stat().st_mtime)),
        'zip_sha256': zip_sha,
        'dir_files': len(disk), 'dir_bytes': sum(disk.values()),
        'zip_entries': len(names), 'zip_crc_first_bad': bad_crc,
        'two_pass_sizes': sizes,
        'release_version': rel.get('version'),
        'ext_version': ext_ver,
        'source_repo_head': build.get('repo_head'),
        'ext_commit': build.get('ext_commit_full'),
        'acceptance_tree_digest': tree.hexdigest(),
        'binding_mismatches': binding_bad,
        'old_sp1_zip': {'path': str(OLD_ZIP), 'bytes': OLD_ZIP.stat().st_size,
                        'mtime': time.strftime('%Y-%m-%d %H:%M:%S', time.localtime(OLD_ZIP.stat().st_mtime))},
        'checks': checks,
        'limitations': ['Static package verification only; no device inference, timing, or end-to-end smoke.',
                        'No ACCEPTED signature; runtime smoke remains an open issue.'],
        'producer': 'results/app/specialmvp_sp6_verify_zip.py',
    }
    write_json(RESULT, payload)
    print(json.dumps({'verdict': payload['verdict'], 'zip_bytes': zip_bytes,
                      'zip_sha256': zip_sha, 'checks_pass': sum(checks.values()),
                      'checks_total': len(checks), 'result': str(RESULT)}, ensure_ascii=False))
    return 0 if payload['verdict'] == 'PASS' else 1


if __name__ == '__main__':
    raise SystemExit(main())
