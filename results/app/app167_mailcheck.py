# -*- coding: utf-8 -*-
"""APP-167: STATUS mail readback check (normalization + reverse controls)."""
import hashlib
import io
import json
import os

AP = r'C:\Users\Trekker-PTL\confucius4-openvino\results\app'
local = io.open(os.path.join(AP, 'app167_status_email_body_compact.txt'),
                encoding='utf-8').read()
ret = io.open(os.path.join(AP, 'app167_mail_readback.html'),
              encoding='utf-8').read()
norm = ret.replace('&nbsp;', ' ').replace('<br  />', '\n')
if norm.endswith('\n') and local.endswith('\n'):
    pass
equiv = norm.rstrip('\n') == local.rstrip('\n')
byte_identical = ret.encode('utf-8') == local.encode('utf-8')

land = {
    'head': 'APP-167 执行回执（2026-12-02 15:05，last_ack APP-167）',
    'mid': 'CLI TTS 就绪 287.7 s 到 14.9 s',
    'tail': '未打包、未签 ACCEPTED、未改旧包',
}
counts = ['600 s', '300 s', '190.6s', '120s', '17 句', '21/21', '13/13',
          '287.7', '14.9', '291.9', '6.0', '341.8', '17.6']
found = {k: (v in norm) for k, v in land.items()}
found_counts = {k: (k in norm) for k in counts}

# reverse controls: alter one computed value in the RETURNED text
rev = [('287.7', '287.8'), ('291.9', '292.9'), ('21/21', '22/22')]
rev_ok = []
for old, new in rev:
    mutated = norm.replace(old, new, 1)
    rev_ok.append({'changed': old + '->' + new,
                   'detected': mutated != local})

doc = {
    'suite': 'APP-167 STATUS mail readback',
    'msg_id': 'msg_fSWw5iTe7mfFF2a-ouZq9TNaE1FpYbgYYUIGkQOezV_gAg',
    'body_sha256_disk': hashlib.sha256(local.encode('utf-8')).hexdigest(),
    'body_len_bytes': len(local.encode('utf-8')),
    'body_format_returned': 'HTML',
    'normalization': 'nbsp->space; <br  />->newline (two spaces)',
    'body_equivalent': equiv,
    'byte_identical': byte_identical,
    'byte_identical_reason': '服务端按 HTML 存储：空格→&nbsp;、换行→<br  />（两空格）',
    'landmarks': found,
    'key_counts': found_counts,
    'counterevidence': rev_ok,
    'pass': (equiv and not byte_identical and all(found.values())
             and all(found_counts.values())
             and all(x['detected'] for x in rev_ok)),
}
out = os.path.join(AP, 'app167_mail_readback.json')
with io.open(out, 'w', encoding='utf-8', newline='\n') as f:
    f.write(json.dumps(doc, ensure_ascii=False, indent=2))
print(json.dumps({'equiv': equiv, 'byte_identical': byte_identical,
                  'pass': doc['pass'], 'landmarks': found,
                  'counts_all': all(found_counts.values())},
                 ensure_ascii=False))
