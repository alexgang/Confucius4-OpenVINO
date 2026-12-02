# -*- coding: utf-8 -*-
"""APP-167: byte-exact typo fix in the freshly appended §272 (2 substitutions)."""
import io
import os
import shutil

ROOT = r'C:\Users\Trekker-PTL\confucius4-openvino'
STATUS = os.path.join(ROOT, 'status', 'app', 'STATUS_APP.md')
BODY = os.path.join(ROOT, 'results', 'app', 'app167_status_email_body.txt')
REQ = os.path.join(ROOT, 'results', 'app', 'app167_status_mailreq.json')

PAIRS = [
    ('results/app/test_app165_finalize.json', 'results/app/app165_finalize_test.json'),
    ('ready=Nones', 'ready=None'),
]


def fix(p):
    raw = open(p, 'rb').read()
    bak = p + '.app167_typos.bak'
    if not os.path.exists(bak):
        shutil.copy2(p, bak)
    data = raw
    for old, new in PAIRS:
        ob, nb = old.encode('utf-8'), new.encode('utf-8')
        n = data.count(ob)
        assert n >= 1, (p, old, n)
        data = data.replace(ob, nb)
    tmp = p + '.app167_typos.tmp'
    with io.open(tmp, 'wb') as f:
        f.write(data)
    os.replace(tmp, p)
    assert open(p, 'rb').read() == data
    print('FIXED', os.path.basename(p), len(raw), '->', len(data))


fix(STATUS)
fix(BODY)

# keep the mail request JSON in sync with the corrected body
import json
body = io.open(BODY, encoding='utf-8').read()
req = json.loads(io.open(REQ, encoding='utf-8').read())
req['body'] = body
with io.open(REQ, 'w', encoding='utf-8', newline='\n') as f:
    f.write(json.dumps(req, ensure_ascii=False, indent=2))
assert '<' not in body and '>' not in body and '\ufffd' not in body
print('MAILREQ_SYNCED', len(body.encode('utf-8')))
