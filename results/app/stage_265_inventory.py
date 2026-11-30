# -*- coding: utf-8 -*-
"""入库前清单：本轮 §265 / sp6 退役 / sp7 交付的全部证据与产生脚本。

纪律：证据落盘（文件数 / mtime / 字节数 / SHA256）；
「证据 json 入库 ⇒ 产生脚本也入库」⇒ 被 .gitignore 忽略的
_append_status_265.py 复制成规范命名 status_265_append.py（逐字节相同）。
另外检查行尾，找出需要补 `-text` 字节保护的文件（autocrlf=true）。
"""
import glob
import hashlib
import io
import json
import os
import shutil
from datetime import datetime, timezone

REPO = 'C:/Users/Trekker-PTL/confucius4-openvino'
R = REPO + '/results/app/'

TRACKED_MODIFIED = [
    '.gitattributes',
    'results/app/.gitattributes',
    'status/app/STATUS_APP.md',
]

EXPLICIT = [
    'status/app/STATUS_APP_sec265_detail_20261130.md',
    'results/app/mt3_scan_20261130.json',
    'results/app/_mt3_scan_20261130.py',
    'results/app/_sp6_recycle_probe.py',
    'results/app/_sp6_retire.py',
    'results/app/_sp6_retire_fallback.py',
    'results/app/_sp6_retire_snapshot.py',
    'results/app/sp6_retired_20261130.json',
    'results/app/specialmvp_sp7_build.py',
    'results/app/specialmvp_sp7_build.json',
    'results/app/_sp7_check_substitutions.py',
    'results/app/specialmvp_sp7_verify.py',
    'results/app/specialmvp_sp7_verify.json',
    'results/app/specialmvp_sp7_acceptance.json',
    'results/app/_sp7_fix_acceptance.py',
    'results/app/specialmvp_sp7_zip.json',
    'results/app/specialmvp_sp7_verify_zip.py',
    'results/app/specialmvp_sp7_zip_verify.json',
    'results/app/status_265_verify.json',
    'results/app/_verify_status_265.py',
]

# 1) 被忽略的 STATUS §265 产生脚本 ⇒ 规范命名副本（逐字节相同）
SRC = R + '_append_status_265.py'
DST = R + 'status_265_append.py'
src_bytes = io.open(SRC, 'rb').read()
if os.path.exists(DST):
    assert io.open(DST, 'rb').read() == src_bytes, 'existing copy differs'
else:
    with open(DST, 'wb') as f:
        f.write(src_bytes)
    shutil.copystat(SRC, DST)
assert io.open(DST, 'rb').read() == src_bytes
EXPLICIT.append('results/app/status_265_append.py')

# 2) sp6 快照目录逐文件展开
SNAP = sorted(glob.glob(R + 'sp6_defect_snapshot_20261130/*'))
EXPLICIT += ['results/app/sp6_defect_snapshot_20261130/' + os.path.basename(p) for p in SNAP]

# 3) 清单脚本、补 -text 脚本与输出也入库
EXPLICIT.append('results/app/stage_265_inventory.py')
EXPLICIT.append('results/app/stage_265_gitattributes.py')


def sha(b):
    return hashlib.sha256(b).hexdigest()


def stat_one(rel):
    p = REPO + '/' + rel
    b = io.open(p, 'rb').read()
    st = os.stat(p)
    return {
        'path': rel,
        'bytes': len(b),
        'sha256': sha(b),
        'mtime_utc': datetime.fromtimestamp(st.st_mtime, timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ'),
        'crlf': b.count(b'\r\n'),
        'lf_total': b.count(b'\n'),
    }


def main():
    files = [stat_one(x) for x in TRACKED_MODIFIED + EXPLICIT]
    assert len({f['path'] for f in files}) == len(files), 'duplicate paths'

    ga = io.open(REPO + '/results/app/.gitattributes', encoding='utf-8').read()
    ga_root = io.open(REPO + '/.gitattributes', encoding='utf-8').read()
    unprotected_crlf = []
    unprotected_evidence = []
    for f in files:
        rel_in_results = f['path'].replace('results/app/', '/', 1)
        needle_root = '/' + f['path'] + ' -text'
        needle_res = (rel_in_results if rel_in_results.startswith('/') else '/' + rel_in_results) + ' -text'
        covered = needle_root in ga_root or needle_res in ga
        f['text_protected'] = covered
        if f['crlf'] and not covered:
            unprotected_crlf.append(f['path'])
        is_attr = f['path'].endswith('.gitattributes')
        if not covered and not is_attr:
            unprotected_evidence.append(f['path'])

    out = {
        'generated_utc': datetime.now(timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ'),
        'purpose': 'pre-commit inventory for STATUS §265 / sp6 retire / SpecialMVP sp7',
        'repo_head_at_start': '495437231b3ab93757fdf5075229b0a9fd30ed4c',
        'n_tracked_modified': len(TRACKED_MODIFIED),
        'n_new_files': len(EXPLICIT) + 1,  # +1 = this inventory json
        'append_script_copy': {
            'ignored_original': 'results/app/_append_status_265.py',
            'committed_copy': 'results/app/status_265_append.py',
            'byte_identical': True,
            'sha256': sha(src_bytes),
        },
        'unprotected_crlf_files': unprotected_crlf,
        'unprotected_evidence_files': unprotected_evidence,
        'files': files,
    }
    dest = R + 'stage_265_inventory_20261130.json'
    with open(dest, 'w', encoding='utf-8', newline='\n') as f:
        json.dump(out, f, ensure_ascii=False, indent=2)
        f.write('\n')
    # 清单文件自身不做自引用哈希（写了就不是那份字节了）⇒ 只在 stdout 报实测值
    own = io.open(dest, 'rb').read()
    print(json.dumps({
        'verdict': 'PASS',
        'n_files_listed': len(files),
        'n_new_files': out['n_new_files'],
        'unprotected_crlf_files': unprotected_crlf,
        'unprotected_evidence_files': unprotected_evidence,
        'inventory': dest,
        'inventory_bytes': len(own),
        'inventory_sha256': sha(own),
    }, ensure_ascii=False, indent=2))


if __name__ == '__main__':
    main()
