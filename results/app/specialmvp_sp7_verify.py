# -*- coding: utf-8 -*-
"""sp7 独立验收：AST 交叉闸门 + 反证组 + 静态包内容绑定。

不 import 被检包内任何模块（只用 ast 直读 + 文件系统），避免影子包/环境干扰。
反证组：sp6 是真实的有缺陷旧产物，同一闸门必须 FAIL；另加内存级数据篡改反证。
"""
from __future__ import annotations

import ast
import copy
import hashlib
import io
import json
import os
import time
from datetime import datetime

HOME = 'C:/Users/Trekker-PTL'
REPO = HOME + '/confucius4-openvino'
SP6 = HOME + '/Confucius4_LiveCaption_SpecialMVP_v1.0-sp6'
SP7 = HOME + '/Confucius4_LiveCaption_SpecialMVP_v1.0-sp7'
SP5 = HOME + '/Confucius4_LiveCaption_SpecialMVP_v1.0-sp5'
OLD_ZIP = HOME + '/shared/specialmvp/Confucius4_LiveCaption_SpecialMVP_v1.0-sp1.zip'
SP6_ZIP = HOME + '/shared/specialmvp/Confucius4_LiveCaption_SpecialMVP_v1.0-sp6.zip'
MT3_BIN_SHA = 'ce1911275929d30612cddbde27f707aac8498f58df9f1c47dcf38d2ca5db1285'
MT2_BIN_SHA = 'a9956484ceba95a892c05fbd6f86aae5b93b147ccabcfc6ce6fe83e8cfc27c36'
VERIFY_JSON = REPO + '/results/app/specialmvp_sp7_verify.json'
ACCEPT_JSON = REPO + '/results/app/specialmvp_sp7_acceptance.json'


def sha(p):
    h = hashlib.sha256()
    with open(p, 'rb') as f:
        for c in iter(lambda: f.read(1 << 20), b''):
            h.update(c)
    return h.hexdigest()


def extract_mt_expectation(pkg):
    """AST 直读包内 translator.py：默认变体 + _MT_DIR 三元式两个目录名。"""
    src = io.open(os.path.join(pkg, 'app', 'translator.py'), encoding='utf-8').read()
    tree = ast.parse(src)
    default, dirs = None, None
    for n in ast.walk(tree):
        if (isinstance(n, ast.Call) and isinstance(n.func, ast.Attribute)
                and n.func.attr == 'get' and len(n.args) >= 2
                and isinstance(n.args[0], ast.Constant)
                and n.args[0].value == 'LIVECAP_MT_VARIANT'
                and isinstance(n.args[1], ast.Constant)):
            default = n.args[1].value
    for n in tree.body:
        if (isinstance(n, ast.Assign)
                and any(getattr(t, 'id', None) == '_MT_DIR' for t in n.targets)
                and isinstance(n.value, ast.IfExp)
                and isinstance(n.value.body, ast.Constant)
                and isinstance(n.value.orelse, ast.Constant)):
            dirs = (n.value.body.value, n.value.orelse.value)
    assert default in ('mt2', 'mt3'), 'cannot extract default MT variant'
    assert dirs, 'cannot extract _MT_DIR ternary'
    return {'default_variant': default, 'dir_pair': list(dirs),
            'chosen_dir': dirs[0] if default == 'mt3' else dirs[1]}


def check_manifest_files(entry, mtdir):
    if not entry or len(entry.get('files', [])) != 12:
        return False
    for f in entry['files']:
        p = os.path.join(mtdir, f['name'])
        if not os.path.isfile(p):
            return False
        if os.path.getsize(p) != f['bytes'] or sha(p) != f['sha256']:
            return False
        if f['sha256'] != f['source_sha256'] or f['match'] is not True:
            return False
    return True


def cross_gate(pkg, expect_bin_sha=MT3_BIN_SHA):
    """代码期望变体 ↔ 包内实际目录 ↔ MANIFEST 键 ↔ IR bin SHA 四重交叉。"""
    exp = extract_mt_expectation(pkg)
    mtdir = os.path.join(pkg, 'models', 'mt')
    subdirs = sorted(d for d in os.listdir(mtdir) if os.path.isdir(os.path.join(mtdir, d)))
    chosen = os.path.join(mtdir, exp['chosen_dir'])
    man = json.load(io.open(os.path.join(pkg, 'app', 'MANIFEST.json'), encoding='utf-8'))
    mt_keys = [k for k in man['models'] if k.startswith('mt/')]
    entry = man['models'].get('mt/' + exp['chosen_dir'])
    binp = os.path.join(chosen, 'openvino_model.bin')
    s = sha(binp) if os.path.isfile(binp) else None
    r = {
        'default_variant_is_mt3': exp['default_variant'] == 'mt3',
        'chosen_dir_exists': os.path.isdir(chosen),
        'no_old_variant_dir': not any('mt2' in d for d in subdirs),
        'mt_subdirs_exactly_one': subdirs == [exp['chosen_dir']],
        'manifest_mt_key_matches': mt_keys == ['mt/' + exp['chosen_dir']],
        'manifest_n_models_is_7': man['n_models'] == '7' and len(man['models']) == 7,
        'manifest_all_match': man['all_match'] is True and man['n_mismatches'] == 0,
        'bin_sha_is_mt3': s == expect_bin_sha,
        'bin_sha_not_old': s not in (None, MT2_BIN_SHA),
        'manifest_12_files_sha_match': check_manifest_files(entry, chosen),
    }
    return r, exp, subdirs, man


def docs_gate(pkg):
    out = {}
    for rel in ['README_zh.md', 'README_en.md', 'README_perftest.txt',
                'THIRD_PARTY.md', 'package_profile.json']:
        t = io.open(os.path.join(pkg, rel), encoding='utf-8').read()
        out['no_old_literal/' + rel] = ('mt2-' not in t) and ('Hy-MT2' not in t)
    man = json.load(io.open(os.path.join(pkg, 'app', 'MANIFEST.json'), encoding='utf-8'))
    out['manifest_no_old_model_key'] = not any('mt2' in k for k in man['models'])
    out['manifest_no_old_dir_literal'] = 'mt2-int8sym-cw-q' not in json.dumps(man, ensure_ascii=False)
    rel = json.load(io.open(os.path.join(pkg, 'release.json'), encoding='utf-8'))
    legacy = {k: v for k, v in rel.items() if k != 'sp7_changes'}
    out['release_legacy_no_old_literal'] = 'mt2' not in json.dumps(legacy, ensure_ascii=False).lower()
    out['release_version_is_sp7'] = rel.get('version') == '1.0-sp7'
    out['release_has_sp7_changes'] = isinstance(rel.get('sp7_changes'), list) and len(rel['sp7_changes']) >= 5
    out['package_profile_unchanged_shape'] = json.load(
        io.open(os.path.join(pkg, 'package_profile.json'), encoding='utf-8'))['profile'] == 'specialmvp'
    return out


def model_inventory(pkg):
    n, b = 0, 0
    for dp, dn, fn in os.walk(os.path.join(pkg, 'models')):
        for f in fn:
            n += 1
            b += os.path.getsize(os.path.join(dp, f))
    return {'n_files': n, 'bytes': b}


def old_packages_untouched():
    out = {}
    out['sp6_release_still_sp6'] = json.load(
        io.open(os.path.join(SP6, 'release.json'), encoding='utf-8'))['version'] == '1.0-sp6'
    out['sp6_mt2_dir_kept'] = os.path.isdir(os.path.join(SP6, 'models', 'mt', 'mt2-int8sym-cw-q'))
    out['sp5_release_still_sp5'] = json.load(
        io.open(os.path.join(SP5, 'release.json'), encoding='utf-8'))['version'] == '1.0-sp5'
    out['sp1_zip_exists'] = os.path.getsize(OLD_ZIP) == 14244490059
    out['sp6_zip_exists'] = os.path.getsize(SP6_ZIP) == 14244768228
    return out


def tree_digest(pkg):
    """产品自有文件（排除 models/cuda_env/python）绑定，供后续出包闸门使用。"""
    rows = []
    for dp, dn, fn in os.walk(pkg):
        rel = os.path.relpath(dp, pkg).replace('\\', '/')
        if rel == 'models' or rel.startswith('models/') or rel in ('cuda_env', 'python') or rel.startswith(('cuda_env/', 'python/')):
            continue
        dn[:] = [d for d in dn if d not in ('__pycache__',)]
        for f in sorted(fn):
            if f.endswith('.pyc'):
                continue
            p = os.path.join(dp, f)
            r = os.path.relpath(p, pkg).replace('\\', '/')
            rows.append('%s|%d|%s' % (r, os.path.getsize(p), sha(p)))
    payload = '\n'.join(rows).encode('utf-8')
    return {'n_files': len(rows), 'digest': hashlib.sha256(payload).hexdigest(),
            'rows': rows}


def main():
    assert os.path.isdir(SP7), 'sp7 not built'
    t0 = time.time()
    cross, exp, subdirs, man = cross_gate(SP7)
    docs = docs_gate(SP7)
    inv = model_inventory(SP7)
    old = old_packages_untouched()

    base = {
        'expected_model_n_files': inv['n_files'] == 96,
        'no_pyc_in_package': not any(
            f.endswith('.pyc') for dp, dn, fn in os.walk(SP7) for f in fn),
        'pkg_models_root_points_to_sp7': man['pkg_models_root'].endswith(
            'Confucius4_LiveCaption_SpecialMVP_v1.0-sp7\\models'),
        'mt3_dir_bytes': sum(os.path.getsize(
            os.path.join(SP7, 'models', 'mt', 'mt3-int8sym-cw-q', f))
            for f in os.listdir(os.path.join(SP7, 'models', 'mt', 'mt3-int8sym-cw-q'))) == 1812128076,
    }

    # 反证组 ①：sp6 是真实坏包，同一闸门必须 FAIL
    r6, e6, s6, _ = cross_gate(SP6)
    failed6 = sorted(k for k, v in r6.items() if not v)
    expected_fail6 = {'chosen_dir_exists', 'no_old_variant_dir', 'manifest_mt_key_matches',
                      'bin_sha_is_mt3', 'manifest_12_files_sha_match'}
    # 反证组 ②：把期望 SHA 换成旧权重，闸门必须拒绝（判据不是恒真）
    r7wrong, _, _, _ = cross_gate(SP7, expect_bin_sha=MT2_BIN_SHA)
    # 反证组 ③：内存里真改坏被检数据（MANIFEST 首个文件 SHA）
    entry = copy.deepcopy(man['models']['mt/mt3-int8sym-cw-q'])
    entry['files'][0]['sha256'] = '0' * 64
    tampered_rejected = not check_manifest_files(
        entry, os.path.join(SP7, 'models', 'mt', 'mt3-int8sym-cw-q'))

    counter = {
        'sp6_detected_as_defective': len(failed6) > 0 and expected_fail6.issubset(set(failed6)),
        'sp6_failed_checks': failed6,
        'wrong_expected_sha_rejected': r7wrong['bin_sha_is_mt3'] is False,
        'tampered_manifest_sha_rejected': tampered_rejected,
        'sp6_chosen_dir': e6['chosen_dir'],
        'sp6_actual_mt_subdirs': s6,
    }

    checks = {}
    checks.update(cross)
    checks.update(docs)
    checks.update(base)
    checks.update(old)
    checks.update({('counter/' + k): v for k, v in counter.items() if isinstance(v, bool)})
    n_pass = sum(1 for v in checks.values() if v is True)
    all_pass = n_pass == len(checks)

    td = tree_digest(SP7)
    out = {
        'verdict': 'PASS' if all_pass else 'FAIL',
        'checked_at': datetime.now().strftime('%Y-%m-%d %H:%M:%S'),
        'package': os.path.basename(SP7),
        'n_checks': len(checks),
        'n_pass': n_pass,
        'checks': checks,
        'failed': [k for k, v in checks.items() if not v],
        'mt_expectation_from_ast': exp,
        'mt_subdirs': subdirs,
        'model_inventory': inv,
        'counter_evidence': counter,
        'elapsed_s': round(time.time() - t0, 1),
    }
    io.open(VERIFY_JSON, 'w', encoding='utf-8').write(json.dumps(out, ensure_ascii=False, indent=2))

    files_map = {}
    for row in td['rows']:
        rel, _size, digest = row.rsplit('|', 2)
        files_map[rel] = digest
    accept = {
        'pkg': SP7.replace('/', '\\'),
        'verdict': ('PASS（静态包内容验收；未跑设备推理/计时）' if all_pass else 'FAIL'),
        'package': os.path.basename(SP7),
        'version': '1.0-sp7',
        'acceptance_evidence': 'results/app/specialmvp_sp7_verify.json',
        'build_evidence': 'results/app/specialmvp_sp7_build.json',
        'n_checks': len(checks),
        'n_pass': n_pass,
        'mt_model': 'Hy-MT3-1.8B / mt3-int8sym-cw-q',
        'mt3_bin_sha256': MT3_BIN_SHA,
        'pkg_content': {'files': files_map, 'n_files': len(files_map),
                        'tree_digest': td['digest']},
        'open_issues': [
            {'id': 'NO_RUNTIME_SMOKE',
             'detail': 'No device-level inference, timing or end-to-end smoke; no MACHINE_LOCK.'},
            {'id': 'ACCEPTED_NOT_SIGNED',
             'detail': 'Static package-content acceptance only; ACCEPTED.json not signed.'},
        ],
        'limitations': '静态验收 only；EXT 与 app/*.py 与 dev/EXT 同源未改；dev 内 LIVECAP_MT_VARIANT=mt2 开关已冻结但字面保留。',
    }
    io.open(ACCEPT_JSON, 'w', encoding='utf-8').write(json.dumps(accept, ensure_ascii=False, indent=2))

    print(json.dumps({'verdict': out['verdict'], 'n_pass': n_pass, 'n_checks': len(checks),
                      'failed': out['failed'], 'mt_expectation': exp, 'mt_subdirs': subdirs,
                      'model_inventory': inv, 'counter': counter}, ensure_ascii=False, indent=1))


if __name__ == '__main__':
    main()
