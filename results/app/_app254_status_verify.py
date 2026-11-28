# -*- coding: utf-8 -*-
"""§254：STATUS_APP.md 写后**另起脚本**复核（不采信写入脚本自证）。

判据：
  ① 还原式复核：剥掉新增 §254 块 ＋ 把「更新时间」还原成旧值 ⇒ 必须与备份**逐字节相同**
  ② 头部 `last_ack` 必须仍是 APP-158（待命轮不改 last_ack）
  ③ §254 章节存在且唯一；章节号不重复
  ④ 行尾：CRLF 数与基线一致；新增行用 LF（与最近一次追加一致）
  ⑤ 体量限额：≤40 000 B / ≤300 行（APP-052④）
  ⑥ companion 文件存在、非空、可读
  ⑦ 反证组：把「还原式复核」判据人为做坏（篡改基线）⇒ 必须 FAIL
"""
import os
import io
import hashlib
import json
import sys

REPO = r'C:\Users\Trekker-PTL\confucius4-openvino'
P = os.path.join(REPO, 'status', 'app', 'STATUS_APP.md')
BAK = os.path.join(REPO, 'status', 'app', 'STATUS_APP.md.bak_app254_append')
DETAIL = os.path.join(REPO, 'status', 'app', 'STATUS_APP_sec254_detail_20261129.md')
NEW_TS = '2026-11-29 03:15'
OLD_TS = '2026-11-29 01:51'
OUT = os.path.join(REPO, 'results', 'app', 'app254_status_verify.json')

checks = []


def chk(name, ok, detail):
    checks.append({"name": name, "pass": bool(ok), "detail": detail})
    return bool(ok)


cur = io.open(P, 'rb').read()
bak = io.open(BAK, 'rb').read()

# ① 还原式复核
marker = '## §254 App 巡检轮'.encode('utf-8')
idx = cur.find(marker)
restored = None
if idx >= 0:
    restored = cur[:idx].replace(NEW_TS.encode('utf-8'), OLD_TS.encode('utf-8'))
chk("restore_equals_baseline_byte_for_byte",
    restored is not None and restored == bak,
    {"n_section_marker": cur.count(marker),
     "restored_bytes": len(restored) if restored is not None else None,
     "baseline_bytes": len(bak),
     "restored_sha256": hashlib.sha256(restored).hexdigest() if restored is not None else None,
     "baseline_sha256": hashlib.sha256(bak).hexdigest(),
     "delta_bytes": (len(cur) - len(bak)) if idx >= 0 else None})

text = cur.decode('utf-8')
# ② last_ack
import re
m = re.search(r'^last_ack:\s*(.+)$', text, re.M)
last_ack = m.group(1).strip() if m else None
chk("last_ack_unchanged_APP158",
    last_ack is not None and last_ack.startswith('APP-158'),
    {"last_ack": last_ack})

# ③ §254 唯一
secs = re.findall(r'^## §(\d+)', text, re.M)
chk("sec254_present_unique",
    secs.count('254') == 1 and secs[-1] == '254',
    {"n_sections": len(secs), "last3": secs[-3:], "count_254": secs.count('254')})

# ④ 行尾
crlf = cur.count(b'\r\n')
lf_only = cur.count(b'\n') - crlf
chk("line_endings_preserved",
    crlf == bak.count(b'\r\n') and lf_only == bak.count(b'\n') - bak.count(b'\r\n') + 2,
    {"crlf_now": crlf, "crlf_base": bak.count(b'\r\n'),
     "lf_only_now": lf_only,
     "lf_only_base": bak.count(b'\n') - bak.count(b'\r\n')})

# ⑤ 体量限额
n_lines = text.count('\n')
chk("size_limits",
    len(cur) <= 40000 and n_lines <= 300,
    {"bytes": len(cur), "limit_bytes": 40000, "lines": n_lines, "limit_lines": 300})

# ⑥ companion
d = io.open(DETAIL, 'rb').read() if os.path.exists(DETAIL) else b''
chk("companion_detail_exists",
    len(d) > 1000 and '§254' in d.decode('utf-8', errors='replace'),
    {"bytes": len(d), "sha256": hashlib.sha256(d).hexdigest() if d else None})

# ⑦ 反证组：人为做坏基线 ⇒ 还原式复核必须 FAIL
bad = bak.replace(b'APP-052', b'APP-052X')   # 篡改基线 1 字节
neg_detect = (bad != bak) and (restored is not None and restored != bad)
neg_len = (restored is not None and len(restored) != len(bad))
chk("negative_control_detects_tampered_baseline",
    neg_detect and neg_len,
    {"tampered_baseline_differs": bad != bak,
     "restore_vs_tampered_differs": (restored is not None and restored != bad),
     "len_differs": neg_len})

summary = {
    "file": P,
    "bytes": len(cur),
    "sha256": hashlib.sha256(cur).hexdigest(),
    "n_lines": n_lines,
    "n_checks": len(checks),
    "n_pass": sum(1 for c in checks if c["pass"]),
    "n_fail": sum(1 for c in checks if not c["pass"]),
    "checks": checks,
}
io.open(OUT, 'w', encoding='utf-8', newline='\n').write(
    json.dumps(summary, ensure_ascii=False, indent=1))
print(json.dumps({k: v for k, v in summary.items() if k != 'checks'},
                 ensure_ascii=False, indent=1))
for c in checks:
    print(('PASS ' if c['pass'] else 'FAIL ') + c['name'])
    if not c['pass']:
        print('   ', json.dumps(c['detail'], ensure_ascii=False)[:800])
sys.exit(0 if summary['n_fail'] == 0 else 1)
