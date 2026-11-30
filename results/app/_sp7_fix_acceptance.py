# -*- coding: utf-8 -*-
"""把已落盘的 sp7 acceptance 的 open_issues 改成闸门要求的 dict 格式。

只改 /open_issues 一个字段；其余字段结构 diff 必须为空。
verify 脚本已同步改成产出同样格式，故脚本与证据一致（无需重跑反证组）。
"""
import io
import json
import os
import shutil

P = 'C:/Users/Trekker-PTL/confucius4-openvino/results/app/specialmvp_sp7_acceptance.json'
BAK = P + '.bak_open_issues'
NEW_ISSUES = [
    {'id': 'NO_RUNTIME_SMOKE',
     'detail': 'No device-level inference, timing or end-to-end smoke; no MACHINE_LOCK.'},
    {'id': 'ACCEPTED_NOT_SIGNED',
     'detail': 'Static package-content acceptance only; ACCEPTED.json not signed.'},
]

shutil.copy2(P, BAK)
old_text = io.open(P, encoding='utf-8').read()
old = json.loads(old_text)
new = json.loads(old_text)
assert old['open_issues'] == ['NO_RUNTIME_SMOKE', 'ACCEPTED_NOT_SIGNED'], 'unexpected current value'
new['open_issues'] = NEW_ISSUES

# 真不变量：除 open_issues 外，所有其它字段逐字（结构）未变
a = dict(old); b = dict(new)
a.pop('open_issues'); b.pop('open_issues')
assert a == b, 'other fields changed'
assert new['pkg_content']['files'] and new['verdict'].startswith('PASS')

new_text = json.dumps(new, ensure_ascii=False, indent=2) + '\n'
tmp = P + '.tmp'
io.open(tmp, 'w', encoding='utf-8', newline='\n').write(new_text)
os.replace(tmp, P)
back = json.loads(io.open(P, encoding='utf-8').read())
assert back == new, 'read-back mismatch'
print({'verdict': 'PASS', 'changed_fields': ['open_issues'],
       'bytes': len(new_text.encode('utf-8')),
       'other_fields_identical': True, 'backup': os.path.basename(BAK)})
