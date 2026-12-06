# -*- coding: utf-8 -*-
"""构建 APP-172 的 STATUS 邮件正文（上轮断点：正文已写但邮件从未发出）。

🔴 **发信前三闸**（见 MODULES 附录·六十六 / §253）：
   ① 正文**禁字面尖括号**（服务端按 HTML 解析会吞）⇒ `<` 计数必须 = 0；
   ② 禁 **U+FFFD**（写入时产生的乱码）；
   ③ 禁**裸 CR**（只允许 LF）。

🔴 **内容诚实性**：§295 的 §4 段落里写「README 里的 Hy-MT2-1.8B 全部改成
   Hy-MT3-1.8B（现行段落 0 残留）」—— 本轮**独立复核发现该表述不成立**：
   `README_en.md` **导言（第 2 行）**仍写 `Hy-MT2-1.8B`（中文 README 同句已改）
   ⇒ 中英不对称 ⇒ **本轮已定点修正** ⇒ 邮件正文按**修正后**的事实写，
   并在正文里**明确写出这处订正**（不假装上轮就做对了）。

🔴 邮件产物**不入库**（放 `shared/`，不是仓库树）。
"""
import io
import os

REPO = r'C:\Users\Trekker-PTL\confucius4-openvino'
SRC = os.path.join(REPO, 'results', 'app', 'app172_sec295_body.md')
OUT = os.path.join(REPO, 'shared', 'app172_backup', 'app172_status_email_body_20261207.md')

# 尖括号替身：服务端按 HTML 解析会吞掉字面尖括号 ⇒ 用文字描述代替
ANGLE_FIX = [
    ('`git rev-list "<sha> --not --remotes"`',
     '`git rev-list` 带引号写成一个字符串（含 sha、--not、--remotes）'),
]

# 🔴 **两处数字/表述订正**（本轮实测复核后改；不改会与实测矛盾）：
#   ① §4 末条「现行段落 0 残留」——**12-06 那一轮不成立**（README_en 导言漏改），
#      12-07 本轮已定点修正 ⇒ 邮件里改成「修正后」的事实，并注明订正见 §8。
#   ② §6 第 4/5 节的计数「zh 5 处 / en 5 处」——实测口径是**行数**且要区分
#      「现行否定式说明」与「历史引用块」⇒ 改成实测口径。
CLAIM_FIX = [
    # ① §4 末条
    ('⇒ README 里的 **Hy-MT2-1.8B 全部改成 Hy-MT3-1.8B**（现行段落 **0 残留**；历史段落保留）。',
     '⇒ README 里的 **Hy-MT2-1.8B 改成 Hy-MT3-1.8B**。'
     '🔴 **订正（见 §8）**：12-06 那一轮**漏改了 `README_en.md` 导言**，'
     '当时「现行段落 0 残留」**并不成立**；**12-07 本轮已定点补上** ⇒ '
     '**修正后**现行段落 Hy-MT2 **0 残留**（两个 README 均是），历史段落逐字保留。'),
    # ② §6 第 4/5 节
    ('- **第 4、5 节**：交付副本里 MT2/INT4 的「现行」说法 **zh 5 处 / en 5 处**'
     '（**全是版本历史里的记录**，已标注「旧版本」）＋ 现行段落的 Hy-MT2 **0 残留**；'
     '冒烟证据里包目录前后文件数与最新 mtime **一致**；**没有 junction** ✔。',
     '- **第 4、5 节**（12-07 本轮实测口径）：**把 MT2 / INT4-CW 当作「翻译现行档位」的说法 = 0 处**'
     '（包内 `models/mt/` **只有** `mt3-int8sym-cw-q`）'
     '｜现行段落里的 **Hy-MT2 模型名 = 0 处**（zh / en 均是，**12-07 修正后**）｜'
     '现行段落仍出现 **MT2** 字样 **zh 4 行 / en 4 行**，**全部是否定式说明**'
     '（「包内不再带 MT2」「不会加载 MT2」，不是把 MT2 当现行）｜'
     '现行段落仍出现 **INT4** 字样处，**全部是 ASR 后端**'
     '（包内**确实带** `encoder-int4` / `decoder-gpu-int4` / `decoder-npu-int4`）'
     '**或**否定式说明（「本包不含 INT4-CW 翻译模型目录」）｜'
     '**历史段落（`>` 引用块）里的 MT2 / INT4 逐字保留**：MT2 zh 2 行（731/751）、en 2 行（879/898）；'
     'INT4 zh 4 行（752/755/757/761）、en 3 行（900/904/907）｜'
     '冒烟证据里包目录前后文件数与最新 mtime **一致**；**没有 junction** ✔。'),
]


def main():
    t = io.open(SRC, encoding='utf-8', newline='').read()

    # ── ① 前言：说清「两轮」的指代（§0–§7 是 12-06 那一轮，§8–§9 是本轮） ──
    preamble = (
        "> **本邮件分两段**：§0–§7 是 **12-06 22:5x 那一轮**（APP-172 的执行轮）的记录，\n"
        "> §8–§9 是 **12-07 00:0x 本轮**（接管死会话的收尾轮）的补充。\n"
        "> 本轮**双通道均无新纠偏**，唯一动作是：上轮写完 §295 并推送后**会话中途死亡**，\n"
        "> **APP-172 §6 要求的 STATUS 邮件从未发出**（sent 夹检索 `APP-172` 零命中）⇒ 本轮补发。\n\n"
    )
    t = preamble + t

    # ── ① 尖括号替身 ────────────────────────────────────────
    for old, new in ANGLE_FIX:
        n = t.count(old)
        if n != 1:
            print('[FAIL] 尖括号锚点命中 %d 次（应为 1）' % n)
            return 1
        t = t.replace(old, new, 1)

    # ── ①bis 数字/表述订正 ───────────────────────────────────
    for old, new in CLAIM_FIX:
        n = t.count(old)
        if n != 1:
            print('[FAIL] 订正锚点命中 %d 次（应为 1）' % n)
            return 1
        t = t.replace(old, new, 1)

    # ── ①ter 路径订正：§1 删除清单里的第二个文件名**少了目录前缀** ──
    # 🔴 真名（git ls-tree 实测）= `results/app/_app291_write_status_sec139.py`
    #    §295 正文写成了 `_app291_write_status_sec139.py`（缺 `results/app/`）
    #    ⇒ 读者按 §1 清单去 `git rm` 会找不到文件 ⇒ 路径必须写全。
    PATH_FIX = [
        ('`results/app/_app291_build_minimvp_rc4.py`、`_app291_write_status_sec139.py`',
         '`results/app/_app291_build_minimvp_rc4.py`、'
         '`results/app/_app291_write_status_sec139.py`'),
    ]
    for old, new in PATH_FIX:
        n = t.count(old)
        if n != 1:
            print('[FAIL] 路径锚点命中 %d 次（应为 1）' % n)
            return 1
        t = t.replace(old, new, 1)

    # ── ② 追加本轮的订正说明 ────────────────────────────────
    addon = """

### 8. 🔴 本轮（12-07 00:0x）独立复核发现的**一处订正**：§4 的「现行段落 0 残留」原本**不成立**

- 🔴 **§295 §4 的原文写的是**「README 里的 **Hy-MT2-1.8B 全部改成 Hy-MT3-1.8B**（现行段落 **0 残留**）」——
  **本轮独立复核发现这句话不准确**，在此**如实订正**（上轮的结论按 §4 的验收条款不成立）：
- **根因**：上一轮的清零判据是「**非 `>` 引用块**的段落」（历史段落保留 Hy-MT2 是对的），
  但 `README_en.md` 的**导言段（第 2 行）**也属于现行段落，而它**没被改**：
  原文 `As of v1.3 the translation model is Tencent's translation-specific Hy-MT2-1.8B`
  ⇒ **中文 README 同句已改成 Hy-MT3-1.8B、英文 README 没改** ⇒ **中英不对称**。
- **本轮已定点修正**（`results/app/app172_delivery_fix5.py`）：
  - 只改**交付副本** `Confucius4_LiveCaption_v2.7_delivery/README_en.md` 的这一处
    （`Hy-MT2-1.8B` → `Hy-MT3-1.8B`），**精确字符串替换 + 唯一命中断言**；
  - **源 `Confucius4_LiveCaption_v2.7` 与用户自用目录一个字节未动**；
  - **历史段落（引用块）里的 Hy-MT2 保留**（v1.3 的真实历史记录）：zh L731/L751、en L879/L898；
  - `README_en.md` 第 2 行的 `Confucius4-R2T2` **保留**（**ASR 模型名**，与 MT 无关 ⇒ 误报）。
- **修正后独立复核**：两个 README 的**现行段落 Hy-MT2 残留 = 0 处**（剔 R2T2 误报后仍 = 0）；
  **历史段落 4 处逐字保留**。
- 🔴 **一个自己踩的坑并已修**：定点替换前把备份写在了**交付副本内**
  （`README_en.md.bak_app172_fix5`）⇒ 包文件数会 **+1** ⇒ 破坏 §5「包目录前后完全一致」的验收口径
  ⇒ **已把备份移到仓库外** `shared/app172_backup/`，并把脚本改成**备份一律放仓库外**；
  复核：包目录 **41 788 文件 / 24 957 260 353 B**（与 §5 基线**逐项相同**，delta **0 / 0**）。

### 9. 本轮**没有**做的事（纪律）

- **未改** `status/app/CORRECTIONS_APP.md`（只读，收尾指纹见 §6.3）；
- **未提交**它（reviewer 的 ` M` 原样保留）；**未吞** `status/asr/STATUS_ASR.md` 的 ` M`；
- **未打包**（用户长期规则：不通知 ⇒ 不打包）；**未签** ACCEPTED；
- **未改写历史、未 force push**；**未动**用户自用的 `Confucius4_LiveCaption_v2.7`；
- **未改** `ext/`；**未调用** MiniMax；**未在 CPU 上跑推理/测速**；
- **本轮未新建任何后台长作业**（hook 测试 27 项、滑窗全树扫描、单测均在本机 CPU 上跑，
  **不载模型、不占设备** ⇒ 未取 MACHINE_LOCK）。
"""
    t = t.rstrip('\n') + '\n' + addon

    # ── ③ 发前三闸 ──────────────────────────────────────────
    problems = []
    if '<' in t:
        problems.append('正文含字面尖括号（计数 %d）' % t.count('<'))
    if '\ufffd' in t:
        problems.append('正文含 U+FFFD（计数 %d）' % t.count('\ufffd'))
    bare_cr = t.count('\r') - t.count('\r\n')
    if bare_cr:
        problems.append('正文含裸 CR（计数 %d）' % bare_cr)
    if problems:
        for p in problems:
            print('[FAIL] %s' % p)
        print('[结果] 零改动（正文未落盘）')
        return 1

    d = os.path.dirname(OUT)
    if not os.path.isdir(d):
        os.makedirs(d)
    with io.open(OUT, 'w', encoding='utf-8', newline='\n') as f:
        f.write(t)

    b = open(OUT, 'rb').read()
    print('[结果] 正文已落盘 %s' % OUT)
    print('  bytes=%d  lines=%d' % (len(b), t.count('\n')))
    print('  尖括号=%d  U+FFFD=%d  裸CR=%d'
          % (t.count('<'), t.count('\ufffd'), bare_cr))
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
