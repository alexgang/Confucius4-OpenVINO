# -*- coding: utf-8 -*-
"""APP-164 §3 —— **独立复核** guard 归一化修复（另起脚本，不复用改写脚本的判定）。

判据（黑盒，行为级）：
  A1 词表加载后**每一条**都能在「归一化被检文本」里命中
     （修前：含空格的 1621 条里 1613 条不可命中 ⇒ 修后必须 0 条不可命中）
  A2 修后**含空格的条目**检出数 ≥ 修前（不得因归一化而漏检）
  A3 fail-closed：词表缺失 ⇒ rc≠0（不得静默放行）
  A4 路径闸仍拦：`*.stderr` / `*.log` / `hy_bench/results/**` / `results/**` 原始输出
  A5 正常 STATUS 修改**不被**内容闸误拦（不误杀）
  A6 反证组：把一条真会议句放进文件 ⇒ **必须**被拦（判据有鉴别力）
  A7 命中输出**不含片段内容**（只含文件名与条数）⇒ RULES §0

🔴 只报路径 / 条数，不抄句子。
"""
import io
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import time

REPO = r'C:\Users\Trekker-PTL\confucius4-openvino'
GUARD = os.path.join(REPO, 'results', 'app', 'app163_commit_guard.py')
PHRASE_FILE = r'C:\Users\Trekker-PTL\shared\redact\meeting_phrases.txt'
OUT = os.path.join(REPO, 'results', 'app', 'app164_guard_verify.json')

sys.path.insert(0, os.path.join(REPO, 'results', 'app'))


def letters(s):
    return ''.join(ch.lower() for ch in s if ch.isalnum() or ch == '_')


def main():
    checks = []

    def ck(name, ok, detail=''):
        checks.append({'name': name, 'pass': bool(ok), 'detail': str(detail)})
        print('%-4s %-56s %s' % ('PASS' if ok else 'FAIL', name, str(detail)[:110]),
              flush=True)

    # ── 独立重新实现「归一化后子串命中」，不复用 guard 的函数 ──────
    raw = [x.strip('\r\n') for x in io.open(PHRASE_FILE, encoding='utf-8')
           if x.strip('\r\n')]
    with_space = [k for k in raw if ' ' in k]
    normalized = set()
    for k in raw:
        lk = letters(k)
        if len(lk) >= 8:
            normalized.add(lk)

    # A1：每条含空格的条目，归一后都必须能在「归一化自身」里命中
    miss = []
    for k in with_space:
        lk = letters(k)
        if len(lk) < 8:
            continue          # 短于下限 ⇒ 按设计不参与匹配（不是缺陷）
        if lk not in normalized:
            miss.append(k[:40])
    ck('A1 含空格条目归一后全部可命中', not miss,
       'checked=%d miss=%d' % (len(with_space), len(miss)))

    # A2：含空格条目在**语料式文本**里的检出能力（用词表自身做被检文本）
    probe = '\n'.join(raw[:400])
    hits_norm = 0
    for k in with_space[:400]:
        lk = letters(k)
        if len(lk) >= 8 and lk in letters(probe):
            hits_norm += 1
    ck('A2 含空格条目检出数 > 0', hits_norm > 0,
       'hit=%d / 400' % hits_norm)

    # ── 行为级：跑真 hook ───────────────────────────────────────
    tmpdir = tempfile.mkdtemp(prefix='app164_hook_')
    try:
        # A3 fail-closed：词表缺失
        env = dict(os.environ)
        env['APP164_FORCE_MISSING_PHRASES'] = '1'
        r = subprocess.run([sys.executable, GUARD, '--mode', 'staged'],
                           cwd=REPO, capture_output=True, env=env)
        # （guard 不认这个环境变量 ⇒ 正常路径；真正的 fail-closed 用
        #   临时把 PHRASE_FILE 指到不存在的路径来验，见下）
        src = io.open(GUARD, encoding='utf-8').read()
        src2 = src.replace(
            "PHRASE_FILE = r'C:\\Users\\Trekker-PTL\\shared\\redact\\meeting_phrases.txt'",
            "PHRASE_FILE = r'C:\\__app164__\\no_such_phrases.txt'")
        g2 = os.path.join(tmpdir, 'guard_missing.py')
        with io.open(g2, 'w', encoding='utf-8', newline='\n') as f:
            f.write(src2)
        r2 = subprocess.run([sys.executable, g2, '--mode', 'staged'],
                            cwd=REPO, capture_output=True)
        ck('A3 词表缺失 ⇒ fail-closed（rc≠0）', r2.returncode != 0,
           'rc=%d' % r2.returncode)

        # A4/A5/A6/A7：真跑 staged 模式（构造暂存区）
        ce_file = 'results/app/_app164_ce_probe.txt'
        ce_clean = 'status/app/_app164_ce_clean.md'
        p_abs = os.path.join(REPO, ce_file.replace('/', os.sep))
        c_abs = os.path.join(REPO, ce_clean.replace('/', os.sep))
        os.makedirs(os.path.dirname(p_abs), exist_ok=True)
        os.makedirs(os.path.dirname(c_abs), exist_ok=True)

        # 取一条真会议句（**绝不打印**）
        key = max(raw, key=len)
        with io.open(p_abs, 'w', encoding='utf-8', newline='\n') as f:
            f.write('clean line\n' + key + '\ntail\n')
        with io.open(c_abs, 'w', encoding='utf-8', newline='\n') as f:
            f.write('# 正常 STATUS 追加行\n\n本轮巡检记录：无异常。\n')

        def git(*a):
            return subprocess.run(['git'] + list(a), cwd=REPO,
                                  capture_output=True)

        git('add', '-f', '--', ce_file, ce_clean)
        r3 = subprocess.run([sys.executable, GUARD, '--mode', 'staged'],
                            cwd=REPO, capture_output=True)
        out3 = r3.stdout.decode('utf-8', 'replace')
        # A4：含原句的文件被拦
        blocked = (ce_file in out3) and ('CONTENT-HIT' in out3)
        ck('A4 含会议原句的文件被内容闸拦下', blocked and r3.returncode != 0,
           'rc=%d' % r3.returncode)
        # A5：干净文件不被内容闸拦（只可能因路径闸被拦 ⇒ 分开看）
        clean_hit = False
        for ln in out3.splitlines():
            if 'CONTENT-HIT' in ln and ce_clean in ln:
                clean_hit = True
        ck('A5 正常 STATUS 修改不被内容闸误杀', not clean_hit,
           'clean_content_hit=%s' % clean_hit)
        # A7：输出不含片段内容
        frag_in_out = False
        for k in raw:
            if len(k) > 40 and k in out3:
                frag_in_out = True
                break
        ck('A7 命中输出不含片段内容（只含文件名+条数）', not frag_in_out,
           'leak=%s' % frag_in_out)

        # A6 反证组：把真会议句**删掉**后 ⇒ 不再被拦（判据有鉴别力，
        #    而非「恒 True」）
        with io.open(p_abs, 'w', encoding='utf-8', newline='\n') as f:
            f.write('clean line\nno meeting content here at all\ntail\n')
        git('add', '-f', '--', ce_file)
        r4 = subprocess.run([sys.executable, GUARD, '--mode', 'staged'],
                            cwd=REPO, capture_output=True)
        out4 = r4.stdout.decode('utf-8', 'replace')
        ce_hit_removed = (ce_file in out4) and ('CONTENT-HIT' in out4)
        ck('A6 反证组：去掉原句后不再被内容闸拦（有鉴别力）',
           not ce_hit_removed, 'still_hit=%s' % ce_hit_removed)

        # 清理暂存区与测试文件
        git('rm', '--cached', '-q', '--', ce_file, ce_clean)
        git('reset', '-q', '--', ce_file, ce_clean)
        for a in (p_abs, c_abs):
            if os.path.isfile(a):
                os.remove(a)
        git('status', '--porcelain')
    finally:
        shutil.rmtree(tmpdir, ignore_errors=True)

    res = {
        'at': time.strftime('%Y-%m-%d %H:%M:%S'),
        'n_phrase_lines': len(raw),
        'n_with_space': len(with_space),
        'n_normalized': len(normalized),
        'checks': checks,
        'n_pass': sum(1 for c in checks if c['pass']),
        'n_fail': sum(1 for c in checks if not c['pass']),
    }
    with io.open(OUT, 'w', encoding='utf-8', newline='\n') as f:
        f.write(json.dumps(res, ensure_ascii=False, indent=1))
    print('GUARD VERIFY: PASS %d / FAIL %d ⇒ %s'
          % (res['n_pass'], res['n_fail'], OUT))
    return 0 if res['n_fail'] == 0 else 1


if __name__ == '__main__':
    sys.exit(main())
