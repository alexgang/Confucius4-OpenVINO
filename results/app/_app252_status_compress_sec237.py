"""APP-158 §252：STATUS 触顶处置 —— 把 §237 的 6 行指针行**逐字归档**，换 1 行指针。

🔴 STATUS 是**混合行尾**（74 CRLF + 43 LF）⇒ 全程**字节层**操作，禁整文重写。
🔴 归档件 **write-once**（不覆写）；被归档的原文**一字未删、未改**。
"""
import io
import os
import shutil
import sys

STATUS = r'C:\Users\Trekker-PTL\confucius4-openvino\status\app\STATUS_APP.md'
ARCHIVE = r'C:\Users\Trekker-PTL\confucius4-openvino\status\archive\STATUS_APP_sec237_block_20261129.md'
BACKUP = r'C:\Users\Trekker-PTL\confucius4-openvino\.tmp_recover_app\STATUS_APP.md.bak_app252_sec237'

TITLE_MARK = '## §237'.encode('utf-8')
END_MARK = '## §242'.encode('utf-8')
PTR_MARK = b'>'

ARCH_HEAD = ('# §237 指针行整块逐字归档（2026-11-29）\n'
             '# 下面是 STATUS_APP.md 里 §237 的指针行，逐字归档（一字未删、未改）。\n\n'
             ).encode('utf-8')
NEW_PTR = ('> 🔴 **§237 的 6 行指针行已整块逐字归档** ⇒ '
           '`status/archive/STATUS_APP_sec237_block_20261129.md`'
           '（**原文一字未删、未改**）；各节正文全文仍分别在 '
           '`status/app/STATUS_APP_sec23[789]_detail_20261125.md`'
           ).encode('utf-8')


def split_keep(data):
    parts = data.split(b'\n')
    out = []
    for i, p in enumerate(parts):
        out.append(p + b'\n' if i < len(parts) - 1 else p)
    return out


def main():
    if os.path.exists(ARCHIVE):
        print('归档件已存在（write-once）⇒ 中止：%s' % ARCHIVE)
        return 2
    data = io.open(STATUS, 'rb').read()
    shutil.copy2(STATUS, BACKUP)

    lines = split_keep(data)
    i_start = i_end = None
    for i, ln in enumerate(lines):
        if ln.startswith(TITLE_MARK):
            i_start = i
        if i_start is not None and i_end is None and ln.startswith(END_MARK):
            i_end = i
            break
    if i_start is None or i_end is None:
        print('定位失败 start=%s end=%s' % (i_start, i_end))
        return 2
    title = lines[i_start]
    body = lines[i_start + 1:i_end]
    ptr = [ln for ln in body if ln.lstrip().startswith(PTR_MARK)]
    keep = [ln for ln in body if not ln.lstrip().startswith(PTR_MARK)]
    print('§237 标题行 %d B；正文 %d 行（指针行 %d 行 / %d B；非指针行 %d 行）'
          % (len(title), len(body), len(ptr), sum(len(x) for x in ptr), len(keep)))
    if not ptr:
        print('没有可归档的指针行 ⇒ 中止')
        return 2

    # ── 归档件：被归档的指针行**逐字**（保留原行尾）──
    os.makedirs(os.path.dirname(ARCHIVE), exist_ok=True)
    arch = ARCH_HEAD + b''.join(ptr)
    tmp_arch = os.path.join(os.path.dirname(ARCHIVE), '.tmp_sec237_archive.tmp')
    with io.open(tmp_arch, 'wb') as f:
        f.write(arch)
    os.replace(tmp_arch, ARCHIVE)

    # ── 活文档：标题行保留 + 指针行换成 1 行 ──
    eol = b'\r\n' if ptr[0].endswith(b'\r\n') else b'\n'
    new_lines = lines[:i_start + 1] + keep[:1] + [NEW_PTR + eol] + lines[i_end:]
    new_data = b''.join(new_lines)

    # ── 写前不变量 ──
    assert new_data.count(TITLE_MARK) == 1
    assert new_data.count(END_MARK) == 1
    assert title in new_data
    for ln in ptr:
        assert ln in arch, '归档行缺失'
    # 归档块之外的原文必须逐字不变
    outside_before = b''.join(lines[:i_start + 1] + lines[i_end:])
    outside_after = b''.join(new_lines[:i_start + 1] + new_lines[i_start + 1 + len(keep) + 1:])
    assert outside_before == outside_after, '归档块之外的内容被改动'

    tmp = os.path.join(os.path.dirname(STATUS), '.tmp_STATUS_APP.md.app252')
    with io.open(tmp, 'wb') as f:
        f.write(new_data)
    os.replace(tmp, STATUS)

    # ── 写后复核 ──
    after = io.open(STATUS, 'rb').read()
    arch2 = io.open(ARCHIVE, 'rb').read()
    ok = (after.count(TITLE_MARK) == 1
          and after.count(END_MARK) == 1
          and title in after
          and all(ln in arch2 for ln in ptr)
          and len(after) < len(data))
    print('原 %d B ⇒ 新 %d B（省 %d B）' % (len(data), len(after), len(data) - len(after)))
    print('归档件 %d B / %d 行' % (len(arch2), arch2.count(b'\n')))
    print('写后复核：%s' % ('PASS' if ok else 'FAIL'))
    return 0 if ok else 1


if __name__ == '__main__':
    sys.exit(main())
