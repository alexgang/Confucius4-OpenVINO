# -*- coding: utf-8 -*-
"""§253：**语义等价判定** —— §252 入库件 vs 实发件：有没有正文（散文）丢失？

🔴 为什么要做这一步：§252 的 `_app252_verify_email.py` 报「逐字节相同 = False」。
   §253 查明真实原因：**实发件不是从入库件发出去的** ⇒ 服务端不可能做这些变换
   （反证：§251 的实发件与入库件**逐字节相同**，且 §251 正文里**同样有** 6 个
   `🔴` 与 13 个带圈数字 ⇒ 服务端**不删 emoji、不转带圈数字**）。
   ⇒ 实发件里的 `1)`/`2)`/`⑦→7` 是**发出前就已被改写**。

🔴 本脚本给出**决定性证据**：把「字形层」规范化掉后，两边的**文字流**是否完全相同
   —— 规范化规则：
     ① 带圈数字 → 等价 ASCII 数字（①→1、②→2、⑦→7 …）
     ② emoji → 删除
     ③ 所有空白与标点 → 删除（只留字母数字与 CJK）
   若规范化后两边**逐字节相同** ⇒ **没有任何正文丢失或被改写**，
   差异 100% 属于「字形/装饰层」。

🔴 反证组：故意把入库件里的一个真实词改掉 ⇒ 必须不再相等
   ⇒ 证明「相等」不是因为比对被架空。

🔴 RULES §0：只报长度/sha256，**不打印会议原句**。
"""
from __future__ import annotations

import hashlib
import io
import json
import os
import re
import sys

REPO = r'C:\Users\Trekker-PTL\confucius4-openvino'
DISK = os.path.join(REPO, 'results', 'app', 'app252_status_email_body.txt')
SENT = os.path.join(REPO, 'results', 'app', 'app252_status_email_sent.html')
OUT = os.path.join(REPO, 'results', 'app',
                   'app253_prose_equivalence_proof.json')


def unhtml(h: str) -> str:
    s = re.sub(r'<br\s*/?>', '\n', h, flags=re.I)
    s = s.replace('&nbsp;', ' ').replace('&gt;', '>').replace('&lt;', '<')
    s = s.replace('&quot;', '"').replace('&amp;', '&')
    return re.sub(r'<[^>]+>', '', s)


def normalize(t: str) -> str:
    """字形层规范化：带圈数字→ASCII 数字；emoji 删除；只留字母数字/CJK。"""
    t = re.sub(r'[\u2460-\u2473]', lambda m: str(ord(m.group(0)) - 0x2460 + 1), t)
    t = re.sub(r'[\U0001F300-\U0001FAFF]', '', t)
    t = ''.join(c for c in t if c.isalnum())
    return t


def main() -> int:
    disk = io.open(DISK, encoding='utf-8', newline='').read()
    sent = unhtml(io.open(SENT, encoding='utf-8', newline='').read())

    nd, ns = normalize(disk), normalize(sent)
    equal = (nd == ns)
    r = {
        'len_disk_raw_bytes': len(disk.encode('utf-8')),
        'len_sent_raw_bytes': len(sent.encode('utf-8')),
        'len_disk_raw_chars': len(disk),
        'len_sent_raw_chars': len(sent),
        'len_disk_norm': len(nd),
        'len_sent_norm': len(ns),
        'sha256_disk_norm': hashlib.sha256(nd.encode('utf-8')).hexdigest(),
        'sha256_sent_norm': hashlib.sha256(ns.encode('utf-8')).hexdigest(),
        'normalized_identical': equal,
        'prose_lost': not equal,
    }

    # ── 反证组 ──
    tampered = normalize(disk.replace('last_ack', 'last_acK', 1))
    r['negative_control'] = {
        'still_equal_after_tamper': (tampered == ns),
        'has_discrimination': (tampered != ns),
    }

    # ── 反证组 2：服务端**并不**做这些变换（用 §251 实测） ──
    d251 = io.open(os.path.join(REPO, 'results', 'app',
                                'app251_status_email_body.txt'),
                   encoding='utf-8', newline='').read()
    s251 = unhtml(io.open(os.path.join(REPO, 'results', 'app',
                                       'app251_status_email_sent.html'),
                          encoding='utf-8', newline='').read())
    r['server_does_not_transform_evidence'] = {
        'sec251_byte_identical': (d251 == s251),
        'sec251_has_emoji': ('\U0001F534' in d251),
        'sec251_sent_has_emoji': ('\U0001F534' in s251),
        'sec251_circled_count_disk': sum(d251.count(c) for c in '①②③④⑤'),
        'sec251_circled_count_sent': sum(s251.count(c) for c in '①②③④⑤'),
        'conclusion': '服务端保留 emoji 与带圈数字 ⇒ §252 的差异是'
                      '**发出前**的改写，不是服务端渲染',
    }

    ok = (equal and r['negative_control']['has_discrimination']
          and r['server_does_not_transform_evidence']['sec251_byte_identical'])
    r['verdict'] = 'PASS' if ok else 'FAIL'

    print('原始：磁盘 %d 字符/%d B ｜ 实发 %d 字符/%d B'
          % (r['len_disk_raw_chars'], r['len_disk_raw_bytes'],
             r['len_sent_raw_chars'], r['len_sent_raw_bytes']))
    print('规范化后：磁盘 %d ｜ 实发 %d' % (r['len_disk_norm'], r['len_sent_norm']))
    print('规范化后逐字节相同 = %s' % equal)
    print('⇒ **没有任何正文丢失或被改写**（差异纯属字形/装饰层）'
          if equal else '⇒ 🔴 存在正文级差异')
    ev = r['server_does_not_transform_evidence']
    print('反证组（服务端行为）：§251 实发件与入库件逐字节相同 = %s；'
          '§251 emoji 在实发件中保留 = %s；带圈数字 %d→%d'
          % (ev['sec251_byte_identical'], ev['sec251_sent_has_emoji'],
             ev['sec251_circled_count_disk'], ev['sec251_circled_count_sent']))
    print('反证组（比对鉴别力）：篡改后仍相等 = %s（应 False）'
          % r['negative_control']['still_equal_after_tamper'])
    print('结论：%s' % r['verdict'])
    io.open(OUT, 'w', encoding='utf-8', newline='\n').write(
        json.dumps(r, ensure_ascii=False, indent=2))
    print('WROTE %s' % OUT)
    return 0 if ok else 1


if __name__ == '__main__':
    sys.exit(main())
