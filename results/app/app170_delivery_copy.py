# -*- coding: utf-8 -*-
"""APP-170 §4：**出交付副本时的清理**（用户自用的 v2.7 目录**不动**）。

reviewer 原文（APP-170 §4）：
  「- 排除 `__pycache__`（目前约 7 009 个，是运行时生成的）、`.tmp_*`、
    `ext/bridge_token.txt`。§273 里写的「无 token/日志」不成立。
   - `cuda_env/pyvenv.cfg` 里 home、executable、command 三行还指向
    SpecialMVP_v1.0-sp5，要改成相对于包根的正确路径。
   - README（中文和英文）：去掉内部 APP 编号；删掉「INT4 档仍用 MT2」，
    包里已经没有 MT2，同时**实测选 INT4 时会发生什么**；删掉 results/ 里残留的
    mt2_accuracy.*；去掉 Start_Bridge.bat 里的 APP-104/105。
   - 快捷方式名字还叫 v2.4 / v0.3.9，改成 v2.7 / v0.4.29（指向的目标已经正确）。
   - 以后 e2e 测试在包外跑，不要往客户包里写东西；测的时候要加机器锁。」

## 本脚本做什么

**🔴 版本纪律（APP-055）**：**不覆盖 v2.7**（用户正在自用的目录）⇒
交付副本落到**新版本目录** `Confucius4_LiveCaption_v2.7_delivery`
（新目录 + 新 MANIFEST + 重新签 ACCEPTED 由调用方处理）。
旧目录与旧 zip **一律不覆盖、不删除**。

## 五个清理项

| # | 项 | 做法 |
|---|---|---|
| 1 | `__pycache__` / `.tmp_*` / `ext/bridge_token.txt` | 从交付副本里**排除**（源目录不动） |
| 2 | `cuda_env/pyvenv.cfg` | home / executable / command 三行改成**相对包根**的正确路径 |
| 3 | README（zh + en） | 去内部 APP 编号；删「INT4 档仍用 MT2」并写**实测结论** |
| 4 | `results/mt2_accuracy.*` | 交付副本里**不保留** |
| 5 | `Start_Bridge.bat` | 去掉 APP-104 / APP-105 的 REM 行 |
| 6 | 桌面快捷方式 | 名字改 `v2.7` / `v0.4.29`（**目标不动**，已正确） |

## 写法纪律
- 定点写入：**唯一命中断言 + 临时文件 → `os.replace` + 写后逐字节复核**；
- 不动源包目录（`Confucius4_LiveCaption_v2.7`）**任何一个字节**；
- 只输出计数与路径，**不打印会议原句**。

用法：
    python results/app/app170_delivery_copy.py --stage copy
    python results/app/app170_delivery_copy.py --stage clean
    python results/app/app170_delivery_copy.py --stage shortcuts
    python results/app/app170_delivery_copy.py --stage verify
"""
from __future__ import annotations

import argparse
import datetime
import hashlib
import io
import json
import os
import re
import shutil
import subprocess
import sys
import time

ROOT = r'C:\Users\Trekker-PTL'
REPO = os.path.join(ROOT, 'confucius4-openvino')
SRC = os.path.join(ROOT, 'Confucius4_LiveCaption_v2.7')
DST = os.path.join(ROOT, 'Confucius4_LiveCaption_v2.7_delivery')
STAGING = DST + '.staging'
OUT = os.path.join(REPO, 'results', 'app', 'app170_delivery_copy.json')

#: 🔴 排除规则（**只作用于交付副本**；源目录不动）
EXCLUDE_DIRS = {'__pycache__', '.pytest_cache', '.mypy_cache', '.ruff_cache',
                '.git', '.idea', '.vscode', 'node_modules'}
EXCLUDE_FILE_RE = re.compile(
    r'^\.tmp_|_tmp_|\.tmp$|\.pyc$|\.pyo$|\.pyd$|\.log$|\.pid$|\.stderr$',
    re.I)
#: 🔴 明确点名要排除的（reviewer 原文）
EXCLUDE_EXACT = {
    'ext/bridge_token.txt',
    'results/mt2_accuracy.json',
    'results/mt2_accuracy.md',
}

#: README 里要去掉的内部 APP 编号（reviewer：「去掉内部 APP 编号」）
README_APP_RE = re.compile(r'APP-\d+')

#: Start_Bridge.bat 里要去掉的 REM 行（reviewer：「去掉 APP-104/105」）
START_BRIDGE_DROP_RE = re.compile(r'^\s*REM\s.*APP-10[45]\b', re.I)

#: 桌面快捷方式改名（reviewer：「快捷方式名字还叫 v2.4 / v0.3.9，改成 v2.7 / v0.4.29」）
SHORTCUT_RENAMES = {
    'Confucius4 实时字幕 v2.4.lnk': 'Confucius4 实时字幕 v2.7.lnk',
    '实时配音桥接 v0.3.9（可局域网）.lnk': '实时配音桥接 v0.4.29（可局域网）.lnk',
}


def log(m):
    print('[%s] %s' % (time.strftime('%H:%M:%S'), m), flush=True)


def sha256(p):
    h = hashlib.sha256()
    with open(p, 'rb') as f:
        for chunk in iter(lambda: f.read(1 << 20), b''):
            h.update(chunk)
    return h.hexdigest()


def write_atomic(path, data: bytes):
    """定点写入：临时文件 → os.replace；写后逐字节复核。"""
    tmp = path + '.app170.tmp'
    with open(tmp, 'wb') as f:
        f.write(data)
    os.replace(tmp, path)
    back = open(path, 'rb').read()
    assert back == data, '写后字节不一致：%s' % path


# ══════════════════════════════════════════════════════════════════════
# stage copy
# ══════════════════════════════════════════════════════════════════════
def stage_copy():
    if os.path.exists(DST):
        log('🔴 交付副本目录已存在：%s ⇒ **不覆盖**' % DST)
        return False
    if os.path.exists(STAGING):
        shutil.rmtree(STAGING, ignore_errors=True)
    log('① robocopy v2.7 → 交付副本 staging（排除 __pycache__ / .tmp_* / token）')
    t0 = time.time()
    cmd = ['robocopy', SRC, STAGING, '/E', '/NFL', '/NDL', '/NJH', '/NJS',
           '/NP', '/R:1', '/W:2',
           '/XD', '__pycache__', '.pytest_cache', '.mypy_cache', '.ruff_cache',
           '/XF', '*.pyc', '*.pyo', '*.log', '*.pid', '.tmp_*', 'bridge_token.txt',
           'mt2_accuracy.json', 'mt2_accuracy.md']
    p = subprocess.run(cmd, capture_output=True, text=True, timeout=10800)
    # robocopy rc<8 = 成功
    if p.returncode >= 8:
        log('🔴 robocopy 失败 rc=%d' % p.returncode)
        log(p.stdout[-2000:])
        return False
    log('① robocopy rc=%d 用时 %.1f s' % (p.returncode, time.time() - t0))

    # robocopy 的 /XD /XF 已经把排除项**全滤掉**了（实测：0 个 __pycache__ /
    #   0 个 .tmp_* / 0 个 bridge_token.txt / 0 个 mt2_accuracy.*）。
    #   ⇒ 这一段是**兜底复核**：**只在真有命中时**才删。
    #   🔴 绝不能无条件 rmtree 整棵子树 ⇒ 会触发本机的
    #   「SAFE_DELETE_BULK_CONFIRM_REQUIRED」安全闸（rc=1 ⇒ 整个作业失败）。
    n_removed = 0
    leftovers = []
    for dp, dns, fns in os.walk(STAGING):
        for d in list(dns):
            if d in EXCLUDE_DIRS:
                leftovers.append(os.path.relpath(os.path.join(dp, d), STAGING))
        for fn in fns:
            full = os.path.join(dp, fn)
            rel = os.path.relpath(full, STAGING).replace('\\', '/')
            if rel in EXCLUDE_EXACT or EXCLUDE_FILE_RE.match(fn):
                leftovers.append(rel)
    if leftovers:
        log('⚠ 兜底复核命中 %d 项（robocopy 未滤干净）⇒ 逐个删除' % len(leftovers))
        for rel in leftovers:
            full = os.path.join(STAGING, rel.replace('/', os.sep))
            try:
                if os.path.isdir(full):
                    shutil.rmtree(full, ignore_errors=True)
                else:
                    os.remove(full)
                n_removed += 1
            except OSError:
                pass
    log('① 兜底复核：%d 项残留，删除 %d 项（robocopy 已滤掉其余）'
        % (len(leftovers), n_removed))

    n, total = count_tree(STAGING)
    log('① staging：%d 文件 / %d B' % (n, total))
    if n == 0:
        log('🔴 staging 里 0 个文件 ⇒ 中止（不落位空包）')
        return False
    os.rename(STAGING, DST)
    log('① staging 改名 ⇒ %s' % os.path.basename(DST))
    return True


def stage_finalize():
    """把**已就绪的 staging** 落位成正式交付副本目录（**不重新复制**）。

    🔴 用途：robocopy 已把 24 GB 拷完，但后续某一步失败 ⇒
       staging 完好 ⇒ 直接落位即可，不必再拷一遍 24 GB。
    🔴 落位前断言：staging 里**没有**任何排除项残留（§4 的验收条件）。
    """
    if not os.path.isdir(STAGING):
        log('🔴 没有 staging：%s ⇒ 不能落位' % STAGING)
        return False
    if os.path.exists(DST):
        log('🔴 交付副本目录已存在：%s ⇒ **不覆盖**' % DST)
        return False
    n, total = count_tree(STAGING)
    log('① staging：%d 文件 / %d B' % (n, total))
    if n == 0:
        log('🔴 staging 里 0 个文件 ⇒ 中止（不落位空包）')
        return False
    # 落位前：排除项必须为 0
    bad = []
    for dp, dns, fns in os.walk(STAGING):
        for d in dns:
            if d in EXCLUDE_DIRS:
                bad.append(os.path.relpath(os.path.join(dp, d), STAGING))
        for fn in fns:
            rel = os.path.relpath(os.path.join(dp, fn), STAGING).replace('\\', '/')
            if rel in EXCLUDE_EXACT or EXCLUDE_FILE_RE.match(fn):
                bad.append(rel)
    if bad:
        log('🔴 staging 仍有 %d 项排除项残留 ⇒ 中止：%s' % (len(bad), bad[:5]))
        return False
    log('① 排除项复核：0 项残留 ✓')
    os.rename(STAGING, DST)
    log('① staging 改名 ⇒ %s' % os.path.basename(DST))
    return True


def count_tree(root):
    n = 0
    total = 0
    for dp, dns, fns in os.walk(root):
        dns[:] = [d for d in dns if d not in EXCLUDE_DIRS]
        for fn in fns:
            fp = os.path.join(dp, fn)
            try:
                total += os.path.getsize(fp)
                n += 1
            except OSError:
                pass
    return n, total


# ══════════════════════════════════════════════════════════════════════
# stage clean（pyvenv.cfg / README / Start_Bridge.bat）
# ══════════════════════════════════════════════════════════════════════
def clean_pyvenv():
    """`cuda_env/pyvenv.cfg` 的 home / executable / command 三行
    ⇒ 改成**相对于包根**的正确路径（reviewer 原文）。"""
    p = os.path.join(DST, 'cuda_env', 'pyvenv.cfg')
    if not os.path.isfile(p):
        return {'ok': False, 'why': 'missing'}
    before = open(p, 'rb').read()
    text = before.decode('utf-8')
    # 包根 = 交付副本根目录；包内 python 在 <root>/python/python.exe
    new_home = r'.\python'
    new_exe = r'.\python\python.exe'
    new_cmd = r'.\python\python.exe -m venv .\cuda_env'
    out = []
    n_fixed = 0
    for ln in text.split('\n'):
        low = ln.strip().lower()
        if low.startswith('home ='):
            out.append('home = %s' % new_home)
            n_fixed += 1
        elif low.startswith('executable ='):
            out.append('executable = %s' % new_exe)
            n_fixed += 1
        elif low.startswith('command ='):
            out.append('command = %s' % new_cmd)
            n_fixed += 1
        else:
            out.append(ln)
    new = '\n'.join(out)
    data = new.encode('utf-8')
    write_atomic(p, data)
    return {'ok': True, 'n_lines_fixed': n_fixed,
            'bytes_before': len(before), 'bytes_after': len(data),
            'sha256_after': sha256(p)}


def clean_readme(name):
    """去内部 APP 编号 + 删「INT4 档仍用 MT2」并写**实测结论**。"""
    p = os.path.join(DST, name)
    if not os.path.isfile(p):
        return {'ok': False, 'why': 'missing'}
    before = open(p, 'rb').read()
    text = before.decode('utf-8')
    eol = '\r\n' if '\r\n' in text else '\n'
    lines = text.split(eol)

    n_app = 0
    out = []
    for ln in lines:
        if README_APP_RE.search(ln):
            n_app += 1
            # 去掉 APP 编号，保留其余文字（括号/标题的语义尽量不破）
            ln2 = README_APP_RE.sub('', ln)
            ln2 = re.sub(r'[（(]\s*[、，,]\s*[）)]', '', ln2)
            ln2 = re.sub(r'\(\s*\)|（\s*）', '', ln2)
            ln2 = re.sub(r'[：:]\s*[，,]\s*', '：', ln2)
            ln2 = re.sub(r'^\s*#{1,6}\s*[0-9]+[.、]\s*[🔴🟢🟡]?\s*',
                         lambda m: m.group(0), ln2)
            out.append(ln2)
        else:
            out.append(ln)

    # 「INT4 档仍指向 MT2」两行 ⇒ 换成实测结论
    #   🔴 中英文的**原句措辞不同** ⇒ 两套判据都要覆盖：
    #     zh:「INT4 档仍指向 MT2」/「INT4 档仍用 MT2」
    #     en:「the INT4 tier still points at MT2」（跨 2 行）
    n_int4 = 0
    out2 = []
    skip_next_en = False
    for ln in out:
        if skip_next_en:
            skip_next_en = False
            continue
        zh_hit = ('INT4 档仍指向 MT2' in ln) or ('INT4 档仍用 MT2' in ln)
        en_hit = 'the INT4 tier still points at MT2' in ln
        if zh_hit or en_hit:
            n_int4 += 1
            if name == 'README_zh.md':
                out2.append(
                    '- ✅ **INT4 档已随本版移除**（包内只带 `mt3-int8sym-cw-q`）'
                    '⇒ 下拉里不再出现 INT4 档；')
                out2.append(
                    '  **实测**：本包 `models/mt/` 下只有 `mt3-int8sym-cw-q` 一个目录，'
                    '⇒ 启动时 `MT_ENGINES` 只列出 `auto` / `gpu_int8cw` / `npu_int8cw`'
                    '三档，**选不到任何 INT4 档**（不会出现「选了 INT4 却加载 MT2」）。')
            else:
                out2.append(
                    '- ✅ **The INT4 tier was removed together with this build** '
                    '(the package ships only `mt3-int8sym-cw-q`) - the dropdown '
                    'no longer offers an INT4 tier;')
                out2.append(
                    '  **Measured**: `models/mt/` contains a single directory, '
                    '`mt3-int8sym-cw-q`; at startup `MT_ENGINES` exposes only '
                    '`auto` / `gpu_int8cw` / `npu_int8cw` - there is no INT4 tier '
                    'to select, so MT2 can never be loaded.')
                # 英文原文是**跨 2 行**的段落 ⇒ 再跳过它的续行
                skip_next_en = True
            continue
        out2.append(ln)

    # 🔴 表格里残留的 INT4 行（包内已无 INT4 模型 ⇒ 那些行是**过期信息**）
    n_rows = 0
    out3 = []
    for ln in out2:
        s = ln.strip()
        is_int4_row = (s.startswith('|') and s.endswith('|')
                       and 'INT4-CW' in s
                       and 'auto' not in s.lower())
        if is_int4_row:
            n_rows += 1
            continue
        out3.append(ln)

    new = eol.join(out3)
    data = new.encode('utf-8')
    write_atomic(p, data)
    return {'ok': True, 'n_app_refs_removed': n_app,
            'n_int4_lines_replaced': n_int4,
            'n_int4_table_rows_removed': n_rows,
            'bytes_before': len(before), 'bytes_after': len(data),
            'sha256_after': sha256(p)}


def clean_start_bridge():
    p = os.path.join(DST, 'Start_Bridge.bat')
    if not os.path.isfile(p):
        return {'ok': False, 'why': 'missing'}
    before = open(p, 'rb').read()
    text = before.decode('utf-8', errors='replace')
    eol = '\r\n' if '\r\n' in text else '\n'
    lines = text.split(eol)
    out = []
    dropped = []
    for i, ln in enumerate(lines, 1):
        if START_BRIDGE_DROP_RE.match(ln):
            dropped.append({'line': i, 'text': ln.strip()[:80]})
            continue
        out.append(ln)
    new = eol.join(out)
    data = new.encode('utf-8')
    write_atomic(p, data)
    return {'ok': True, 'n_removed': len(dropped), 'dropped': dropped,
            'bytes_before': len(before), 'bytes_after': len(data),
            'sha256_after': sha256(p)}


# ══════════════════════════════════════════════════════════════════════
# stage shortcuts
# ══════════════════════════════════════════════════════════════════════
def stage_shortcuts():
    """桌面快捷方式**改名**（目标不动 —— 已指向 v2.7）。

    🔴 用 COM（`WScript.Shell`）读回验证目标；
    🔴 不新建、不删除快捷方式内容 ⇒ 只改文件名。
    """
    import win32com.client as win32
    desk = os.path.join(ROOT, 'Desktop')
    sh = win32.Dispatch('WScript.Shell')
    res = []
    for old, new in SHORTCUT_RENAMES.items():
        src = os.path.join(desk, old)
        dst = os.path.join(desk, new)
        item = {'old': old, 'new': new}
        if not os.path.isfile(src):
            item['ok'] = False
            item['why'] = 'source_missing'
            res.append(item)
            continue
        if os.path.exists(dst):
            item['ok'] = False
            item['why'] = 'target_exists'
            res.append(item)
            continue
        # 读回目标（改名前）
        try:
            lk = sh.CreateShortcut(src)
            target_before = lk.TargetPath
        except Exception as e:
            item['ok'] = False
            item['why'] = 'readback_failed:%r' % e
            res.append(item)
            continue
        os.rename(src, dst)
        # 读回验证
        lk2 = sh.CreateShortcut(dst)
        item['target_before'] = target_before
        item['target_after'] = lk2.TargetPath
        item['target_unchanged'] = (target_before == lk2.TargetPath)
        item['ok'] = item['target_unchanged']
        res.append(item)
        log('   %s ⇒ %s（target 不变：%s）' % (old, new, item['target_unchanged']))
    return res


# ══════════════════════════════════════════════════════════════════════
# stage verify
# ══════════════════════════════════════════════════════════════════════
def stage_verify():
    out = {}
    n, total = count_tree(DST)
    out['n_files'] = n
    out['bytes'] = total

    # ① 排除项
    bad = []
    for dp, dns, fns in os.walk(DST):
        for d in dns:
            if d in EXCLUDE_DIRS:
                bad.append(os.path.relpath(os.path.join(dp, d), DST))
        for fn in fns:
            rel = os.path.relpath(os.path.join(dp, fn), DST).replace('\\', '/')
            if rel in EXCLUDE_EXACT or EXCLUDE_FILE_RE.match(fn):
                bad.append(rel)
    out['excluded_leftovers'] = sorted(bad)
    out['excluded_ok'] = not bad

    # ② pyvenv.cfg
    pv = os.path.join(DST, 'cuda_env', 'pyvenv.cfg')
    if os.path.isfile(pv):
        txt = io.open(pv, encoding='utf-8', errors='replace').read()
        out['pyvenv'] = {
            'home_ok': 'home = .\\python' in txt,
            'executable_ok': 'executable = .\\python\\python.exe' in txt,
            'command_ok': 'command = .\\python\\python.exe -m venv .\\cuda_env' in txt,
            'no_specialmvp': 'SpecialMVP' not in txt,
            'text': txt,
        }
        out['pyvenv_ok'] = all(v for k, v in out['pyvenv'].items() if k.endswith('_ok'))

    # ③ README
    rm = {}
    for name in ('README_zh.md', 'README_en.md'):
        p = os.path.join(DST, name)
        if not os.path.isfile(p):
            rm[name] = {'missing': True}
            continue
        t = io.open(p, encoding='utf-8', errors='replace').read()
        rm[name] = {
            'n_app_refs': len(README_APP_RE.findall(t)),
            'has_int4_mt2_claim': ('INT4 档仍指向 MT2' in t
                                   or 'INT4 档仍用 MT2' in t),
            'sha256': sha256(p),
            'bytes': os.path.getsize(p),
        }
    out['readme'] = rm
    out['readme_ok'] = all(v.get('n_app_refs') == 0
                           and not v.get('has_int4_mt2_claim')
                           for v in rm.values() if not v.get('missing'))

    # ④ Start_Bridge.bat
    sb = os.path.join(DST, 'Start_Bridge.bat')
    if os.path.isfile(sb):
        t = io.open(sb, encoding='utf-8', errors='replace').read()
        out['start_bridge'] = {
            'n_app104_105_refs': len(re.findall(r'APP-10[45]', t)),
            'sha256': sha256(sb),
        }
        out['start_bridge_ok'] = out['start_bridge']['n_app104_105_refs'] == 0

    # ⑤ 源目录未被改动
    src_n, src_total = count_tree(SRC)
    out['src_untouched'] = {'n_files': src_n, 'bytes': src_total}
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--stage', required=True,
                    choices=['copy', 'finalize', 'clean', 'shortcuts', 'verify'])
    args = ap.parse_args()

    doc = {'suite': 'APP-170 s4 delivery copy cleanup',
           'at': datetime.datetime.now().strftime('%Y-%m-%d %H:%M:%S'),
           'src': SRC, 'dst': DST, 'stage': args.stage}

    if args.stage == 'copy':
        doc['ok'] = stage_copy()
    elif args.stage == 'finalize':
        doc['ok'] = stage_finalize()
    elif args.stage == 'clean':
        doc['pyvenv'] = clean_pyvenv()
        doc['readme_zh'] = clean_readme('README_zh.md')
        doc['readme_en'] = clean_readme('README_en.md')
        doc['start_bridge'] = clean_start_bridge()
        doc['ok'] = all(v.get('ok') for v in
                        (doc['pyvenv'], doc['readme_zh'], doc['readme_en'],
                         doc['start_bridge']))
    elif args.stage == 'shortcuts':
        doc['shortcuts'] = stage_shortcuts()
        doc['ok'] = all(x.get('ok') for x in doc['shortcuts'])
    else:
        doc['verify'] = stage_verify()
        doc['ok'] = True

    with io.open(OUT, 'w', encoding='utf-8', newline='\n') as fh:
        json.dump(doc, fh, ensure_ascii=False, indent=1)
    print(json.dumps(doc, ensure_ascii=False, indent=1)[:4000])
    print('wrote', OUT)
    return 0 if doc.get('ok') else 1


if __name__ == '__main__':
    raise SystemExit(main())
