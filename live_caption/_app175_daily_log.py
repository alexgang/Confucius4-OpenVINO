# -*- coding: utf-8 -*-
"""APP-175 收尾轮：把本轮的可复用经验**追加**到 workspace 日志（append-only）。"""
import io
import os

P = r'C:\Users\Trekker-PTL\confucius4-openvino\.workbuddy\memory\2026-12-07.md'

ENTRY = """

---

## 15:00–15:2x · APP-175 收尾轮（TAKEOVER 接续死会话）

- **租约**：acquire app → **TAKEOVER**（上会话 `5250cb0d`，最后心跳 13:58:43，note 写 sec1/sec2/sec4 done、
  sec3 final scan running，无存活子进程）⇒ 上一会话已死 ⇒ **从断点继续**。
  死会话遗留：§1/§2/§4 证据已落盘、STATUS §304 已写完，但**改动未提交、测试未入库、邮件未发**、
  **§3 扫描在死亡瞬间正在跑（产物可能半写）**。
- 🔴 **两个真实缺口（死会话漏掉的，本轮补上）**：
  ① **反证脚本路径过期** ⇒ `TESTS` 常量仍指旧位置 ⇒ 实测 `FileNotFoundError` 直接崩
  ⇒ 「反证有鉴别力」的声称**不可复现**。**教训：把测试文件挪目录后，必须同步改所有引用它的脚本。**
  ② **STATUS 声称与代码不符** ⇒ §304 写「测试文件已登记白名单 + 理由」，实测两处白名单**都没有它**
  ⇒ 该文件会被路径闸拦下（`results/app/*.py` 默认拦）⇒ 「三份 hook 和测试一起提交」根本做不到。
  **教训：写「已登记」之前必须实测 `path_violation()` 返回 None，不能凭意图写。**
  另：`.gitignore` 的 `results/app/app[0-9][0-9][0-9]_*` 类别规则会忽略它 ⇒ 须 `git add -f`
  （与 `app172_hook_tests.py` 先例一致）。
- 🔴 **发信核对的三处坑（直连 QQ API）**：
  ① 响应嵌套是 **`data.data.msg`**（不是 `data.msg`）⇒ 首版 `KeyError: 'body'`；
  ② 反证组若只替换一次字符串 ⇒ 只有第一个地标受影响 ⇒ **假 FAIL** ⇒
  **正确口径：每个地标各自单独做真替换**（不能追加后缀 ⇒ 原串仍是子串 ⇒ 判据恒真）；
  ③ 反向规范化必须正则容许 **`<br  />`（两空格）**。
- 🔴 **追加文件的一处真错**：写 `b[:i] + b.replace(...)` ⇒ **文件翻倍**（78 630 B 超限额）。
  **正确写法：`pre + block`，写后逐字节复核「除目标字段外 N B 变化」。**
  事后靠备份还原救回。
- **成果**：3 个提交（`a90894f5` / `9c8e0959` / `6e39bd86`）已推送 origin main（远端 == 本地）；
  STATUS §305（指针行 + companion 13 630 B，活文档 39 398 B／284 行，在限额内）；
  STATUS 邮件已发（msg_id `msg_JrXlFv0_QtKeNbwsgxGSkZYNPbdLzn4d-KG9TuiJuCc0Cw`），
  **实发正文反向规范化后与入库件逐字节相同**（sha `b281e1f21ee0f45d…`），
  三地标全命中，反证 CE-1/CE-2 均有鉴别力。
- **纪律**：`CORRECTIONS_APP.md` **全程只读**，收尾指纹与开工**逐字节一致**（106 543 B／31 条／max APP-175）；
  未吞 ASR 的 `STATUS_ASR.md`；未 force push；未打包；两个客户包**零改动**；
  共享锁由 EXT 持有 ⇒ 本轮全静态审计＋git，未取/未抢/未删锁。
"""


def main():
    before = os.path.getsize(P)
    with io.open(P, 'a', encoding='utf-8', newline='\n') as f:
        f.write(ENTRY)
    after = os.path.getsize(P)
    assert after == before + len(ENTRY.encode('utf-8')), '追加字节数不符'
    print('appended: %d -> %d B' % (before, after))


if __name__ == '__main__':
    main()
