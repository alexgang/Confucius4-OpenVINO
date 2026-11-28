"""APP-158 §252：查清「逐行无标点口径仍残留」的那几个文件里，**为什么没被替换**。

🔴 只报：命中的编号、长度、CJK 与否、边界邻居的码位、形状 —— **不打印原句**。
"""
import io
import json
import os
import re
import subprocess
import sys

LIB_DIR = r'C:\Users\Trekker-PTL\confucius4-openvino\results\app'
if LIB_DIR not in sys.path:
    sys.path.insert(0, LIB_DIR)
import app158_desen_lib as L

CLONE = r'C:\Users\Trekker-PTL\app158_rewrite_clone'
IDXJSON = os.path.join(LIB_DIR, 'app158_idxmap.json')


def shape(m):
    return ''.join('x' if (ch.isalnum() or ch == '_') else ch for ch in m)


def run(cmd, cwd=None):
    r = subprocess.run(cmd, cwd=cwd, capture_output=True, text=True,
                       encoding='utf-8', errors='replace')
    return r.returncode, (r.stdout or ''), (r.stderr or '')


def main():
    idx = json.load(io.open(IDXJSON, encoding='utf-8'))
    L._init()
    # 编号 → 无标点形态
    lk2i = {}
    for k, i in idx.items():
        lk2i.setdefault(L._letters_only(k), i)

    files = [
        'results/app/app458_app100_device/gpu_control_asr_npu.txt',
        'results/app/app121_asr_app_3mat_GPU0.json',
        'results/app/app312_rc5_out/gpu/acceptance.json',
        'results/app/app249_desen_scan_full.json',
    ]
    for rel in files:
        rc, out, err = run(['git', 'show', 'main:' + rel], cwd=CLONE)
        if rc != 0:
            print('读不到 %s' % rel)
            continue
        text = out
        print('\n=== %s（%d B）===' % (rel, len(text)))
        shown = 0
        for ln_no, line in enumerate(text.splitlines(), 1):
            lt = ''.join(ch.lower() for ch in line if ch.isalnum() or ch == '_')
            if len(lt) < 10:
                continue
            hit = None
            for lk, i in L._LETTER_ORDERED:
                if lk in lt:
                    hit = (lk, i)
                    break
            if not hit:
                continue
            lk, i = hit
            # 在原文行里定位
            j = lt.find(lk)
            # 找出对应的原文区间（按字母数字位置）
            pos = -1
            cnt = -1
            for p, ch in enumerate(line):
                if ch.isalnum() or ch == '_':
                    cnt += 1
                    if cnt == j:
                        pos = p
                        break
            if pos < 0:
                continue
            cjk = any('一' <= ch <= '鿿' for ch in lk)
            before = line[pos - 1] if pos > 0 else ''
            after = line[pos + 1] if pos + 1 < len(line) else ''
            print('  第 %d 行：命中编号 idx=%d  无标点长度=%d  含CJK=%s'
                  % (ln_no, i, len(lk), cjk))
            print('     命中处原文「形状」：%s' % shape(line[max(0, pos - 8):pos + 30]))
            print('     前邻码位=%s(%s)  后邻码位=%s(%s)'
                  % (repr(before), hex(ord(before)) if before else '-',
                     repr(after), hex(ord(after)) if after else '-'))
            # 库自己的词边界判定
            b_ok = (pos == 0) or not L._is_word_char(before)
            a_ok = (pos + 1 >= len(line)) or not L._is_word_char(line[pos + 1])
            print('     库边界判定：前=%s 后=%s ⇒ 应替换=%s'
                  % (b_ok, a_ok, b_ok and a_ok))
            shown += 1
            if shown >= 2:
                break


if __name__ == '__main__':
    main()
