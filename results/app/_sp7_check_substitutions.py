# -*- coding: utf-8 -*-
"""sp7 构建前预检：所有精确替换字符串的命中次数，必须全部 == 预期。"""
import io, os, json

SP6 = 'C:/Users/Trekker-PTL/Confucius4_LiveCaption_SpecialMVP_v1.0-sp6'
MT3_SRC = 'C:/Users/Trekker-PTL/hy_bench/ov/mt3-int8sym-cw-q'
size = sum(os.path.getsize(os.path.join(MT3_SRC, f)) for f in os.listdir(MT3_SRC))
new_size_text = format(size, ',').replace(',', ' ') + ' B'

PAIRS = {
    'README_zh.md': [
        ('Special MVP 1.0-sp6', 'Special MVP 1.0-sp7', 1),
        ('Hy-MT2-1.8B', 'Hy-MT3-1.8B', 2),
        ('（Hy-MT2）', '（Hy-MT3）', 1),
        ('Hy-MT2 /', 'Hy-MT3 /', 1),
        ('mt2-int8sym-cw-q', 'mt3-int8sym-cw-q', 2),
        ('1 812 121 487 B', new_size_text, 1),
    ],
    'README_en.md': [
        ('1.0-sp6', '1.0-sp7', 1),
        ('Hy-MT2-1.8B', 'Hy-MT3-1.8B', 2),
        ('mt2-int8sym-cw-q', 'mt3-int8sym-cw-q', 2),
        ('1 812 121 487 B', new_size_text, 1),
    ],
    'README_perftest.txt': [
        ('Hy-MT2-1.8B', 'Hy-MT3-1.8B', 1),
        ('mt2-int8sym-cw-q', 'mt3-int8sym-cw-q', 4),
        ('1 812 121 487 B', new_size_text, 2),
    ],
    'THIRD_PARTY.md': [],
    'package_profile.json': [('Hy-MT2 INT8-CW', 'Hy-MT3 INT8-CW', 1)],
    'release.json': [('"version": "1.0-sp6"', '"version": "1.0-sp7"', 1)],
}

ok = True
for rel, pairs in PAIRS.items():
    t = io.open(os.path.join(SP6, rel), encoding='utf-8').read()
    for a, b, n in pairs:
        c = t.count(a)
        flag = 'PASS' if c == n else 'FAIL'
        if c != n:
            ok = False
        print('%-24s %-34s hit=%-2d expect=%-2d %s' % (rel, repr(a)[:34], c, n, flag))

print('MT3 12-file bytes =', size, '=>', new_size_text)
tp_old = ('- Hy-MT2-1.8B (tencent/Hy-MT2-1.8B, converted to OpenVINO IR, '
          'INT4_SYM per-channel quantization) — use is subject to the license '
          'of the model provider. Bundled in `models\\mt\\mt2-int4sym-cw-q\\` '
          '(~993 MB) and used for the optional real-time translation feature.')
tp = io.open(os.path.join(SP6, 'THIRD_PARTY.md'), encoding='utf-8').read()
c = tp.count(tp_old)
print('%-24s %-34s hit=%-2d expect=1 %s' % ('THIRD_PARTY.md', 'full-line replacement', c,
                                             'PASS' if c == 1 else 'FAIL'))
ok = ok and (c == 1)
print('--- THIRD_PARTY L69 ---')
for i, l in enumerate(io.open(os.path.join(SP6, 'THIRD_PARTY.md'), encoding='utf-8').read().splitlines(), 1):
    if 'mt2' in l.lower() or 'MT2' in l:
        print(i, l)
print('--- README_perftest MT2 lines ---')
for i, l in enumerate(io.open(os.path.join(SP6, 'README_perftest.txt'), encoding='utf-8').read().splitlines(), 1):
    if 'mt2' in l.lower():
        print(i, l)
print('ALL =', 'PASS' if ok else 'FAIL')
