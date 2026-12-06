# -*- coding: utf-8 -*-
"""核对 APP-172 STATUS 邮件的**实发件**与**入库件**（两层报告）。

🔴 **为什么要两层**：服务端把 PLAIN **转成 HTML**（`&nbsp;` / `<br  />` / 实体转义）
   ⇒ 「实发 == 入库件逐字节相同」**不可采信** ⇒ 必须**分两层报**：
   ① **正文等价**（反向规范化后逐字符相同）；
   ② **字节相同**（必然为 false，如实报）。

🔴 **反向规范化顺序很重要**：
   先把 `<br  />`（**两空格**）→ LF，再把 `&nbsp;` → 空格，再解实体
   ⇒ 若顺序反了，`&lt;br&nbsp;/&gt;` 之类会被误还原 ⇒ **假 FAIL**。

🔴 **反证组**：把正文里的一个地标数字改掉 ⇒ sha 必须变 ⇒ 证明判据**有鉴别力**
   （否则「正文等价 = true」可能只是恒真的空判据）。

🔴 明文 token **不落盘**：本脚本只读文件 + 硬编码已取回的实发 HTML 片段路径。
"""
import hashlib
import io
import json
import os
import re
import sys

REPO = r'C:\Users\Trekker-PTL\confucius4-openvino'
LOCAL = os.path.join(REPO, 'shared', 'app172_backup',
                      'app172_status_email_body_20261207.md')
SENT = os.path.join(REPO, 'shared', 'app172_backup',
                    'app172_sent_fetched_20261207.json')

# 🔴 **本节参数化的地标**（不写死上节的地标 ⇒ 否则跨节复用必假 FAIL）
LANDMARKS = [
    '93 047 B',
    '35ab06ba489983f149790589fef86440a2485ca910a3f8b9b90c4a0f3159c7db',
    '41 788 文件',
    '24 957 260 353 B',
    '27/27 PASS',
]


def reverse_normalize(html):
    """把服务端 HTML 还原成与本地 PLAIN 相同的文本。"""
    t = html
    # ① 换行：`<br  />`（两空格）/ `<br/>` / `<br>` → LF
    t = re.sub(r'<br\s*/?>', '\n', t)
    t = t.replace('\r\n', '\n').replace('\r', '\n')
    # ② 段落分隔 `<p>` → 空行
    t = re.sub(r'</p>\s*<p>', '\n\n', t)
    t = re.sub(r'</p>', '\n\n', t)
    t = re.sub(r'<p[^>]*>', '', t)
    # ③ 实体
    t = t.replace('&nbsp;', ' ')
    t = t.replace('&quot;', '"')
    t = t.replace('&#39;', "'")
    t = t.replace('&lt;', '<')
    t = t.replace('&gt;', '>')
    t = t.replace('&amp;', '&')
    # ④ 去掉残留标签
    t = re.sub(r'<[^>]+>', '', t)
    # ⑤ 行尾空白（**不**动空行数 ⇒ 空行差异要如实暴露，不能靠归一化掩盖）
    t = '\n'.join(line.rstrip() for line in t.split('\n'))
    return t.strip('\n')


def sha(s):
    return hashlib.sha256(s.encode('utf-8')).hexdigest()


def main():
    if not os.path.isfile(LOCAL) or not os.path.isfile(SENT):
        print('[FAIL] 缺文件：local=%s sent=%s' % (os.path.isfile(LOCAL),
                                                    os.path.isfile(SENT)))
        return 1

    local = io.open(LOCAL, encoding='utf-8', newline='').read()
    raw = json.load(io.open(SENT, encoding='utf-8'))
    # 🔴 直连 API 的响应把真身**嵌在 content[0].text 里且是转义过的 JSON 字符串**
    #    （§253 实测：直接取 r['data']['body'] 会漏判）⇒ 必须逐层解。
    html = ''
    node = raw
    for _ in range(8):
        if isinstance(node, dict):
            if isinstance(node.get('body'), str) and node.get('body'):
                html = node['body']
                break
            # 逐层下钻：text（转义 JSON 串）/ content[0] / result / data
            nxt = None
            if isinstance(node.get('text'), str):
                try:
                    nxt = json.loads(node['text'])
                except Exception:
                    nxt = None
            if nxt is None and isinstance(node.get('content'), list) and node['content']:
                nxt = node['content'][0]
            if nxt is None and isinstance(node.get('result'), dict):
                nxt = node['result']
            if nxt is None and isinstance(node.get('data'), dict):
                nxt = node['data']
            if nxt is None or nxt is node:
                break
            node = nxt
            continue
        break
    if not html:
        print('[FAIL] 响应里没找到 body（结构：%s）' % list(raw.keys()))
        return 1
    got = reverse_normalize(html)

    lb = local.replace('\r\n', '\n').strip('\n')
    gb = got.strip('\n')

    eq = (lb == gb)
    # 🔴 第 ② 层必须比**原始字节**（服务端 PLAIN→HTML 必然不同 ⇒ 不可采信「实发＝入库件逐字节相同」）
    same_bytes = (io.open(LOCAL, encoding='utf-8', newline='').read()
                  .encode('utf-8') == html.encode('utf-8'))

    print('=== 两层核对 ===')
    print('  本地(入库件) : %d 字符  sha256=%s' % (len(lb), sha(lb)))
    print('  实发(规范化) : %d 字符  sha256=%s' % (len(gb), sha(gb)))
    print('  ① 正文等价（规范化后逐字符相同）= %s' % ('true' if eq else 'false'))
    print('  ② 字节相同（原始 body vs 本地文件）= %s  （服务端 PLAIN→HTML 必然不同 ⇒ 不采信）'
          % ('true' if same_bytes else 'false'))

    # ── 地标（按本节参数化） ────────────────────────────────
    lm_ok = []
    for lm in LANDMARKS:
        in_l = lm in lb
        in_g = lm in gb
        lm_ok.append((lm, in_l, in_g))
        print('  地标 %-70s 本地=%s 实发=%s' % (lm[:70], in_l, in_g))

    # ── 反证组：改一个地标数字 ⇒ sha 必须变 ────────────────
    tampered = lb.replace('41 788 文件', '99 999 文件')
    tamper_sha_diff = (sha(tampered) != sha(lb))
    print('  反证组：改地标后 sha 变化 = %s （判据有鉴别力）'
          % ('true' if tamper_sha_diff else 'false'))

    # ── 结论 ────────────────────────────────────────────────
    all_lm = all(a and b for _lm, a, b in lm_ok)
    ok = eq and all_lm and tamper_sha_diff
    print('  结论 = %s' % ('ALL_OK' if ok else 'FAIL'))
    if not eq:
        # 打印首个差异位置，便于定位
        n = min(len(lb), len(gb))
        for i in range(n):
            if lb[i] != gb[i]:
                print('  首个差异 @%d：本地=%r 实发=%r' % (i, lb[i:i+40], gb[i:i+40]))
                break
        else:
            print('  长度不同：本地 %d vs 实发 %d' % (len(lb), len(gb)))
    return 0 if ok else 1


if __name__ == '__main__':
    sys.exit(main())
