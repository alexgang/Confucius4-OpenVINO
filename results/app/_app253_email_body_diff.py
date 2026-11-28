# -*- coding: utf-8 -*-
"""§253：**逐字符刻画 §252 入库件与实发件的差异**（不臆造，只报形状）。

🔴 目的：判定「实发件 ＝ 入库件」到底差在哪 ⇒ 区分
   ① 邮件内容真的被改坏（实质差异） vs
   ② 服务端渲染差异（emoji / 带圈数字被替换，实质内容未变）。
   🔴 RULES §0：**只报字符形状与位置，不打印会议原句**。
"""
from __future__ import annotations

import difflib
import io
import json
import os
import re
import sys

REPO = r'C:\Users\Trekker-PTL\confucius4-openvino'
LOCAL = os.path.join(REPO, 'results', 'app', '_app252_email_body.txt')
SENT_HTML = r'C:\Temp\app252_sent_body.html'
OUT_JSON = os.path.join(REPO, 'results', 'app',
                        'app253_email_body_diff.json')


def unhtml(h: str) -> str:
    s = re.sub(r'<br\s*/?>', '\n', h, flags=re.I)
    s = s.replace('&nbsp;', ' ').replace('&gt;', '>').replace('&lt;', '<')
    s = s.replace('&quot;', '"').replace('&amp;', '&')
    return re.sub(r'<[^>]+>', '', s)


def shape(ch: str) -> str:
    """把字符归成形状标签（不打印原字符本身）。"""
    o = ord(ch)
    if 0x1F300 <= o <= 0x1FAFF:
        return 'EMOJI'
    if 0x2460 <= o <= 0x24FF:
        return 'CIRCLED_DIGIT'
    if 0xFF00 <= o <= 0xFFEF:
        return 'FULLWIDTH'
    if ch == '\n':
        return 'NL'
    if ch == ' ':
        return 'SP'
    return 'OTHER'


def main() -> int:
    disk = io.open(LOCAL, encoding='utf-8', newline='').read()
    sent = unhtml(io.open(SENT_HTML, encoding='utf-8', newline='').read())

    sm = difflib.SequenceMatcher(None, disk, sent, autojunk=False)
    ops = []
    for tag, i1, i2, j1, j2 in sm.get_opcodes():
        if tag == 'equal':
            continue
        dseg = disk[i1:i2]
        sseg = sent[j1:j2]
        ops.append({
            'tag': tag,
            'pos_disk': i1,
            'len_disk': len(dseg),
            'len_sent': len(sseg),
            'bytes_disk': len(dseg.encode('utf-8')),
            'bytes_sent': len(sseg.encode('utf-8')),
            'shape_disk': ''.join(shape(c) for c in dseg[:40]),
            'shape_sent': ''.join(shape(c) for c in sseg[:40]),
            'ctx_before_sha8': __import__('hashlib').sha256(
                disk[max(0, i1 - 40):i1].encode('utf-8')).hexdigest()[:8],
        })

    # 实质内容比对：把 emoji 与带圈数字**都归一化掉**后再比
    def canon(t: str) -> str:
        t = re.sub(r'[\U0001F300-\U0001FAFF]', '', t)
        t = re.sub(r'[\u2460-\u24FF]', '', t)
        t = re.sub(r'[ \t]+', ' ', t)
        t = re.sub(r'\n+', '\n', t)
        return t.strip()

    cd, cs = canon(disk), canon(sent)
    r = {
        'len_disk_chars': len(disk),
        'len_sent_chars': len(sent),
        'len_disk_bytes': len(disk.encode('utf-8')),
        'len_sent_bytes': len(sent.encode('utf-8')),
        'n_ops': len(ops),
        'ops': ops,
        'canon_identical': cd == cs,
        'canon_len_disk': len(cd),
        'canon_len_sent': len(cs),
        'canon_sha256_disk': __import__('hashlib').sha256(
            cd.encode('utf-8')).hexdigest(),
        'canon_sha256_sent': __import__('hashlib').sha256(
            cs.encode('utf-8')).hexdigest(),
        'emoji_disk': disk.count('\U0001F534'),
        'emoji_sent': sent.count('\U0001F534'),
        'circled_disk': sum(disk.count(c) for c in
                            '\u2460\u2461\u2462\u2463\u2464\u2465'),
        'circled_sent': sum(sent.count(c) for c in
                            '\u2460\u2461\u2462\u2463\u2464\u2465'),
    }
    print('字符数 disk=%d sent=%d ｜ 字节 disk=%d sent=%d'
          % (r['len_disk_chars'], r['len_sent_chars'],
             r['len_disk_bytes'], r['len_sent_bytes']))
    print('差异段数 = %d' % r['n_ops'])
    for o in ops:
        print('  %-8s pos=%-5d 磁盘 %d 字符/%d B（%s） -> 实发 %d 字符/%d B（%s）'
              % (o['tag'], o['pos_disk'], o['len_disk'], o['bytes_disk'],
                 o['shape_disk'][:26], o['len_sent'], o['bytes_sent'],
                 o['shape_sent'][:26]))
    print('归一化（去 emoji 与带圈数字）后逐字节相同 = %s'
          % r['canon_identical'])
    print('  canon 长度 disk=%d sent=%d' % (r['canon_len_disk'],
                                            r['canon_len_sent']))
    io.open(OUT_JSON, 'w', encoding='utf-8', newline='\n').write(
        json.dumps(r, ensure_ascii=False, indent=2))
    print('WROTE %s' % OUT_JSON)
    return 0


if __name__ == '__main__':
    sys.exit(main())
