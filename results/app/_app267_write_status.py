# -*- coding: utf-8 -*-
"""APP-164 §267 —— 把 §267 写进 status/app/STATUS_APP.md（**定点写入**）。

🔴 写入纪律（§225／§236）：
  ① 先备份；
  ② 只改**头部两行**（`last_ack` / `更新时间`）＋ **末尾追加**一段 §267 索引；
  ③ 用 **bytes 层**写回（`open(p,'w')` 先截断 ⇒ 0 B 事故）；**行尾按原文件混合口径还原**；
  ④ 写后另起脚本复核：旧正文逐字未变 ＋ 字节/行数/上限 ＋ `last_ack` 唯一。

🔴 **不写 CORRECTIONS_APP.md**（reviewer 独占）——本脚本只碰 STATUS_APP.md。
🔴 **不新增 commit**，只改工作树（提交由后面的 `git add` + `git commit` 单独做）。
"""
import io
import os
import shutil
import sys
import time

REPO = r'C:\Users\Trekker-PTL\confucius4-openvino'
P = os.path.join(REPO, 'status', 'app', 'STATUS_APP.md')
BACKUP = (r'C:\Users\Trekker-PTL\_backup\STATUS_APP.md.bak_app267_%s'
          % time.strftime('%Y%m%d_%H%M%S'))

OLD_ACK = 'last_ack: APP-163（＋LOCK-002）'
NEW_ACK = 'last_ack: APP-164（＋LOCK-002）'
OLD_TIME = '更新时间: 2026-12-01 13:52'
NEW_TIME = '更新时间: 2026-12-02 09:21'

# 🔴 §267 的索引行（**≤3 行**的索引，§052④；正文在 companion 里）
SECTION = (
    '\n## §267 执行 **APP-164**（接续死会话，`last_ack` APP-163 → **APP-164**，2026-12-02 09:21）'
    '｜🔴 **3 个 FAIL 全是判据缺陷（非真泄漏）**（CE 探针取 274 字符键的前 60 字符 ⇒ 恒 0；'
    'V5a 把 tree 对象（目录）也算进比对 ⇒ 14 条目录误判；V6b 在**无 remote 的 clone** 里查远端 ⇒ `now=None`）'
    '⇒ 修判据并**各加一个反向对照** ⇒ 重跑 **19 PASS / 0 FAIL**'
    '｜🟢 §2 二次改写**已推送**：改写前 `e4579317` → 改写后 **`56d71d0b`**（585 提交不变；'
    '`--force-with-lease` 只推 `refs/heads/main`；`live-dub-ext` 远端 `62d80e9` **逐字节未变**）'
    '｜🟢 §1 同步按 **APP-164 §1** 新顺序做完（**22 PASS / 0 FAIL**）：HEAD == origin/main == `56d71d0b`、'
    '**无悬空提交**、`status/asr/` 未代提、`CORRECTIONS_APP.md` SHA 逐字节未变、9 个 invert-paths 残留已移出工作树'
    '｜🟢 §3 词表 2 396 条（仓外 `shared/redact/meeting_phrases.txt`）＋**修掉真缺陷**：'
    '`load_corpus()` 未归一**键** ⇒ 含空格短语**永不命中**（实测 2 129/2 396 条失效 ⇒ 闸门检出被削 ~89 %）'
    '｜🟢 §4 撤回 `app161_ext_load_sampler.py`（**从未入任何提交**，已可逆移仓外）'
    '｜🟢 §5 sp8 的 EXT **实测 25/25 与 v0.4.25(`4868a29`) 逐字节一致**、与 sp7 零差异、未混入 v0.4.28'
    '｜🔴 **待 reviewer 裁定**：词表改严格字面口径 ⇒ 旧口径下 14 个「技术标识符假阳性」不再算命中'
    '\n> 🔴 **本节正文全文 ⇒ `status/app/STATUS_APP_sec267_detail_20261202.md`**'
    '（含 §0 三个 FAIL 的逐条定性＋判据修法＋反向对照、§2 补扫/改写/推送/HEAD 层逐文件复核/JSON 合法性/路径闸全量、'
    '§1 同步 22 项验收、§3 词表与真缺陷、§4 撤回、§5 sp8 EXT 独立复核、待裁定项）'
)


def main():
    # ── ① 备份 ────────────────────────────────────────────────────
    shutil.copy2(P, BACKUP)
    print('备份 → %s' % BACKUP)

    raw = open(P, 'rb').read()
    before_bytes = len(raw)
    before_lines = raw.count(b'\n')
    crlf_before = raw.count(b'\r\n')
    text = raw.decode('utf-8')

    # ── ② 内存里做真不变量校验（不变量：**旧正文逐字未变**）────────
    assert OLD_ACK in text, '找不到旧 last_ack 行'
    assert OLD_TIME in text, '找不到旧 更新时间 行'
    assert text.count(OLD_ACK) == 1, '旧 last_ack 不唯一'
    # §267 不得已存在（防重复追加）
    assert '## §267' not in text, 'STATUS_APP.md 里已有 §267 ⇒ 拒绝重复追加'

    body = text
    # 头部两行：只替换这一行，不动其它行
    body = body.replace(OLD_ACK, NEW_ACK, 1)
    body = body.replace(OLD_TIME, NEW_TIME, 1)

    # 末尾追加：保持原文件**末尾没有换行**的事实（先看原文件最后一行）
    tail = body[-1]
    add = SECTION
    if tail not in ('\n', '\r'):
        add = '\r\n' + add.lstrip('\n')
    body = body.rstrip('\r\n') + add

    # 旧正文逐字未变：**去掉头部两行的替换后**，其余部分与原文完全一致
    check = text.replace(OLD_ACK, NEW_ACK, 1).replace(OLD_TIME, NEW_TIME, 1)
    assert check.rstrip('\r\n') == body.rstrip('\r\n')[:len(check.rstrip('\r\n'))], \
        '旧正文逐字未变校验失败'

    new_raw = body.encode('utf-8')
    print('写前 %d B / %d 行；写后 %d B / %d 行'
          % (before_bytes, before_lines + 1, len(new_raw),
             new_raw.count(b'\n') + 1))
    assert len(new_raw) <= 40000, '超 40 KB 上限'
    assert new_raw.count(b'\n') + 1 <= 300, '超 300 行上限'
    assert new_raw.count(b'\r\n') >= crlf_before, 'CRLF 行数减少（异常）'

    # ── ③ 临时文件 → os.replace（避免先截断成 0 B）────────────────
    tmp = P + '.tmp_app267'
    with open(tmp, 'wb') as f:
        f.write(new_raw)
        f.flush()
        os.fsync(f.fileno())
    assert os.path.getsize(tmp) == len(new_raw), '临时文件大小不符'
    os.replace(tmp, P)
    print('已写入（os.replace）')
    return 0


if __name__ == '__main__':
    sys.exit(main())
