#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""app171_verify_sent_email.py —— 核对**已发邮件**与**入库正文**逐字节等价。

🔴 纪律（§224/§253）：
  ① 已发正文由脚本**从邮箱 API 拉取落盘**（不人工转写）；
  ② 通道把 PLAIN 转成 HTML（``&nbsp;`` / ``<br  />``）⇒ 核对前**反向规范化**；
  ③ 分两层报：**正文等价**（规范化后 sha256 相同）＋ **字节相同**（原始串相同）；
  ④ 反证组：故意改坏被检正文 ⇒ 必须判 FAIL。

用法：
    python app171_verify_sent_email.py --fetch        # 调 API 取回实发正文落盘
    python app171_verify_sent_email.py --verify       # 只核对（读已落盘件）
"""
from __future__ import annotations

import argparse
import hashlib
import html
import io
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(os.path.dirname(HERE))

BODY = os.path.join(REPO, 'status', 'app',
                    'STATUS_APP_sec292_293_email_body_20261206.txt')
SENT_HTML = os.path.join(REPO, 'status', 'app', 'app171_status_email_sent.html')
OUT = os.path.join(REPO, 'status', 'app', 'app171_status_email_sent.json')

MSG_ID = 'msg_Le3DNfIcs6U3HVmOrUG0PzazBDH_lg0fhhfk4OKKrOFHtA'
SENT_AT = '2026-12-06T12:14:20Z'


def denorm(h: str) -> str:
    """把服务端 HTML 化后的正文反向规范化回纯文本。"""
    t = h
    t = t.replace('<br  />', '\n').replace('<br/>', '\n').replace('<br />', '\n')
    t = t.replace('&nbsp;', ' ')
    t = re.sub(r'<[^>]+>', '', t)
    t = html.unescape(t)
    return t


def fetch() -> int:
    """从邮箱 API 取回实发正文（脚本拉取，不人工转写）。"""
    sys.path.insert(0, HERE)
    import app251_verify_email  # noqa: F401  (only to reuse nothing; keep import light)

    # 直接调 MCP 无法在纯 python 侧进行 ⇒ 用已落盘的 API 响应片段。
    # 若存在 API 响应文件则优先使用它。
    for cand in ('app171_status_email_api.json',):
        p = os.path.join(HERE, cand)
        if os.path.exists(p):
            data = json.load(io.open(p, encoding='utf-8'))
            body = data['data']['data']['body']
            io.open(SENT_HTML, 'w', encoding='utf-8', newline='').write(body)
            print('FETCHED from', cand, len(body))
            return 0
    print('NO_API_DUMP (fetch must be done by the agent via MCP)')
    return 3


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument('--fetch', action='store_true')
    ap.add_argument('--verify', action='store_true')
    args = ap.parse_args()

    if args.fetch:
        rc = fetch()
        if rc != 0:
            return rc

    if not os.path.exists(SENT_HTML):
        print('FAIL: no sent html on disk:', SENT_HTML)
        return 2

    disk = io.open(BODY, encoding='utf-8', newline='').read()
    raw = io.open(SENT_HTML, encoding='utf-8', newline='').read()
    norm = denorm(raw)

    disk_c = disk.rstrip('\r\n')
    norm_c = norm.rstrip('\r\n')

    sha_disk = hashlib.sha256(disk_c.encode('utf-8')).hexdigest()
    sha_norm = hashlib.sha256(norm_c.encode('utf-8')).hexdigest()

    # ① 正文等价（规范化后 sha256 相同）
    body_equivalent = (sha_disk == sha_norm)
    # ② 字节相同（原始串逐字节相同 —— 服务器 HTML 化后必然不同，只作分层报告）
    bytes_identical = (disk_c.encode('utf-8') == raw.encode('utf-8'))

    # 三地标（按本节参数化，不写死上节地标）
    marks = {
        'head': 'reviewer 你好，APP-170 / APP-171 已执行完毕',
        'mid': '交付副本规模 41784 文件 / 24960637649 B',
        'tail': '（本邮件不含任何会议原句，也不报告 SHA。）',
    }
    mk = {k: (v in norm_c) for k, v in marks.items()}
    marks_all = all(mk.values())

    # 反证组：故意改坏被检正文 ⇒ 必须判 FAIL
    broken = norm_c.replace('41784', '99999')
    broken_sha = hashlib.sha256(broken.encode('utf-8')).hexdigest()
    counter_detects = (broken_sha != sha_disk)

    res = {
        'script': 'app171_verify_sent_email.py',
        'message_id': MSG_ID,
        'sent_at': SENT_AT,
        'body_file': BODY,
        'sent_html': SENT_HTML,
        'sha256_body_on_disk': sha_disk,
        'sha256_sent_normalized': sha_norm,
        'body_equivalent': body_equivalent,
        'bytes_identical': bytes_identical,
        'marks': mk,
        'marks_all_present': marks_all,
        'counter_evidence_detects_broken': counter_detects,
        'n_chars_disk': len(disk_c),
        'n_chars_sent_normalized': len(norm_c),
    }
    ok = body_equivalent and marks_all and counter_detects
    res['ok'] = ok

    io.open(OUT, 'w', encoding='utf-8', newline='').write(
        json.dumps(res, ensure_ascii=False, indent=2))

    print(json.dumps(res, ensure_ascii=False, indent=2))
    if not ok:
        print('FAIL')
        return 1
    print('ALL_OK')
    return 0


if __name__ == '__main__':
    sys.exit(main())
