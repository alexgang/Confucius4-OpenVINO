# -*- coding: utf-8 -*-
"""APP-164 —— 抽样核对：命中项是**真会议原句**还是**技术误判**。

🔴 为什么要抽样：§4 纪律「PASS ≠ 正确」＋「反证须真改坏被检部分」。
   若命中项大多是技术标识符（假阳性）⇒ 对这些文件做 `invert-paths`
   就是**无谓破坏** ⇒ 策略要改。

🔴 RULES §0：不打印原句 ⇒ 只打印 **长度 / 字符类别 / 是否含 CJK / 是否含
   数字 / 是否像技术标识符**，不打印文本本身。
"""
import io
import json
import os
import re
import subprocess
import sys

REPO = r'C:\Users\Trekker-PTL\confucius4-openvino'
LIB = os.path.join(REPO, 'results', 'app')
sys.path.insert(0, LIB)
import _app164_match_lib as M   # noqa: E402

CLONE = r'C:\Users\Trekker-PTL\app164_rewrite_clone'
CJK = re.compile(r'[\u4e00-\u9fff]')


def profile(s):
    """给一段命中文本打「形状标签」（不泄露内容）。"""
    tags = []
    if CJK.search(s):
        tags.append('CJK')
    if re.search(r'[A-Za-z]', s):
        tags.append('LATIN')
    if re.search(r'\d', s):
        tags.append('DIGIT')
    if re.search(r'[_\.]', s):
        tags.append('IDENT')
    if re.search(r'[，。！？；：、]', s):
        tags.append('PUNCT')
    return '+'.join(tags) or 'OTHER'


def main():
    keys = M.all_keys()
    targets = json.load(io.open(os.path.join(LIB, 'app164_scrub_paths.json'),
                                encoding='utf-8'))
    out = subprocess.run(['git', '-C', CLONE, 'rev-list', '--objects', '--all'],
                         capture_output=True).stdout.decode('utf-8', 'replace')
    by_path = {}
    for ln in out.splitlines():
        parts = ln.split(' ', 1)
        if len(parts) == 2 and parts[1].strip() in targets:
            by_path.setdefault(parts[1].strip(), set()).add(parts[0])

    # 取每个路径的**最新一个** blob（HEAD 版本）
    summary = {}
    for path in sorted(by_path):
        shas = sorted(by_path[path])
        sha = shas[-1]
        data = subprocess.run(['git', '-C', CLONE, 'cat-file', 'blob', sha],
                              capture_output=True).stdout
        try:
            text = data.decode('utf-8')
        except UnicodeDecodeError:
            continue
        n, tot = M.count_hits_text(text, path, keys)
        if not n:
            continue
        # 取每条命中的「形状」
        scope = text.split('\n')
        shapes = {}
        for line in scope:
            for a, b, crit, idx in M.find_spans(line, keys):
                frag = line[a:b]
                sp = profile(frag)
                shapes[sp] = shapes.get(sp, 0) + 1
        summary[path] = {'n_hit': n, 'by_criterion': tot, 'shapes': shapes}

    # 汇总：技术误判嫌疑（IDENT/DIGIT 且无 CJK 且无 PUNCT）
    tech_like = 0
    total = 0
    for path, d in summary.items():
        for sp, c in d['shapes'].items():
            total += c
            if ('CJK' not in sp) and ('IDENT' in sp or 'DIGIT' in sp):
                tech_like += c
    res = {'n_paths_with_hits': len(summary), 'total_hits_sampled': total,
           'tech_like_hits': tech_like,
           'tech_like_ratio': round(tech_like / total, 4) if total else 0,
           'by_path': summary}
    with io.open(os.path.join(LIB, 'app164_hit_shape_probe.json'), 'w',
                 encoding='utf-8', newline='\n') as f:
        f.write(json.dumps(res, ensure_ascii=False, indent=1))
    print('路径 %d 个；抽样命中 %d 条；形状像技术标识符的 %d 条（%.1f%%）'
          % (len(summary), total, tech_like,
             100.0 * tech_like / total if total else 0))
    # 逐路径打印形状分布（前 25）
    for path, d in sorted(summary.items(),
                          key=lambda kv: -kv[1]['n_hit'])[:25]:
        sh = ' '.join('%s=%d' % (k, v) for k, v in
                      sorted(d['shapes'].items(), key=lambda kv: -kv[1]))
        print('  %-62s n=%-4d %s' % (path.split('/')[-1], d['n_hit'], sh))
    return 0


if __name__ == '__main__':
    sys.exit(main())
