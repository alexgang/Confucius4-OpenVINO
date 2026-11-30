#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""APP-160 §1：**另起脚本**复核 `.gitignore`（不 import 写入脚本 ⇒ 独立取证）。

R1 旧内容逐字节不变：本轮追加块**之前**的部分 == 备份 `.gitignore.bak_app160` 的对应部分
   （备份取自本轮**第一次**追加之前 ⇒ 证明历史规则一字未动）
R2 reviewer 点名的三类必须被忽略：`.tmp_recover_app/`、`.tmp_*.py`（⇒ `.tmp_new_backlog.py`）、
   App 自己的 `results/app/` 临时产物
R3 §249 敏感件必须被忽略（`app155_desens_ground_truth.json` / `_dead_session_think_dump.txt` /
   3 个含会议原句的证据 json）
R4 放行清单里的每个文件都**必须未被忽略**（含跨模块引用的 ASR 那个）
R5 跨模块引用的 `results/app/app120_asr_3mat_NPU.json`（被 `status/asr/notes/asr_s88.md` 引用）
   **必须未被忽略** ⇒ 证明没有越权挡掉别的模块的产物
"""
import hashlib
import json
import os
import subprocess
import sys

REPO = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
GI = os.path.join(REPO, '.gitignore')
BAK = os.path.join(REPO, '.tmp_recover_app', '.gitignore.bak_app160')
DESENS = os.path.join(REPO, 'results', 'app', 'app160_desens_scan.json')
CROSS = os.path.join(REPO, 'results', 'app', 'app160_crossmodule_scan.json')
MARK = '# 🔴🔴🔳 **APP-160 §1'      # "🔴🔴🔳 **APP-160 §1"


def ignored(paths):
    """返回被忽略的路径集合（以**最后匹配模式**为准：否定式 ⇒ 不算忽略）。"""
    payload = ('\n'.join(paths) + '\n').encode('utf-8')
    r = subprocess.run(['git', '-C', REPO, 'check-ignore', '--no-index', '-v', '--stdin'],
                       input=payload, capture_output=True)
    out = set()
    for l in r.stdout.decode('utf-8', 'replace').splitlines():
        if '\t' not in l:
            continue
        left, path = l.split('\t', 1)
        pat = left.split(':', 2)[2] if left.count(':') >= 2 else left
        if pat.startswith('!'):
            continue
        out.add(path.strip().strip('"'))
    return out


def main():
    gi = open(GI, 'rb').read()
    txt = gi.decode('utf-8')
    res = []

    # R1 前缀逐字节不变
    # 🔴 `idx` 是**字符**下标 ⇒ 必须先按文本切再 encode，不能拿它去切 bytes
    idx = txt.find(MARK)
    head_now = txt[:idx].encode('utf-8') if idx >= 0 else b''
    bak = open(BAK, 'rb').read() if os.path.exists(BAK) else b''
    # 本轮第一次追加时，块首带了一个**空行分隔** ⇒ head 比旧文件多 1 B 的 '\n'
    # ⇒ 判据：旧文件必须是 head 的**前缀**，且多出来的部分**只能是换行**。
    extra = head_now[len(bak):] if bak and head_now.startswith(bak) else b'<MISMATCH>'
    r1 = bool(bak) and head_now.startswith(bak) and extra in (b'', b'\n')
    res.append(('R1_old_prefix_byte_identical', r1,
                'head=%d B backup=%d B extra=%r' % (len(head_now), len(bak), extra)))

    # R2 reviewer 点名的三类
    p2 = ['.tmp_recover_app/_app157_write_status.py', '.tmp_new_backlog.py',
          'results/app/_app048_diag_scan.py']
    ig2 = ignored(p2)
    r2 = len(ig2) == len(p2)
    res.append(('R2_named_temp_ignored', r2, 'ignored=%d/%d %s'
                % (len(ig2), len(p2), sorted(ig2))))

    # R3 §249 敏感件
    p3 = ['results/app/app155_desens_ground_truth.json',
          'results/app/_dead_session_think_dump.txt',
          'results/app/app120_accept_v11_devswitch.json',
          'results/app/app155_desens_verify.json',
          'results/app/app158_idxmap.json']
    ig3 = ignored(p3)
    r3 = len(ig3) == len(p3)
    res.append(('R3_sensitive_ignored', r3, 'ignored=%d/%d' % (len(ig3), len(p3))))

    # R4 放行清单必须全部可见
    desens = json.load(open(DESENS, encoding='utf-8'))
    keep = sorted(p for p, v in desens['per_file'].items() if v.get('status') == 'CLEAN')
    cross = json.load(open(CROSS, encoding='utf-8'))
    keep += sorted(cross['cross_module_untracked'].keys())
    ig4 = ignored(keep)
    r4 = (len(ig4) == 0)
    res.append(('R4_keep_visible', r4, 'hidden=%d/%d %s'
                % (len(ig4), len(keep), sorted(ig4)[:5])))

    # R5 ASR 模块引用的那个必须可见
    asr = 'results/app/app120_asr_3mat_NPU.json'
    ig5 = ignored([asr])
    r5 = (len(ig5) == 0)
    res.append(('R5_asr_module_ref_visible', r5, 'hidden=%s' % sorted(ig5)))

    ok = all(r[1] for r in res)
    for n, o, d in res:
        print('  %-34s %s  %s' % (n, 'PASS' if o else 'FAIL', d))
    print('ALL =', 'PASS' if ok else 'FAIL')
    return 0 if ok else 1


if __name__ == '__main__':
    sys.exit(main())
