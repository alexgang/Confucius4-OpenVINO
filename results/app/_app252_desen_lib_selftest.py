"""APP-158 §2：脱敏库**自检**（含反证组）。

🔴 RULES §0：测试串**从编号表里现取**，脚本里**不写任何会议原句**。

判据：
  ① 搜索集（无标点形态）覆盖全部编号句；编号冲突 = 0；
  ② **双空格形态**能搜到（v1 的漏项：编号表里是「空格+逗号+空格」被归一化成两空格）；
  ③ **单空格形态**能搜到；
  ④ **标点变体形态**能搜到（原文用连接号 –，编号表里是被删掉的逗号 ⇒
     v4 的漏项；这几种形态**任何单一归一化都无法同时覆盖**）；
  ⑤ `scrub_text()` 真替换（占位符出现 ⇒ 原句消失）；
  ⑥ **反证组**：把该句从表里去掉 ⇒ 同一段文本**不再**被替换（判据有鉴别力）；
  ⑦ **词边界安全性**：把整句**塞进一个更长的词**里 ⇒ **不得**被替换（防误伤）；
  ⑧ `scrub_commit()` 能改 `commit.message`（提交信息这条通道真的通）。
"""
import io
import json
import os
import re
import sys

LIB_DIR = r'C:\Users\Trekker-PTL\confucius4-openvino\results\app'
if LIB_DIR not in sys.path:
    sys.path.insert(0, LIB_DIR)
import app158_desen_lib as L

IDXJSON = os.path.join(LIB_DIR, 'app158_idxmap.json')


def main():
    fails = []
    raw_map = json.load(io.open(IDXJSON, encoding='utf-8'))
    keys = list(raw_map.keys())

    L._init()
    print('① 无标点搜索集 = %d 条（原表 %d）；编号冲突 = %s'
          % (len(L._LETTER_ORDERED), len(keys), L._INDEX_CONFLICTS))
    if L._INDEX_CONFLICTS and L._INDEX_CONFLICTS[0]:
        fails.append('① 编号冲突 %d' % L._INDEX_CONFLICTS[0])
    # 覆盖判据按「无标点形态」算：同一形态的多个编号只保留一个
    # （实测 idx 275/276 是**同一句话**被编了两次 ⇒ 只留一个即可）
    covered_lk = set(lk for lk, i in L._LETTER_ORDERED)
    missing = []
    for k, v in raw_map.items():
        if L._letters_only(k) not in covered_lk:
            missing.append(v)
    print('   未被搜索集覆盖的编号 = %d（应 0；同一形态的重复编号可只留一个）'
          % len(missing))
    if missing:
        fails.append('① %d 个编号未被覆盖' % len(missing))

    dbl = [k for k in keys if '  ' in k]
    if not dbl:
        fails.append('找不到带双空格的样本（判据失效）')
        return 1
    k0 = dbl[0]

    forms = [
        ('单空格', '会议原文示例：' + k0 + '。'),
        ('双空格', '会议原文示例：' + k0.replace('  ', ' , ', 1) + '。'),
        ('标点变体', '会议原文示例：' + k0.replace('  ', ' – ', 1) + '。'),
        ('撇号变体', '会议原文示例：' + k0.replace('’', "'") + '。'),
    ]
    print('②③④ 各种形态的替换情况：')
    for tag, line in forms:
        new, n = L.scrub_text(line)
        ok = (n >= 1 and '[会议句 idx ' in new)
        print('   %-10s 替换次数=%d 占位符=%s ⇒ %s'
              % (tag, n, '[会议句 idx ' in new, 'OK' if ok else 'FAIL'))
        if not ok:
            fails.append('②③④ %s形态没被替换' % tag)

    new, n = L.scrub_text(forms[0][1])
    print('⑤ 替换后含占位符=%s；原句仍在=%s'
          % ('[会议句 idx ' in new, k0 in new))
    if k0 in new:
        fails.append('⑤ 原句仍在')

    saved = list(L._LETTER_ORDERED)
    target_lk = L._letters_only(k0)
    L._LETTER_ORDERED = [(lk, i) for lk, i in saved if lk != target_lk]
    new2, n2 = L.scrub_text(forms[0][1])
    L._LETTER_ORDERED = saved
    print('⑥ 反证组：去掉该句后替换次数 = %d（应 0）；文本原样 = %s'
          % (n2, new2 == forms[0][1]))
    if n2 != 0:
        fails.append('⑥ 去掉后仍替换 %d 次 ⇒ 判据无鉴别力' % n2)

    line_long = ('会议原文示例：zz'
                 + ''.join(ch for ch in k0 if ch.isalnum() or ch == ' ')
                 + 'zz。')
    new3, n3 = L.scrub_text(line_long)
    print('⑦ 词边界安全：更长词里的替换次数 = %d（应 0）' % n3)
    if n3 != 0:
        fails.append('⑦ 词边界检查失效（误伤 %d 次）' % n3)

    # ⑦bis 🔴 **中文嵌入**回归：中文句夹在中文里 ⇒ 必须被替换
    #      （词边界检查曾把中文句误判为越界 ⇒ 永远替换不掉 ⇒ 相对 §249/§250 的回归）
    cjk = [k for k in keys if any('一' <= ch <= '鿿' for ch in k)]
    print('⑦bis 含中文的句子数 = %d' % len(cjk))
    if not cjk:
        fails.append('⑦bis 找不到中文句子（判据失效）')
    else:
        k2 = cjk[0]
        line_cjk = '会议原文示例：前置中文' + k2 + '后置中文。'
        new4, n4 = L.scrub_text(line_cjk)
        ok4 = (n4 >= 1 and '[会议句 idx ' in new4 and k2 not in new4)
        print('   中文嵌入形态：替换次数=%d 占位符=%s 原句仍在=%s ⇒ %s'
              % (n4, '[会议句 idx ' in new4, k2 in new4, 'OK' if ok4 else 'FAIL'))
        if not ok4:
            fails.append('⑦bis 中文嵌入没被替换')

    class FakeCommit(object):
        def __init__(self, m):
            self.message = m

    msg = '提交信息示例\n\n- 端到端验证：' + k0 + '，两种模式一致\n'
    c = FakeCommit(msg)
    L.scrub_commit(c)
    changed = (c.message != msg)
    print('⑧ 提交信息通道：被改 = %s；含占位符 = %s；仍含原句 = %s'
          % (changed, ('[会议句 idx ' in c.message), (k0 in c.message)))
    if not changed:
        fails.append('⑧ 提交信息没被改')
    if k0 in c.message:
        fails.append('⑧ 提交信息里原句仍在')

    print()
    if fails:
        print('自检 FAIL：')
        for f in fails:
            print('   - ' + f)
        return 1
    print('自检 PASS（9 项全过，含反证组）')
    return 0


if __name__ == '__main__':
    sys.exit(main())
