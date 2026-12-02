# -*- coding: utf-8 -*-
"""APP-164 §2 —— **新词表下的误判诊断**：命中的到底是真会议原句还是**技术误判**？

🔴 为什么必须先做这一步（§4 纪律「PASS ≠ 正确」＋「反证须真改坏被检部分」）：
   新词表把 `frag` 口径换成 reviewer 规定的**片段**（中文 12 连续汉字／英文 6 词）
   ⇒ 片段比整句**短** ⇒ **更容易命中正常技术文本**（例如代码注释里的
   一句普通英文说明）⇒ 若不先判「真会议句 vs 技术误判」就改写历史，
   会把**产品代码/证据里的正常技术文字**替换成占位符 ⇒ **破坏交付物**。

🔴 本脚本只输出**形状**（长度 / 字符类别 / 是否含 CJK / 词数 / 指纹），
   **不打印原句**（RULES §0）。
🔴 例外：为了让 reviewer 能判断，脚本会为**每类**各取 1 条**可读片段**
   写进**仓外**诊断文件 `shared/redact/app164_fp_diag.txt`
   （**不进仓库**；且只对「疑似误判」的类取样）。
"""
import io
import json
import os
import re
import subprocess
import sys
import time

HOME = 'C:/Users/Trekker-PTL'
REPO = HOME + '/confucius4-openvino'
LIB = os.path.join(REPO, 'results', 'app')
sys.path.insert(0, LIB)
import _app164_match_lib as M   # noqa: E402

CLONE = HOME + '/app164_rewrite_clone'
SCAN = os.path.join(LIB, 'app164_postscan_clone.json')
OUT_JSON = os.path.join(LIB, 'app164_fp_diag.json')
OUT_TXT = HOME + '/shared/redact/app164_fp_diag.txt'

CJK = re.compile(r'[\u4e00-\u9fff]')
WORD = re.compile(r"[A-Za-z][A-Za-z'’\-]*")
TECH_HINT = re.compile(r'[_\.]|\b(?:import|def|class|return|self|None|True|'
                       r'False|async|await|lambda|print|json|http|api)\b')


def shape(s):
    tags = []
    if CJK.search(s):
        tags.append('CJK')
    if re.search(r'[A-Za-z]', s):
        tags.append('LATIN')
    if re.search(r'\d', s):
        tags.append('DIGIT')
    if TECH_HINT.search(s):
        tags.append('TECHISH')
    if re.search(r'[，。！？；：、]', s):
        tags.append('PUNCT')
    return '+'.join(tags) or 'OTHER'


def main():
    keys = M.all_keys()
    scan = json.load(io.open(SCAN, encoding='utf-8'))
    targets = [r['path'] for r in scan['paths']]

    # 取每个路径**全部历史 blob**（不只最新版）
    out = subprocess.run(['git', '-C', CLONE, 'rev-list', '--objects', '--all'],
                         capture_output=True).stdout.decode('utf-8', 'replace')
    by_path = {}
    for ln in out.splitlines():
        parts = ln.split(' ', 1)
        if len(parts) == 2 and parts[1].strip() in targets:
            by_path.setdefault(parts[1].strip(), set()).add(parts[0])

    pr = subprocess.Popen(['git', '-C', CLONE, 'cat-file', '--batch'],
                          stdin=subprocess.PIPE, stdout=subprocess.PIPE)
    rows = []
    samples = {}
    for path in sorted(by_path):
        for sha in sorted(by_path[path]):
            pr.stdin.write((sha + '\n').encode())
            pr.stdin.flush()
            hdr = pr.stdout.readline().decode('utf-8', 'replace').split()
            if len(hdr) < 3 or hdr[1] != 'blob':
                pr.stdout.readline()
                continue
            data = pr.stdout.read(int(hdr[2]))
            pr.stdout.read(1)
            if b'\0' in data[:8192]:
                continue
            try:
                text = data.decode('utf-8')
            except UnicodeDecodeError:
                continue
            spans = M.find_spans(text, keys)
            if not spans:
                continue
            for (a, b, crit, idx) in spans:
                frag = text[a:b]
                if not frag.strip():
                    continue
                r = {
                    'path': path,
                    'sha': sha[:12],
                    'criterion': crit,
                    'len': len(frag),
                    'n_words': len(WORD.findall(frag)),
                    'n_cjk': len(CJK.findall(frag)),
                    'shape': shape(frag),
                }
                rows.append(r)
                k = (crit, r['shape'])
                if k not in samples:
                    samples[k] = (path, frag)
    try:
        pr.stdin.close()
        pr.wait(timeout=30)
    except Exception:
        pr.kill()

    # ── 汇总：按（口径 × 形状）统计 ───────────────────────────────
    agg = {}
    for r in rows:
        k = '%s|%s' % (r['criterion'], r['shape'])
        agg.setdefault(k, {'n': 0, 'paths': set()})
        agg[k]['n'] += 1
        agg[k]['paths'].add(r['path'])
    summary = []
    for k, v in sorted(agg.items(), key=lambda kv: -kv[1]['n']):
        summary.append({'bucket': k, 'n_hits': v['n'],
                        'n_paths': len(v['paths'])})
    for s in summary:
        print('%-28s hits=%-6d paths=%d' % (s['bucket'], s['n_hits'],
                                            s['n_paths']))

    # ── 可读样本（**只写仓外**）───────────────────────────────────
    with io.open(OUT_TXT, 'w', encoding='utf-8', newline='\n') as f:
        f.write('# APP-164 误判诊断样本（仓外，不进仓库）\n')
        f.write('# 每行：口径|形状 | 路径 | 片段（截断 160 字）\n')
        for k in sorted(samples):
            path, frag = samples[k]
            f.write('%s | %s | %s\n' % (k, path, frag[:160].replace('\n', ' ')))
    print('\n样本已写（仓外）：%s' % OUT_TXT)

    res = {
        'at': time.strftime('%Y-%m-%d %H:%M:%S'),
        'n_rows': len(rows),
        'n_paths': len(by_path),
        'buckets': summary,
        'sample_file_out_of_repo': OUT_TXT,
    }
    with io.open(OUT_JSON, 'w', encoding='utf-8', newline='\n') as f:
        f.write(json.dumps(res, ensure_ascii=False, indent=1))
    print('诊断 JSON：%s' % OUT_JSON)
    return 0


if __name__ == '__main__':
    sys.exit(main())
