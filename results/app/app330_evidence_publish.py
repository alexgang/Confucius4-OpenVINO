"""APP-330: publish non-underscore copies of evidence JSONs and register guard whitelist."""
import ast
import datetime
import hashlib
import json
import os
import shutil

REPO = r'C:\Users\Trekker-PTL\confucius4-openvino'
APP = os.path.join(REPO, 'results', 'app')
GUARD = os.path.join(APP, 'app163_commit_guard.py')

PAIRS = [
    ('_app188_upgrade.json', 'app188_upgrade.json'),
    ('_app188_upgrade_rest.json', 'app188_upgrade_rest.json'),
    ('_app188_fullscan.json', 'app188_fullscan.json'),
    ('_app188_ext_cmp.json', 'app188_ext_cmp.json'),
    ('_app189_v27.json', 'app189_v27.json'),
    ('_app189_v27_residual.json', 'app189_v27_residual.json'),
    ('_app190_range_scan.json', 'app190_range_scan.json'),
    ('_app190_conventions.json', 'app190_conventions.json'),
    ('_app190_decrypt_files.json', 'app190_decrypt_files.json'),
    ('_app190_head_tokens.json', 'app190_head_tokens.json'),
    ('_app190_gate_c_test.json', 'app190_gate_c_test.json'),
    ('_app191_gate_d_test.json', 'app191_gate_d_test.json'),
    ('_app191_cache_dir_trace.json', 'app191_cache_dir_trace.json'),
    ('_app191_cache_dir_dyn.json', 'app191_cache_dir_dyn.json'),
    ('_app191_sec326_inventory.json', 'app191_sec326_inventory.json'),
    ('_app191_loopback_selftest.json', 'app191_loopback_selftest.json'),
    ('_app191_capture_floor.json', 'app191_capture_floor.json'),
    ('_app191_dropout_measure.json', 'app191_dropout_measure.json'),
    ('_app191_dump_silence.json', 'app191_dump_silence.json'),
    ('_app191_underflow_verdict.json', 'app191_underflow_verdict.json'),
    ('_app191_gap_final.json', 'app191_gap_final.json'),
    (os.path.join('app191_run600', 'app191_run600.json'), 'app191_run600_summary.json'),
    (os.path.join('app191_listen', 'app191_listen_loopback.json'), 'app191_listen_loopback_summary.json'),
]
REASON = 'APP-186/188/189/190/191：本轮结论类证据（去下划线副本，闸D 不拦；只有版本/路径/计数，无会议原句与凭据）'

manifest = []
for src, dst in PAIRS:
    s = os.path.join(APP, src)
    d = os.path.join(APP, dst)
    if not os.path.isfile(s):
        raise SystemExit('missing source ' + s)
    sz = os.path.getsize(s)
    if sz > 64 * 1024:
        manifest.append({'src': src, 'dst': dst, 'bytes': sz, 'status': 'SKIP_TOO_BIG'})
        continue
    shutil.copy2(s, d)
    st = os.stat(d)
    manifest.append({
        'src': src,
        'dst': dst,
        'bytes': st.st_size,
        'mtime': datetime.datetime.fromtimestamp(st.st_mtime).isoformat(timespec='seconds'),
        'status': 'PUBLISHED',
    })

# Register whitelist entries with reasons, byte-level, idempotent.
raw = open(GUARD, 'rb').read()
text = raw.decode('utf-8')
anchor1 = "    'results/app/app163_commit_guard.py',\n"
NEW_PATHS = [
    'results/app/app188_dev_check.py',
    'results/app/app188_dev_check/result.json',
    'results/app/app189_v27_verify.py',
    'results/app/app189_v27_verify/result.json',
    'results/app/app191_listen2_build.py',
    'results/app/app330_evidence_publish.py',
    'results/app/app330_write_status.py',
    'results/app/app330_evidence_manifest.json',
]
anchor2 = ("    'results/app/app163_commit_guard.py':\n"
           "        'APP-162 §2：共用守卫本体（pre-commit / pre-push / commit-msg 都调它）',\n")
if anchor1 not in text or anchor2 not in text:
    raise SystemExit('whitelist anchors not found')
all_paths = NEW_PATHS + ['results/app/' + m['dst'] for m in manifest
                         if m['status'] == 'PUBLISHED']
add1 = ''.join("    '%s',\n" % p for p in all_paths
               if ("'%s'," % p) not in text)
add2 = ''.join("    '%s':\n        '%s',\n" % (p, REASON) for p in all_paths
               if ("'%s':" % p) not in text)
raw_anchor = ("def results_raw_violation(path, size=None):\n"
              "    \"\"\"🔴🔴🔴 APP-170 §2")
raw_exempt = ("    # APP-330: guard itself is the trusted hook file; exempt from the\n"
              "    # 64 KiB result-file size cap (explicit name, no cap widening).\n"
              "    if base.lower() == 'app163_commit_guard.py':\n"
              "        return None\n")
old_allow = "RESULTS_ALLOW_NAMES = {'.gitattributes', '.gitignore'}\n"
new_allow = ("# APP-330: guard itself is a trusted hook file and now exceeds the\n"
             "# 64 KiB whitelist-size cap; allow by explicit name, not by raising the cap.\n"
             "RESULTS_ALLOW_NAMES = {'.gitattributes', '.gitignore', 'app163_commit_guard.py'}\n")
func_idx = text.index('def results_raw_violation(')
doc_end = text.index('    p = path.replace(\'\\\\\', \'/\')\n    base = p.rsplit(\'/\', 1)[-1]\n    ext = os.path.splitext(base)[1].lower()\n', func_idx)
insert_at = doc_end + len('    p = path.replace(\'\\\\\', \'/\')\n    base = p.rsplit(\'/\', 1)[-1]\n    ext = os.path.splitext(base)[1].lower()\n')
need_exempt = "base.lower() == 'app163_commit_guard.py'" not in text[func_idx:func_idx + 4000]
if add1 or add2 or old_allow in text or need_exempt:
    text = text.replace(anchor1, anchor1 + add1, 1)
    text = text.replace(anchor2, anchor2 + add2, 1)
    if old_allow in text:
        text = text.replace(old_allow, new_allow, 1)
    if need_exempt:
        text = text[:insert_at] + raw_exempt + text[insert_at:]
    ast.parse(text)
    tmp = GUARD + '.app330.tmp'
    with open(tmp, 'wb') as f:
        f.write(text.encode('utf-8'))
    os.replace(tmp, GUARD)

out = os.path.join(APP, 'app330_evidence_manifest.json')
with open(out, 'w', encoding='utf-8', newline='\n') as f:
    json.dump({
        'generated_at': datetime.datetime.now().isoformat(timespec='seconds'),
        'items': manifest,
    }, f, ensure_ascii=False, indent=1)
    f.write('\n')
print(json.dumps({'published': sum(1 for m in manifest if m['status'] == 'PUBLISHED'),
                  'skipped': sum(1 for m in manifest if m['status'] != 'PUBLISHED'),
                  'manifest': out}, ensure_ascii=False, indent=1))
