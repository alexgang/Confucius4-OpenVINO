# -*- coding: utf-8 -*-
"""sp7 独立验包：zip 完整性 + 内容绑定 + MT3 身份 + 退役状态。"""
from __future__ import annotations

import hashlib
import io
import json
import os
import time
import zipfile
from datetime import datetime
from pathlib import Path

HOME = Path(r'C:\Users\Trekker-PTL')
REPO = HOME / 'confucius4-openvino'
RESULTS = REPO / 'results' / 'app'
NAME = 'Confucius4_LiveCaption_SpecialMVP_v1.0-sp7'
PKG = HOME / NAME
ZIP = HOME / 'shared' / 'specialmvp' / (NAME + '.zip')
SP6 = HOME / 'Confucius4_LiveCaption_SpecialMVP_v1.0-sp6'
SP6_ZIP = HOME / 'shared' / 'specialmvp' / 'Confucius4_LiveCaption_SpecialMVP_v1.0-sp6.zip'
BUILD = RESULTS / 'specialmvp_sp7_build.json'
VERIFY = RESULTS / 'specialmvp_sp7_verify.json'
ACCEPT = RESULTS / 'specialmvp_sp7_acceptance.json'
ZIP_REPORT = RESULTS / 'specialmvp_sp7_zip.json'
RETIRE = RESULTS / 'sp6_retired_20261130.json'
RESULT = RESULTS / 'specialmvp_sp7_zip_verify.json'
MT3_SHA = 'ce1911275929d30612cddbde27f707aac8498f58df9f1c47dcf38d2ca5db1285'


def sha(p: Path) -> str:
    h = hashlib.sha256()
    with p.open('rb') as f:
        for c in iter(lambda: f.read(1 << 22), b''):
            h.update(c)
    return h.hexdigest()


def dir_files(root: Path):
    out = {}
    for dp, _dn, fns in os.walk(root):
        for f in fns:
            p = Path(dp) / f
            out[str(p.relative_to(root)).replace('\\', '/')] = p.stat().st_size
    return out


def main():
    t0 = time.time()
    for p in (ZIP, BUILD, VERIFY, ACCEPT, ZIP_REPORT, RETIRE):
        if not p.is_file():
            raise RuntimeError('missing artifact: %s' % p)
    build = json.loads(BUILD.read_text(encoding='utf-8'))
    verify = json.loads(VERIFY.read_text(encoding='utf-8'))
    accept = json.loads(ACCEPT.read_text(encoding='utf-8'))
    report = json.loads(ZIP_REPORT.read_text(encoding='utf-8'))
    retire = json.loads(RETIRE.read_text(encoding='utf-8'))

    disk = dir_files(PKG)
    with zipfile.ZipFile(ZIP) as zf:
        names = zf.namelist()
        bad_crc = zf.testzip()
        zsizes = {i.filename: i.file_size for i in zf.infolist()}
    # 🔴 zip 条目带顶层包名前缀（解压后带顶层目录）⇒ 与目录相对路径比较前必须剥掉，
    #    否则 41376 项「全不匹配」是判据自身缺陷（§247 同类假 FAIL）。
    prefix = NAME + '/'
    znames = [n[len(prefix):] if n.startswith(prefix) else n for n in names]
    zsizes_norm = {(k[len(prefix):] if k.startswith(prefix) else k): v
                   for k, v in zsizes.items()}
    zip_sha = sha(ZIP)

    import re
    pass_sizes = [int(m.group(1)) for a in report.get('actions', [])
                  for m in [re.search(r'zip pass [12]:\s*(\d+) B', str(a))] if m]
    rverify = report.get('verify', {})
    dir_item = next((i for i in retire.get('items', []) if i.get('item') == 'sp6 dir'), {})
    iso = dir_item.get('isolation_path', '')
    iso_ok = bool(iso) and os.path.isdir(iso) and sum(
        len(fn) for dp, dn, fn in os.walk(iso)) == 41376
    checks = {
        'zip_exists_and_nonempty': ZIP.stat().st_size > 0,
        'zip_crc_test_none': bad_crc is None,
        'zip_entry_count_matches_dir': len(names) == len(disk),
        'zip_name_set_matches_dir': set(znames) == set(disk),
        'zip_entry_sizes_match_dir': all(zsizes_norm.get(k) == v for k, v in disk.items()),
        'zip_top_level_prefix_consistent': all(n.startswith(prefix) for n in names),
        'two_pass_sizes_converged': len(pass_sizes) == 2 and len(set(pass_sizes)) == 1 and pass_sizes[-1] == ZIP.stat().st_size,
        'report_verify_matches': (rverify.get('zip_bytes') == ZIP.stat().st_size
                                  and rverify.get('n_files_match') is True
                                  and rverify.get('pyc_in_zip') == 0
                                  and rverify.get('blacklist_in_zip') == 0),
        'zip_report_manifest_binding': (report.get('manifest_model_binding', {}).get('n_files') == 96
                                        and report.get('manifest_model_binding', {}).get('n_models') == 7),
        'pyc_in_zip_zero': not any(n.endswith('.pyc') for n in names),
        'blacklist_in_zip_zero': not any('__pycache__' in n for n in names),
        'build_verdict_pass': build.get('verdict') == 'PASS',
        'standalone_verify_33_pass': verify.get('verdict') == 'PASS' and verify.get('n_pass') == verify.get('n_checks'),
        'acceptance_verdict_pass': str(accept.get('verdict')).startswith('PASS'),
        'acceptance_belongs_to_sp7': os.path.normcase(str(accept.get('pkg'))).rstrip('\\/') == os.path.normcase(str(PKG)).rstrip('\\/'),
        'acceptance_pkg_files_rebound': all(
            (PKG / rel.replace('/', os.sep)).is_file() and sha(PKG / rel.replace('/', os.sep)) == want
            for rel, want in accept['pkg_content']['files'].items() if rel != 'README_zh.md'),
        'readme_size_line_backfilled': (format(len(disk), ',') in (PKG / 'README_zh.md').read_text(encoding='utf-8')
                                        and format(sum(disk.values()), ',') in (PKG / 'README_zh.md').read_text(encoding='utf-8')
                                        and format(ZIP.stat().st_size, ',') in (PKG / 'README_zh.md').read_text(encoding='utf-8')),
        'mt3_bin_sha_in_dir': sha(PKG / 'models' / 'mt' / 'mt3-int8sym-cw-q' / 'openvino_model.bin') == MT3_SHA,
        'no_mt2_dir_in_pkg': not (PKG / 'models' / 'mt' / 'mt2-int8sym-cw-q').exists(),
        'release_version_is_sp7': json.loads((PKG / 'release.json').read_text(encoding='utf-8'))['version'] == '1.0-sp7',
        'sp6_dir_retired': not SP6.exists(),
        'sp6_zip_retired': not SP6_ZIP.exists(),
        'sp6_zip_in_recycle_bin': any(
            i.get('item') == 'sp6 zip' and i.get('recycle_marker_found')
            for i in retire.get('items', [])),
        'sp6_dir_isolated_intact': iso_ok,
        'sp6_retire_evidence_pass': retire.get('reversible') is True and retire.get('verdict') == 'PASS',
    }
    n_pass = sum(1 for v in checks.values() if v)
    out = {
        'verdict': 'PASS' if n_pass == len(checks) else 'FAIL',
        'checked_at': datetime.now().strftime('%Y-%m-%d %H:%M:%S'),
        'package': NAME,
        'zip': str(ZIP),
        'zip_bytes': ZIP.stat().st_size,
        'zip_entries': len(names),
        'zip_sha256': zip_sha,
        'dir_files': len(disk),
        'dir_bytes': sum(disk.values()),
        'mt3_bin_sha256': MT3_SHA,
        'n_checks': len(checks),
        'n_pass': n_pass,
        'checks': checks,
        'failed': [k for k, v in checks.items() if not v],
        'elapsed_s': round(time.time() - t0, 1),
        'limitations': '静态验包 only；未跑设备推理/计时/整链冒烟，未签 ACCEPTED。',
    }
    tmp = RESULT.with_name(RESULT.name + '.tmp')
    tmp.write_text(json.dumps(out, ensure_ascii=False, indent=2) + '\n', encoding='utf-8', newline='\n')
    os.replace(tmp, RESULT)
    print(json.dumps({k: v for k, v in out.items() if k != 'checks'}, ensure_ascii=False, indent=1))
    if out['verdict'] != 'PASS':
        raise SystemExit(2)


if __name__ == '__main__':
    main()
