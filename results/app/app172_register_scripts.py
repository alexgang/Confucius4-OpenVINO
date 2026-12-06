#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""把本轮（§296）的 4 个判定/构建脚本登记进 gitignore + hook 白名单 + 理由表。

🔴 **为什么必须登记**：APP-172 §3 e 规定 `results/**` 下的 `.py/.sh/.ps1`
   **默认拦截**，只有登记进 `RESULTS_PATH_WHITELIST` **且**在
   `RESULTS_PATH_WHITELIST_REASONS` 里**逐条写明理由**、**且** ≤ 64 KB 才放行
   ⇒ 否则 reviewer 无法独立复核我的判据 ⇒ 等于「自己说了算」。

🔴 **不登记 `app172_send_email.py`**：它含**凭据解密**（master key / HKDF /
   AES-GCM）⇒ APP-172 §1 明令「以后不把邮件服务的原始响应、**凭据解密脚本**放进
   仓库」⇒ 本轮已把它移出仓库树（放 `shared/app172_backup/`，该目录被 gitignore）。

🔴 **定点写入 + 唯一命中断言 + 写后复核**。
"""
from __future__ import annotations

import hashlib
import io
import os
import re
import sys

REPO = r'C:\Users\Trekker-PTL\confucius4-openvino'
GITIGNORE = os.path.join(REPO, '.gitignore')
GUARD = os.path.join(REPO, 'results', 'app', 'app163_commit_guard.py')

# (脚本, gitignore 注释, 白名单理由)
SCRIPTS = [
    ('results/app/app172_delivery_fix5.py',
     'APP-172 §4（补 4）：README_en 导言残留 Hy-MT2 的定点修复器（唯一命中断言）',
     'APP-172 §4：README_en 导言 Hy-MT2→Hy-MT3 的定点修复器'
     '（精确字符串替换 + 唯一命中断言；含备份一律放仓库外的约定）'),
    ('results/app/app172_build_email_body.py',
     'APP-172 §6：STATUS 邮件正文的构建器（含发前三闸：尖括号 / U+FFFD / 裸 CR）',
     'APP-172 §6：STATUS 邮件正文构建器'
     '（尖括号替身 + 两处数字订正 + 路径订正 + 发前三闸；正文从磁盘读）'),
    ('results/app/app172_verify_sent_email.py',
     'APP-172 §6：实发件两层核对（正文等价 / 字节相同 + 地标 + 反证组）',
     'APP-172 §6：实发件两层核对器'
     '（反向规范化 + 本节参数化地标 + 反证组；不含会议原文）'),
    ('results/app/app172_write_status296.py',
     'APP-172 收尾：STATUS §296 追加 + §295 归档（真不变量 + 反向还原证明）',
     'APP-172 收尾：STATUS §296 追加与 §295 归档器'
     '（字节/行数上限、last_ack 唯一、反向还原证明；不含会议原文）'),
    ('results/app/app172_register_scripts.py',
     'APP-172 收尾：本轮 5 个判定/构建脚本的登记器（gitignore + 白名单 + 理由表）',
     'APP-172 收尾：脚本登记器'
     '（gitignore 放行 + 白名单 + 逐条理由表；白名单⇔理由双向一致校验；不含会议原文）'),
]


def sha(s):
    return hashlib.sha256(s.encode('utf-8')).hexdigest()


def main():
    # ══ 写前不变量 ══════════════════════════════════════════
    gi = io.open(GITIGNORE, encoding='utf-8', newline='').read()
    gd = io.open(GUARD, encoding='utf-8', newline='').read()

    fails = []
    for path, _c, _r in SCRIPTS:
        if not os.path.isfile(os.path.join(REPO, path.replace('/', os.sep))):
            fails.append('%s 不存在' % path)
        if ("'%s'" % path) in gd:
            fails.append('%s 已在白名单里' % path)
    if fails:
        for f in fails:
            print('[FAIL] %s' % f)
        print('[结果] 零改动')
        return 1

    # ══ ① .gitignore ═════════════════════════════════════════
    gi_new = gi.rstrip('\n') + '\n'
    for path, comment, _r in SCRIPTS:
        gi_new += ('#   %s\n%s\n' % (comment, '!' + path))

    # ══ ② 守卫：白名单 + 理由 ═════════════════════════════════
    # 白名单：插在最后一个 app172 条目之后
    anchor = "    'results/app/app172_fix_tests2.py',\n"
    if gd.count(anchor) != 1:
        print('[FAIL] 白名单锚点命中 %d 次' % gd.count(anchor))
        return 1
    wl_add = anchor
    for path, _c, _r in SCRIPTS:
        wl_add += ("    # ── APP-172 收尾轮（§296）：本轮的判定/构建脚本 ──────────\n"
                   "    '%s',\n" % path)
    gd_new = gd.replace(anchor, wl_add, 1)

    # 理由表：插在最后一个 app172 理由之后
    r_anchor = ("    'results/app/app172_fix_tests2.py':\n"
                "        'APP-172 §3 f：hook 测试脚本的第二处定点修复器（克隆里要装守卫本体）',\n")
    if gd_new.count(r_anchor) != 1:
        print('[FAIL] 理由表锚点命中 %d 次' % gd_new.count(r_anchor))
        return 1
    r_add = r_anchor
    for path, _c, reason in SCRIPTS:
        r_add += ("    '%s':\n        '%s',\n" % (path, reason))
    gd_new = gd_new.replace(r_anchor, r_add, 1)

    # ══ 写前再校验 ══════════════════════════════════════════
    # 守卫必须能通过 ast 解析
    import ast
    try:
        ast.parse(gd_new)
    except SyntaxError as e:
        print('[FAIL] 守卫改后 ast 不通过：%s' % e)
        return 1
    # 白名单 ⇔ 理由双向一致（**两张表必须分别切段**，否则 regex 会把两张表混在一起）
    # 🔴 切段必须用「**行首**的 `_WHITELIST_MAX_BYTES =`」——该串在**注释里**
    #    也出现过（第 120 行）⇒ 用 `index()` 会切出空段 ⇒ 白名单集合 = 0。
    lines = gd_new.split('\n')
    wl_i = next(i for i, l in enumerate(lines)
                if l.startswith('RESULTS_PATH_WHITELIST = {'))
    wl_j = next(i for i, l in enumerate(lines)
                if l.startswith('_WHITELIST_MAX_BYTES'))
    rs_i = next(i for i, l in enumerate(lines)
                if l.startswith('RESULTS_PATH_WHITELIST_REASONS = {'))
    rs_j = next((i for i, l in enumerate(lines)
                 if l.startswith('def ') and i > rs_i), len(lines))
    wl = set(re.findall(r"'(results/app/[^']+)'", '\n'.join(lines[wl_i:wl_j])))
    rs = set(re.findall(r"'(results/app/[^']+)':", '\n'.join(lines[rs_i:rs_j])))
    if wl != rs:
        print('[FAIL] 白名单 ⇔ 理由 不一致：只在一侧 %s' % (wl ^ rs))
        return 1
    # 大小上限
    for path, _c, _r in SCRIPTS:
        sz = os.path.getsize(os.path.join(REPO, path.replace('/', os.sep)))
        if sz > 64 * 1024:
            print('[FAIL] %s 超 64 KB（%d）' % (path, sz))
            return 1

    # ══ 落盘（原子 + 备份） ═══════════════════════════════════
    bk = os.path.join(REPO, 'shared', 'app172_backup')
    os.makedirs(bk, exist_ok=True)
    import shutil
    shutil.copy2(GITIGNORE, os.path.join(bk, '.gitignore.bak_app172_sec296'))
    shutil.copy2(GUARD, os.path.join(bk, 'app163_commit_guard.py.bak_app172_sec296'))

    for p, content in ((GITIGNORE, gi_new), (GUARD, gd_new)):
        tmp = p + '.tmp'
        with io.open(tmp, 'w', encoding='utf-8', newline='\n') as f:
            f.write(content)
        os.replace(tmp, p)

    # ══ 写后复核 ══════════════════════════════════════════════
    gi_got = io.open(GITIGNORE, encoding='utf-8', newline='').read()
    gd_got = io.open(GUARD, encoding='utf-8', newline='').read()
    ok = True
    if gi_got != gi_new:
        print('[FAIL] .gitignore 写后不符')
        ok = False
    if gd_got != gd_new:
        print('[FAIL] 守卫写后不符')
        ok = False
    try:
        ast.parse(gd_got)
    except SyntaxError as e:
        print('[FAIL] 守卫写后 ast 不通过：%s' % e)
        ok = False
    for path, _c, _r in SCRIPTS:
        if ('!' + path) not in gi_got:
            print('[FAIL] .gitignore 未放行 %s' % path)
            ok = False
        if ("'%s'" % path) not in gd_got:
            print('[FAIL] 守卫未白名单 %s' % path)
            ok = False
    # 反向还原：剥掉本轮新增 ⇒ == 原文件
    gi_rest = gi_got
    for path, comment, _r in SCRIPTS:
        gi_rest = gi_rest.replace('#   %s\n%s\n' % (comment, '!' + path), '', 1)
    if gi_rest != gi:
        print('[FAIL] .gitignore 反向还原 != 原文件')
        ok = False

    print('=== 写后复核 ===')
    print('  .gitignore : %d B' % len(gi_got.encode('utf-8')))
    print('  守卫        : %d B' % len(gd_got.encode('utf-8')))
    print('  白名单条目数 : %d ／ 理由条目数 : %d（双向一致）'
          % (len(wl), len(rs)))
    print('  结果 = %s' % ('ALL_OK' if ok else 'FAIL'))
    return 0 if ok else 1


if __name__ == '__main__':
    sys.exit(main())
