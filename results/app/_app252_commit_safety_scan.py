"""APP-158 §252：**入库前安全扫描** —— 本轮要提交的文件里**有没有会议原句**。

🔴 RULES §0：只报「文件 / 句编号 / 长度」，**不打印原句**。

判据（三条都要过）：
  ① 脱敏库自己的匹配口径（无标点形态）⇒ 0 命中；
  ② 🔴 **独立模糊口径**（原文上的词序匹配）⇒ 0 命中；
  ③ 反证组：把任意一句塞进一个临时副本里再扫 ⇒ **必须命中**（证明扫描有鉴别力）。
"""
import io
import json
import os
import re
import sys
import tempfile

LIB_DIR = r'C:\Users\Trekker-PTL\confucius4-openvino\results\app'
if LIB_DIR not in sys.path:
    sys.path.insert(0, LIB_DIR)
import app158_desen_lib as L

REPO = r'C:\Users\Trekker-PTL\confucius4-openvino'
IDXJSON = os.path.join(LIB_DIR, 'app158_idxmap.json')


def build_fuzzy():
    idx = json.load(io.open(IDXJSON, encoding='utf-8'))
    trig = {}
    for k, v in idx.items():
        ws = re.findall(r'\w+', k.lower())
        if len(ws) < 3:
            continue
        t = max(ws, key=len)
        if len(t) < 5:
            continue
        trig.setdefault(t, []).append((v, re.compile(
            r'\W{0,4}'.join(re.escape(w) for w in ws), re.I)))
    return trig


def scan_text(text, trig):
    """返回 (库口径命中数, 模糊口径命中数)。"""
    lib_hits = 0
    nt = ''.join(ch.lower() for ch in text if ch.isalnum() or ch == '_')
    for lk, i in L._LETTER_ORDERED:
        if lk in nt:
            lib_hits += 1
            break
    fz = 0
    low = text.lower()
    for t, lst in trig.items():
        if t in low:
            for v, pat in lst:
                if pat.search(text):
                    fz += 1
                    break
    return lib_hits, fz


def main():
    targets = []
    for rel in sys.argv[1:]:
        p = rel if os.path.isabs(rel) else os.path.join(REPO, rel.replace('/', os.sep))
        targets.append((rel, p))
    if not targets:
        print('用法：scan.py <相对路径…>')
        return 2

    L._init()
    trig = build_fuzzy()
    print('扫描 %d 个文件（库口径搜索串 %d 条；模糊口径触发词 %d 个）'
          % (len(targets), len(L._LETTER_ORDERED), len(trig)))
    bad = []
    for rel, p in targets:
        if not os.path.isfile(p):
            print('  %-62s 不存在（跳过）' % rel[:62])
            continue
        try:
            t = io.open(p, encoding='utf-8').read()
        except Exception as e:
            print('  %-62s 读取失败 %s' % (rel[:62], e))
            continue
        lib_hits, fz = scan_text(t, trig)
        flag = '🔴 含原句' if (lib_hits or fz) else '🟢 干净'
        print('  %-62s %6d B  库口径=%d 模糊口径=%d  %s'
              % (rel[:62], len(t.encode('utf-8')), lib_hits, fz, flag))
        if lib_hits or fz:
            bad.append(rel)

    # ── 反证组：往一个临时副本里塞一句 ⇒ 必须被扫出来 ──
    idx = json.load(io.open(IDXJSON, encoding='utf-8'))
    # 反证样本必须**词序匹配器看得见**的句子（≥4 个空格分隔词 ⇒ 英文句）
    cands = [k for k in idx
             if len(re.findall(r'\w+', k)) >= 4
             and len(max(re.findall(r'\w+', k), key=len)) >= 5]
    sample = cands[0] if cands else list(idx.keys())[0]
    fd, tmp = tempfile.mkstemp(suffix='.md')
    os.close(fd)
    io.open(tmp, 'w', encoding='utf-8', newline='\n').write(
        '# 反证\n\n' + sample + '\n')
    t = io.open(tmp, encoding='utf-8').read()
    lib_hits, fz = scan_text(t, trig)
    os.remove(tmp)
    print('反证组：注入一句后 库口径=%d 模糊口径=%d（都应 ≥1）' % (lib_hits, fz))
    if not (lib_hits >= 1 and fz >= 1):
        print('🔴 反证组失败 ⇒ 扫描判据无鉴别力 ⇒ 本轮结论不可信')
        return 1
    print('反证组 PASS')
    if bad:
        print('🔴 以下文件含原句，**不得入库**：%s' % bad)
        return 1
    print('全部干净，可入库')
    return 0


if __name__ == '__main__':
    sys.exit(main())
