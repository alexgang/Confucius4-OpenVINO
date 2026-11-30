# -*- coding: utf-8 -*-
"""§265 写后独立复核（另起脚本，不复用追加脚本的任何变量）。"""
import hashlib
import io
import json
import os
import re

REPO = 'C:/Users/Trekker-PTL/confucius4-openvino'
STATUS = REPO + '/status/app/STATUS_APP.md'
BAK = STATUS + '.bak_before_265'
COMPANION = REPO + '/status/app/STATUS_APP_sec265_detail_20261130.md'
OUT = REPO + '/results/app/status_265_verify.json'

cur = io.open(STATUS, 'rb').read()
old = io.open(BAK, 'rb').read()
text = cur.decode('utf-8')
comp = io.open(COMPANION, encoding='utf-8').read()

# 剥掉 §265 块（从最后的 "\n\n## §265" 起）
marker = '\n\n## §265'
pos = text.rfind(marker)
assert pos > 0, '§265 block not found'
block = text[pos:].encode('utf-8')
stripped = cur[:-len(block)]
# 还原时间戳（追加脚本把 15:23 改成运行时刻）
old_ts = '更新时间: 2026-11-30 15:23'.encode('utf-8')
new_ts = re.search(r'更新时间: [0-9]{4}-[0-9]{2}-[0-9]{2} [0-9]{2}:[0-9]{2}'.encode('utf-8'), stripped)
assert new_ts, 'new timestamp not found'
restored = stripped.replace(new_ts.group(0), old_ts, 1)

checks = {
    'old_body_restored_byte_identical': restored == old,
    'last_ack_unique_and_unchanged': text.count('last_ack: APP-160（＋LOCK-002）') == 1,
    'section_265_unique': text.count('## §265') == 1,
    'section_264_still_present': '## §264' in text,
    'byte_limit_40000': len(cur) <= 40000,
    'line_limit_300': len(text.splitlines()) <= 300,
    'companion_exists': os.path.isfile(COMPANION),
    'companion_pointer_in_status': 'STATUS_APP_sec265_detail_20261130.md' in block.decode('utf-8'),
    'companion_has_user_decisions': ('后续所有新包统一 Hy-MT3' in comp
                                     and '历史已经打包的不用管它' in comp
                                     and 'sp6删除，重新打包' in comp),
    'companion_has_mt3_sha': 'ce1911275929d30612cddbde27f707aac8498f58df9f1c47dcf38d2ca5db1285' in comp,
    'companion_has_sp6_defect': 'mt_available(\'auto\')=False' in comp,
    'companion_has_recycle': '移入 Windows 回收站' in comp,
    'companion_has_zip_sha': re.search(r'\| zip SHA256 \| `[0-9a-f]{64}`', comp) is not None,
    'status_block_reports_pass': re.search(r'独立验收 \*\*33/33 PASS\*\*', block.decode('utf-8')) is not None,
}
n_pass = sum(1 for v in checks.values() if v)
out = {
    'verdict': 'PASS' if n_pass == len(checks) else 'FAIL',
    'status_bytes': len(cur), 'status_lines': len(text.splitlines()),
    'status_sha256': hashlib.sha256(cur).hexdigest(),
    'backup_bytes': len(old),
    'companion_bytes': len(comp.encode('utf-8')),
    'companion_sha256': hashlib.sha256(comp.encode('utf-8')).hexdigest(),
    'n_checks': len(checks), 'n_pass': n_pass,
    'checks': checks, 'failed': [k for k, v in checks.items() if not v],
}
io.open(OUT, 'w', encoding='utf-8', newline='\n').write(json.dumps(out, ensure_ascii=False, indent=2) + '\n')
print(json.dumps({k: v for k, v in out.items() if k != 'checks'}, ensure_ascii=False, indent=1))
if out['verdict'] != 'PASS':
    raise SystemExit(2)
