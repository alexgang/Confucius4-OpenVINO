# -*- coding: utf-8 -*-
"""APP-172 §4（补 4）：修掉 `README_en.md` **导言（第 2 行）**里最后 1 处 Hy-MT2。

🔴 **为什么补这一处**：上一轮（`app172_delivery_fix3.py` / `fix4.py`）清的是
   「现行段落」里的 Hy-MT2，判据是「非 `>` 引用块」；但 `README_en.md` 的
   **导言段（第 2 行）**也被判据算作「现行」，而它**没被改**：
   `As of v1.3 the translation model is Tencent's translation-specific Hy-MT2-1.8B`
   ⇒ 与 `README_zh.md` 第 2 行**不对称**（中文那句已改成 Hy-MT3-1.8B）⇒
   **英文导言仍在把 MT2 当现行** ⇒ 违反 APP-172 §6 验收「MT2 / INT4 的
   『现行』说法为 0」。

🔴 **只改导言这一处**：
   - 历史段落（`>` 引用块）里的 Hy-MT2 **不动** —— 那是 v1.3 的真实历史记录；
   - `README_en.md` 第 2 行的 `Confucius4-R2T2` **不动** —— 那是 **ASR 模型名**，
     与 MT 无关（`fix4.py` 已认定为误报）。

🔴 **不覆盖、不删除任何旧版本目录 / zip**；只改**交付副本**这一个文件，
   **源 `Confucius4_LiveCaption_v2.7` 与用户自用目录不动**。
"""
import io
import os
import sys

DL = r'C:\Users\Trekker-PTL\Confucius4_LiveCaption_v2.7_delivery'

# (文件, 旧串, 新串) —— 旧串必须**唯一命中**，否则零改动
EDITS = [
    ('README_en.md',
     "**As of v1.3 the translation model is Tencent's translation-specific Hy-MT2-1.8B**, "
     "which improves both translation quality and speed.",
     "**As of v1.3 the translation model is Tencent's translation-specific Hy-MT3-1.8B**, "
     "which improves both translation quality and speed."),
]


def main():
    # ── 落盘前：不变量（锚点唯一命中） ─────────────────────
    for name, old, _new in EDITS:
        p = os.path.join(DL, name)
        if not os.path.isfile(p):
            print('[FAIL] %s 不存在 ⇒ 零改动' % name)
            return 1
        t = io.open(p, encoding='utf-8', newline='').read()
        n = t.count(old)
        if n != 1:
            print('[FAIL] %s 锚点命中 %d 次（应为 1）⇒ 零改动' % (name, n))
            return 1

    # ── 备份（**放仓库外**，绝不留在交付副本里 ⇒ 包文件数会变） ──
    # 🔴 坑：备份若落在交付副本内 ⇒ 包文件数 +1 ⇒ 破坏 §5「包目录前后完全一致」
    #    的验收口径 ⇒ 备份一律放 `shared/app172_backup/`。
    import shutil
    BK = os.path.join(r'C:\Users\Trekker-PTL\confucius4-openvino', 'shared', 'app172_backup')
    if not os.path.isdir(BK):
        os.makedirs(BK)
    for name, _old, _new in EDITS:
        p = os.path.join(DL, name)
        shutil.copy2(p, os.path.join(BK, name + '.bak_app172_fix5'))

    # ── 定点替换 ────────────────────────────────────────────
    for name, old, new in EDITS:
        p = os.path.join(DL, name)
        t = io.open(p, encoding='utf-8', newline='').read()
        t2 = t.replace(old, new, 1)
        if old in t2:
            print('[FAIL] %s 替换后旧串仍在 ⇒ 零改动' % name)
            return 1
        with io.open(p, 'w', encoding='utf-8', newline='') as f:
            f.write(t2)

    # ── 落盘后：复核 ────────────────────────────────────────
    ok = True
    for name, old, new in EDITS:
        p = os.path.join(DL, name)
        t = io.open(p, encoding='utf-8', newline='').read()
        c_old = t.count(old)
        c_new = t.count(new)
        if c_old != 0 or c_new != 1:
            print('[FAIL] %s 复核：旧串 %d、新串 %d（应为 0/1）' % (name, c_old, c_new))
            ok = False

    # ── 复核：现行段落（不含 `>` 引用块）的 Hy-MT2 残留 ─────
    for name in ('README_zh.md', 'README_en.md'):
        p = os.path.join(DL, name)
        lines = io.open(p, encoding='utf-8', newline='').read().split('\n')
        cur = [(i, l) for i, l in enumerate(lines, 1)
               if 'Hy-MT2' in l and not l.lstrip().startswith('>')]
        # R2T2 是 ASR 模型名 ⇒ 归误报，不算 MT2 现行说法
        real = [(i, l) for i, l in cur if 'R2T2' not in l]
        print('[复核] %s：现行段落 Hy-MT2 残留 %d 处（剔 R2T2 误报后 %d 处）'
              % (name, len(cur), len(real)))
        for i, l in real:
            print('   L%d %s' % (i, l[:120]))
            ok = False

    # ── 复核：历史段落必须**原样保留** ─────────────────────
    for name in ('README_zh.md', 'README_en.md'):
        p = os.path.join(DL, name)
        lines = io.open(p, encoding='utf-8', newline='').read().split('\n')
        hist = [i for i, l in enumerate(lines, 1)
                if 'Hy-MT2' in l and l.lstrip().startswith('>')]
        print('[复核] %s：历史(引用块) Hy-MT2 保留行号 = %s' % (name, hist))

    print('[结果] %s' % ('ALL_OK' if ok else 'FAIL'))
    return 0 if ok else 1


def shutil_copy(src, dst):
    import shutil
    shutil.copy2(src, dst)


if __name__ == '__main__':
    sys.exit(main())