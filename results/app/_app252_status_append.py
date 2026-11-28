"""APP-158 §252：把 §252 追加进 `status/app/STATUS_APP.md` ＋ 更新头部 `last_ack` / `更新时间`。

🔴 STATUS 是**混合行尾**（74 CRLF + 43 LF）⇒ 全程**字节层**操作。
🔴 只**追加**新章节，**不回头改旧章节**；头部两行是**定点替换**。
🔴 写前备份；写后另起判定复核。
"""
import io
import os
import shutil
import sys

STATUS = r'C:\Users\Trekker-PTL\confucius4-openvino\status\app\STATUS_APP.md'
BACKUP = r'C:\Users\Trekker-PTL\confucius4-openvino\.tmp_recover_app\STATUS_APP.md.bak_app252_append'
NOW = '2026-11-29 00:36'

TITLE = ('## §252 执行 **APP-158**（last_ack APP-157 → **APP-158**，2026-11-29 00:36）'
         '｜🟢 §1 README 滞后数字改**区间** ＋ **同名重打 v1.2.1 zip**'
         '（门禁 **45/45**＋zip↔目录一致＋隔离 `--check` rc=0，🔴 **反证组 42 PASS/3 FAIL**）'
         '｜🔴 §2 APP-144 ① 历史改写（**39 个 GT ＋ 提交信息**；改写前 `16c3a37` → 改写后 `9ebd3a8`）'
         '｜🔴 **修掉 5 个真缺陷**（死锁／崩溃／**判据口径**／库口径／提交信息通道）'
         '｜🟢 独立复核 **PASS**（残留 1＝§250 func-guard／整篇归一化 **0**／JSON 749/749／.py 1505/1505）'
         '｜🟢 `--force-with-lease` 已推（**`live-dub-ext` 未动**）｜🔴 **提交信息脱敏属范围扩大，待裁定**'
         '｜**本条需等 reviewer 复核**')
POINTER = ('> 🔴 **本节正文全文 ⇒ `status/app/STATUS_APP_sec252_detail_20261129.md`**'
           '（含 §0 本轮性质与顺序（含 TAKEOVER 断点）、§1 六通道复核、§2 README/zip/三项验收/闸门反证组、'
           '§3 历史改写（39 个 invert-path／独立复核 5 项判据／**5 个真缺陷**／库自检 9/9／推送授权依据）、'
           '§4 未做与待裁定、§5 纪律自查、§6 证据索引）')


def main():
    data = io.open(STATUS, 'rb').read()
    shutil.copy2(STATUS, BACKUP)

    old_ack = 'last_ack: APP-157（＋LOCK-002）'.encode('utf-8')
    new_ack = 'last_ack: APP-158（＋LOCK-002）'.encode('utf-8')
    old_time = '更新时间: 2026-11-28 19:34'.encode('utf-8')
    new_time = ('更新时间: ' + NOW).encode('utf-8')

    # ── 写前不变量 ──
    assert data.count(old_ack) == 1, 'last_ack 行不唯一'
    assert data.count(old_time) == 1, '更新时间行不唯一'
    assert b'## \xc2\xa7252' not in data, '§252 已存在 ⇒ 中止（防重复追加）'
    assert data.endswith(b'\n'), '文件末尾无换行'

    new_data = data.replace(old_ack, new_ack, 1).replace(old_time, new_time, 1)

    # ── 追加新章节（沿用文件末尾的换行风格）──
    tail_eol = b'\r\n' if data.endswith(b'\r\n') else b'\n'
    if not data.endswith(tail_eol):
        new_data += tail_eol
    new_data += TITLE.encode('utf-8') + tail_eol
    new_data += POINTER.encode('utf-8') + tail_eol

    tmp = os.path.join(os.path.dirname(STATUS), '.tmp_STATUS_APP.md.app252b')
    with io.open(tmp, 'wb') as f:
        f.write(new_data)
    os.replace(tmp, STATUS)

    # ── 写后复核 ──
    after = io.open(STATUS, 'rb').read()
    checks = {
        'last_ack 已更新': after.count(new_ack) == 1 and old_ack not in after,
        '更新时间 已更新': after.count(new_time) == 1 and old_time not in after,
        '§252 标题存在': after.count(TITLE.encode('utf-8')) == 1,
        '§252 指针存在': after.count(POINTER.encode('utf-8')) == 1,
        '旧正文逐字未变': after[:len(data)].replace(new_ack, old_ack).replace(
            new_time, old_time) == data,
        '字节变长': len(after) > len(data),
        '行数 +2': after.count(b'\n') == data.count(b'\n') + 2,
    }
    print('原 %d B ⇒ 新 %d B（+%d）' % (len(data), len(after), len(after) - len(data)))
    print('行数 %d ⇒ %d' % (data.count(b'\n') + 1, after.count(b'\n') + 1))
    ok = True
    for k, v in checks.items():
        print('  [%s] %s' % ('PASS' if v else 'FAIL', k))
        ok = ok and v
    return 0 if ok else 1


if __name__ == '__main__':
    sys.exit(main())
