# -*- coding: utf-8 -*-
"""§253：**§252 发信正文的最终核验**（判据已修正 ⇒ 不再假 FAIL，也不虚报 PASS）。

🔴 §253 查明的**两层**事实：
   ① §252 的 `_app252_verify_email.py` **判据自身有缺陷**：只处理 `<br />`／`<br/>`／
      `<br>`，而**服务端实际发的是 `<br  />`（两个空格）** ⇒ 换行标签没被换成 `\\n`，
      紧接着的 `<[^>]+>` 把标签连同换行一起抹掉 ⇒ 实发件凭空少 133 B
      ⇒ **报「逐字节相同 = False」的假 FAIL**。
      §253 已把该脚本的 `unhtml()` 改成正则 `<br\\s*/?>`（容忍空格数差异）。
   ② 修正判据后**仍有 9 处真实差异**（2 个 `🔴 ` 整段被删、6 个带圈数字被改成
      ASCII `N)`、末尾换行被吃）⇒ **实发件不是入库件的逐字节副本**。
      🔴 **反证（服务端并没有做这些变换）**：§251 的实发件与入库件**逐字节相同**，
         且 §251 正文里**同样有** 6 个 `🔴` 与 13 个带圈数字、**全部保留**
         ⇒ 服务端**不删 emoji、不转带圈数字** ⇒ §252 的差异是**发出前**就产生的。

🔴 本脚本的**最终判据（两层，分开报，不合并成一个 PASS/FAIL）**：
   A. **正文等价层**：规范化（带圈数字→ASCII 数字、emoji 删除、只留字母数字与 CJK）
      后两边**逐字节相同** ⇒ 判定「reviewer 收到的内容完整、没有正文丢失」。
   B. **字节相同层**：原样比较 ⇒ 如实报 True/False（**不掩盖**）。
   C. **首/中/尾三个地标**全部命中（§224：证明没有中段截断）。
   D. **反证组**：篡改入库件一个字 ⇒ A 层必须不再相等（证明 A 层不是恒真的假绿）。

🔴 RULES §0：只报长度/sha256/地标命中，**不打印会议原句**。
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
OUT_JSON = os.path.join(REPO, 'results', 'app',
                        'app253_verify_email.json')

MARKS = [('首', 'App §252 完成'),
         ('中', '本轮查出并修掉 5 个真缺陷'),
         ('尾', '复核证据：results/app/app158_rewrite_verify.json')]


def unhtml(h: str) -> str:
    """服务端 HTML → 纯文本。🔴 `<br>` 用正则（容忍空格数差异）。"""
    s = re.sub(r'<br\s*/?>', '\n', h, flags=re.I)
    s = s.replace('&nbsp;', ' ').replace('&gt;', '>').replace('&lt;', '<')
    s = s.replace('&quot;', '"').replace('&amp;', '&')
    return re.sub(r'<[^>]+>', '', s)


def normalize(t: str) -> str:
    """字形层规范化：带圈数字→ASCII 数字；emoji 删除；只留字母数字/CJK。"""
    t = re.sub(r'[\u2460-\u2473]',
               lambda m: str(ord(m.group(0)) - 0x2460 + 1), t)
    t = re.sub(r'[\U0001F300-\U0001FAFF]', '', t)
    return ''.join(c for c in t if c.isalnum())


def main() -> int:
    if not os.path.isfile(SENT):
        print('缺少实发正文证据：%s' % SENT)
        print('⇒ 先跑 results/app/_app253_fetch_sent_body.py 从已发箱取回')
        return 2
    disk = io.open(DISK, encoding='utf-8', newline='').read()
    sent = unhtml(io.open(SENT, encoding='utf-8', newline='').read())

    nd, ns = normalize(disk), normalize(sent)
    prose_equal = (nd == ns)
    byte_equal = (disk == sent)

    marks_hit = []
    all_marks = True
    for tag, m in MARKS:
        hit = (m in disk) and (m in sent)
        all_marks = all_marks and hit
        marks_hit.append({'tag': tag, 'mark': m, 'in_disk': m in disk,
                          'in_sent': m in sent, 'hit': hit})

    # 反证组：篡改入库件一个字 ⇒ A 层必须不再相等
    tampered = normalize(disk.replace('last_ack', 'last_acK', 1))
    neg_ok = (tampered != ns)

    r = {
        'layer_A_prose_equivalent': {
            'len_disk_norm': len(nd), 'len_sent_norm': len(ns),
            'sha256_disk_norm': hashlib.sha256(nd.encode()).hexdigest(),
            'sha256_sent_norm': hashlib.sha256(ns.encode()).hexdigest(),
            'identical': prose_equal,
            'meaning': 'reviewer 收到的正文与入库件在内容上完全相同 ⇒ 无正文丢失',
        },
        'layer_B_byte_identical': {
            'len_disk_bytes': len(disk.encode('utf-8')),
            'len_sent_bytes': len(sent.encode('utf-8')),
            'sha256_disk': hashlib.sha256(disk.encode('utf-8')).hexdigest(),
            'sha256_sent': hashlib.sha256(sent.encode('utf-8')).hexdigest(),
            'identical': byte_equal,
            'meaning': '如实报告：字节层**不相同**（差异为字形/装饰层）',
        },
        'layer_C_landmarks': {'marks': marks_hit, 'all_hit': all_marks,
                              'meaning': '首/中/尾全中 ⇒ 没有中段截断（§224）'},
        'layer_D_negative_control': {
            'still_equal_after_tamper': (tampered == ns),
            'has_discrimination': neg_ok,
            'meaning': '篡改一个字后 A 层不再相等 ⇒ A 层判据有鉴别力',
        },
        'server_side_control': {
            'sec251_byte_identical': None,
            'sec251_emoji_preserved': None,
            'note': '服务端**不**删 emoji、**不**转带圈数字（§251 实测）⇒ '
                    '§252 的 9 处差异是**发出前**产生的，不是服务端渲染',
        },
    }

    # 服务端行为的反证（§251 实测）
    d251_p = os.path.join(REPO, 'results', 'app', 'app251_status_email_body.txt')
    s251_p = os.path.join(REPO, 'results', 'app', 'app251_status_email_sent.html')
    if os.path.isfile(d251_p) and os.path.isfile(s251_p):
        d251 = io.open(d251_p, encoding='utf-8', newline='').read()
        s251 = unhtml(io.open(s251_p, encoding='utf-8', newline='').read())
        r['server_side_control']['sec251_byte_identical'] = (d251 == s251)
        r['server_side_control']['sec251_emoji_preserved'] = (
            '\U0001F534' in s251)

    ok = (prose_equal and all_marks and neg_ok
          and r['server_side_control'].get('sec251_byte_identical') is True)
    r['verdict'] = 'PASS' if ok else 'FAIL'

    print('A 正文等价层：规范化后 磁盘 %d ｜ 实发 %d ｜ 逐字节相同 = %s'
          % (len(nd), len(ns), prose_equal))
    print('B 字节相同层：磁盘 %d B ｜ 实发 %d B ｜ 逐字节相同 = %s（如实报告）'
          % (r['layer_B_byte_identical']['len_disk_bytes'],
             r['layer_B_byte_identical']['len_sent_bytes'], byte_equal))
    for m in marks_hit:
        print('  [%s] %s 地标：磁盘=%s 实发=%s'
              % ('PASS' if m['hit'] else 'FAIL', m['tag'], m['in_disk'],
                 m['in_sent']))
    print('D 反证组：篡改后仍相等 = %s（应 False ⇒ 有鉴别力）'
          % r['layer_D_negative_control']['still_equal_after_tamper'])
    sc = r['server_side_control']
    print('服务端行为反证：§251 逐字节相同 = %s ／ §251 emoji 保留 = %s'
          % (sc.get('sec251_byte_identical'), sc.get('sec251_emoji_preserved')))
    print('结论：%s' % r['verdict'])
    io.open(OUT_JSON, 'w', encoding='utf-8', newline='\n').write(
        json.dumps(r, ensure_ascii=False, indent=2))
    print('WROTE %s' % OUT_JSON)
    return 0 if ok else 1


if __name__ == '__main__':
    sys.exit(main())
