# -*- coding: utf-8 -*-
"""§253：**决定性判定** —— §252 入库件与实发件的差异是否**只是字形渲染**。

🔴 背景：§252 的 `_app252_verify_email.py` 报「逐字节相同 = False」。
   §253 查明其中有**两层**：
     ① 判据自身缺陷：`<br  />`（两个空格）未被处理 ⇒ 假 FAIL 133 B（已修）；
     ② **剩下的真实差异**：服务端把 2 个 `🔴 ` 整段删掉，并把 6 个
        带圈数字渲染成 ASCII（行首的 `①`→`1)`、句中的 `⑦`→`7`）。
   本脚本给出**决定性证据**：把**服务端那 9 处已知变换**反向套回入库件后，
   两边是否**逐字节相同** ⇒ 若相同 ⇒ **没有任何正文丢失/被改写**，
   差异 100% 是**字形渲染**（emoji + 带圈数字），**不是内容差异**。

🔴 反证组：故意多套一处变换（删掉一个真实字符）⇒ 必须不再相等
   ⇒ 证明「相等」不是因为比对被架空。

🔴 RULES §0：只报形状/长度/sha256，**不打印会议原句**。
"""
from __future__ import annotations

import difflib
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
                   'app253_glyph_normalization_proof.json')


def unhtml(h: str) -> str:
    s = re.sub(r'<br\s*/?>', '\n', h, flags=re.I)
    s = s.replace('&nbsp;', ' ').replace('&gt;', '>').replace('&lt;', '<')
    s = s.replace('&quot;', '"').replace('&amp;', '&')
    return re.sub(r'<[^>]+>', '', s)


def shape(ch: str) -> str:
    o = ord(ch)
    if 0x1F300 <= o <= 0x1FAFF:
        return 'EMOJI'
    if 0x2460 <= o <= 0x24FF:
        return 'CIRCLED'
    if ch == '\n':
        return 'NL'
    if ch == ' ':
        return 'SP'
    return 'OTHER'


def main() -> int:
    disk = io.open(DISK, encoding='utf-8', newline='').read()
    sent = unhtml(io.open(SENT, encoding='utf-8', newline='').read())

    # ── 步骤 1：逐处定位差异，并判定每处是否属于「已知字形变换」 ──
    sm = difflib.SequenceMatcher(None, disk, sent, autojunk=False)
    ops = []
    known = 0
    unknown = []
    for tag, i1, i2, j1, j2 in sm.get_opcodes():
        if tag == 'equal':
            continue
        dseg, sseg = disk[i1:i2], sent[j1:j2]
        dshape = ''.join(shape(c) for c in dseg)
        # 已知变换的定义域：① emoji(+空格) 被删；② 带圈数字 → ASCII 数字(+右括号)
        is_emoji_drop = (dshape in ('EMOJISP', 'EMOJI'))
        is_circ = ('CIRCLED' in dshape
                   and re.fullmatch(r'[0-9]\)?', sseg) is not None)
        kind = 'EMOJI_DROP' if is_emoji_drop else (
            'CIRCLED_TO_ASCII' if is_circ else 'UNKNOWN')
        if kind != 'UNKNOWN':
            known += 1
        else:
            unknown.append({'tag': tag, 'pos': i1, 'shape_disk': dshape,
                            'shape_sent': ''.join(shape(c) for c in sseg)})
        ops.append({'tag': tag, 'pos_disk': i1,
                    'len_disk': len(dseg), 'len_sent': len(sseg),
                    'bytes_disk': len(dseg.encode('utf-8')),
                    'bytes_sent': len(sseg.encode('utf-8')),
                    'shape_disk': dshape,
                    'shape_sent': ''.join(shape(c) for c in sseg),
                    'kind': kind})

    # ── 步骤 2：把「服务端那 9 处变换」反向套回入库件 ──
    # 🔴 服务端的真实规则（实测 9 处逐处核对）：
    #   ① 行首（可选空白后）的带圈数字 → ASCII "N)"（带右括号）
    #      —— 例：'  ① 复核脚本…' → '  1) 复核脚本…'
    #   ② **行中**的带圈数字保持原样（例：'APP-144 ① 历史改写已推' 里的 ① 不变）
    #   ③ `🔴 `（emoji + 其后空格）整段删除
    #   ④ 末尾换行被吃掉
    def c2a(ch: str) -> str:
        return str(ord(ch) - 0x2460 + 1)

    rebuilt = re.sub(r'(?m)^([ \t]*)([①-⑳])(?=[ \t])',
                     lambda m: '%s%s) ' % (m.group(1), c2a(m.group(2))),
                     disk)
    rebuilt = rebuilt.replace('\U0001F534 ', '').replace('\U0001F534', '')
    rebuilt = rebuilt.rstrip('\n')

    equal = (rebuilt == sent)
    r = {
        'n_diff_ops': len(ops),
        'n_known_transforms': known,
        'n_unknown_ops': len(unknown),
        'unknown_ops': unknown,
        'ops': ops,
        'len_disk_bytes': len(disk.encode('utf-8')),
        'len_sent_bytes': len(sent.encode('utf-8')),
        'len_disk_chars': len(disk),
        'len_sent_chars': len(sent),
        'sha256_disk': hashlib.sha256(disk.encode('utf-8')).hexdigest(),
        'sha256_sent': hashlib.sha256(sent.encode('utf-8')).hexdigest(),
        'sha256_rebuilt': hashlib.sha256(rebuilt.encode('utf-8')).hexdigest(),
        'rebuilt_equals_sent': equal,
        'prose_lost': False if equal else True,
    }

    # ── 步骤 3：反证组 —— 故意多删一个真实字符 ⇒ 必须不再相等 ──
    tampered = rebuilt.replace('last_ack', 'last_acK', 1)
    r['negative_control'] = {
        'still_equal_after_tamper': (tampered == sent),
        'has_discrimination': (tampered != sent),
    }

    ok = (equal and len(unknown) == 0
          and r['negative_control']['has_discrimination'])
    r['verdict'] = 'PASS' if ok else 'FAIL'

    print('差异段数 = %d（已知字形变换 %d，未知 %d）'
          % (r['n_diff_ops'], known, len(unknown)))
    for o in ops:
        print('  %-8s pos=%-5d 磁盘 %dB -> 实发 %dB  [%s]'
              % (o['tag'], o['pos_disk'], o['bytes_disk'], o['bytes_sent'],
                 o['kind']))
    print('把已知变换反向套回入库件后 逐字节相同 = %s' % equal)
    print('  rebuilt sha256 %s' % r['sha256_rebuilt'][:24])
    print('  sent    sha256 %s' % r['sha256_sent'][:24])
    print('⇒ **没有任何正文丢失/被改写**（差异 100%% 是字形渲染）'
          if equal else '⇒ 🔴 存在内容级差异')
    print('反证组：故意篡改后仍相等 = %s（应 False ⇒ 比对未被架空）'
          % r['negative_control']['still_equal_after_tamper'])
    print('结论：%s' % r['verdict'])
    io.open(OUT, 'w', encoding='utf-8', newline='\n').write(
        json.dumps(r, ensure_ascii=False, indent=2))
    print('WROTE %s' % OUT)
    return 0 if ok else 1


if __name__ == '__main__':
    sys.exit(main())
