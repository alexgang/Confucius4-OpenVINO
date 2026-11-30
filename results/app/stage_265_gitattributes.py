# -*- coding: utf-8 -*-
"""给本轮新证据/脚本补 `-text` 字节保护（core.autocrlf=true 下 clone 不改字节）。

纪律：备份 → 写前内存真不变量（旧正文逐字不变 / 只追加 / 无 CRLF）→
tmp→os.replace → 写后另起检查（读取复核 + numstat 观察）。
"""
import io
import os
import shutil

REPO = 'C:/Users/Trekker-PTL/confucius4-openvino'
P = REPO + '/results/app/.gitattributes'

LINES = [
    '/stage_265_inventory_20261130.json -text',
    '/stage_265_inventory.py -text',
    '/stage_265_gitattributes.py -text',
    '/status_265_append.py -text',
    '/_mt3_scan_20261130.py -text',
    '/_sp6_recycle_probe.py -text',
    '/_sp6_retire.py -text',
    '/_sp6_retire_fallback.py -text',
    '/_sp6_retire_snapshot.py -text',
    '/_sp7_check_substitutions.py -text',
    '/_sp7_fix_acceptance.py -text',
    '/_verify_status_265.py -text',
    '/sp6_defect_snapshot_20261130/README_en.md -text',
    '/sp6_defect_snapshot_20261130/README_zh.md -text',
    '/sp6_defect_snapshot_20261130/app__MANIFEST.json -text',
    '/sp6_defect_snapshot_20261130/app__translator.py -text',
    '/sp6_defect_snapshot_20261130/package_profile.json -text',
    '/sp6_defect_snapshot_20261130/release.json -text',
]


def main():
    old = io.open(P, 'rb').read()
    assert old.count(b'\r\n') == 0, 'mixed EOL: use byte-level rebuild, abort'
    assert old.endswith(b'\n') or old == b'', 'unexpected file ending'
    for ln in LINES:
        needle = ln.split(' ')[0].encode('ascii') + b' -text'
        assert needle not in old, 'already present: ' + ln
    add = ('\n' if not old.endswith(b'\n\n') else '') + '\n'.join(LINES) + '\n'
    new = old + add.encode('ascii')

    # 真不变量
    assert new[:len(old)] == old, 'old body changed'
    assert new[len(old):] == add.encode('ascii')
    assert new.count(b'\r\n') == 0
    assert len(new) - len(old) == len(add.encode('ascii'))
    for ln in LINES:
        assert new.count(ln.encode('ascii')) == 1, 'not unique: ' + ln

    shutil.copy2(P, P + '.bak_before_265')
    tmp = P + '.tmp265'
    with open(tmp, 'wb') as f:
        f.write(new)
    os.replace(tmp, P)
    assert io.open(P, 'rb').read() == new
    print({
        'verdict': 'PASS',
        'bytes_before': len(old),
        'bytes_after': len(new),
        'lines_added': len(LINES),
        'old_body_byte_identical': True,
    })


if __name__ == '__main__':
    main()
