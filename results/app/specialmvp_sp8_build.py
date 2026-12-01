# -*- coding: utf-8 -*-
"""SpecialMVP **v1.0-sp8** 构建：sp7 只读基线 → 全新目录，修 APP-163 §1/§2/§3/§4。

reviewer（APP-163 §5）：
  「不要发 sp7。修完 1–4 后出 SpecialMVP **sp8**，并按新门禁验：
    包外路径隔离解压，--check，App CLI 60 s CUDA 配音 n_error=0。」

## 本脚本做的事

  ① robocopy sp7 → sp8（**只读基线**；旧目录/旧 zip 不覆盖不删）
  ② 把 APP-163 的**定点补丁**应用到 sp8 的三个文件
     （`app/tts_worker.py` / `app/tts_cuda.py` / `app/live_caption_app.py`）
     ⇒ 之后断言它们与**开发树**逐字节相同（定点替换 ⇒ 结果等价）
  ③ `cuda_env/pyvenv.cfg` 改指 **sp8 自己的包根**（换目录时由运行期
     `_fix_pyvenv_cfg()` 自愈）
  ④ APP-163 §4：清掉**开发机路径**
     （`app/MANIFEST.json` / `ext/USER_GUIDE.md` / `cuda_env/Scripts/activate*`
       / `cuda_env/Scripts/numba` / pip 的 `direct_url.json`）
  ⑤ `release.json` / README 版本号 → 1.0-sp8
  ⑥ **闸门**（全部必须 PASS，否则**零改动退出**）

## 纪律

- sp7 / sp5 / 旧 zip 一律只读；
- 文本/JSON 改写走「备份 → 真不变量 → tmp→os.replace → 逐字复核」；
- 不取 MACHINE_LOCK（本脚本纯静态包内容工作；设备验收在**另一个**脚本里做）；
- 不签 ACCEPTED（等 §5 的隔离验证通过后另签）。
"""
from __future__ import annotations

import ctypes
import importlib.util
import io
import json
import os
import shutil
import subprocess
import sys
import time
from datetime import datetime

HOME = 'C:/Users/Trekker-PTL'
REPO = HOME + '/confucius4-openvino'
SP7 = HOME + '/Confucius4_LiveCaption_SpecialMVP_v1.0-sp7'
SP8 = HOME + '/Confucius4_LiveCaption_SpecialMVP_v1.0-sp8'
VERSION = '1.0-sp8'
BUILD_JSON = REPO + '/results/app/specialmvp_sp8_build.json'
DEV = REPO + '/live_caption'
HEAD = subprocess.check_output(['git', '-C', REPO, 'rev-parse', 'HEAD'],
                               text=True).strip()
NOW = datetime.now().strftime('%Y-%m-%d %H:%M:%S')

# ── 开发机根（§4 要清掉的）────────────────────────────────────────
DEV_ROOTS = ['C:\\Users\\Trekker-PTL', 'C:/Users/Trekker-PTL']

gates = []


def gate(name, ok, detail=''):
    gates.append({'name': name, 'pass': bool(ok), 'detail': str(detail)})
    print('  [%s] %s %s' % ('PASS' if ok else 'FAIL', name, detail))
    if not ok:
        raise AssertionError('GATE FAILED: ' + name + ' / ' + str(detail))


def free_gib():
    v = ctypes.c_ulonglong(0)
    ctypes.windll.kernel32.GetDiskFreeSpaceExW(
        ctypes.c_wchar_p(HOME), ctypes.byref(v), None, None)
    return v.value / 1024 ** 3


def atomic_write(path, data: bytes):
    tmp = path + '.tmp_sp8'
    with open(tmp, 'wb') as f:
        f.write(data)
    os.replace(tmp, path)
    assert io.open(path, 'rb').read() == data, 'write-back mismatch: ' + path


def sub_text(rel, pairs, base=SP8, resume=False):
    """精确字符串替换：**按位置**切片替换（不是 str.replace 的全局替换）。

    🔴 为什么不用 `str.replace`：
      ① `str.replace` 会替换**所有**出现处 ⇒ 计数判据只保证「命中 n 次」，
         不能保证「换的就是要换的那几处」；
      ② **还原式反推**用 `str.replace` 在两条规则的替换文本互为前缀时
         （如 <包根>\ext\extension 与 <包根>\ext\extension\）
         会错位 ⇒ **假 FAIL**（本轮真实踩到）。
      ⇒ 改为**先在原文上定位、再按位置切片替换**：
         改动**只**发生在指定位置 ⇒ 还原式复核逐字成立（可证），
         且「换错地方」在结构上不可能发生。

    硬规则：
      · 每条规则的命中数必须**恰好** n（续跑时：old 命中 0 且 new 命中 n ⇒ 已应用）；
      · 编辑区间**互不重叠**；
      · 行数与 CRLF 数不变；
      · 还原式复核：把编辑按原位换回 ⇒ 逐字节等于原文。
    """
    p = os.path.join(base, rel)
    old = io.open(p, 'rb').read()
    text = old.decode('utf-8')

    edits = []          # (start, end, replacement, rule_idx)
    n_applied = 0
    n_skipped = 0
    for ri, (a, b, n) in enumerate(pairs):
        idxs = []
        st = 0
        while True:
            i = text.find(a, st)
            if i < 0:
                break
            idxs.append(i)
            st = i + len(a)
        # 🔴 续跑判定用 `>= n`（不是 `== n`）：两条规则的**替换文本可能互为前缀**
        #   （`<包根>\ext\extension` 与 `<包根>\ext\extension\`）
        #   ⇒ 精确相等会把「已应用」误判成「未应用」⇒ 假 FAIL。
        #   ⇒ 最终由 G4「文件里无开发机路径」把关（真没清干净照样红）。
        if not idxs and resume and text.count(b) >= n:
            n_skipped += 1
            continue
        assert len(idxs) == n, '%s: rule %d hit %d, expect %d :: %r' % (
            rel, ri + 1, len(idxs), n, a[:60])
        for i in idxs:
            edits.append((i, i + len(a), b, ri))
        n_applied += 1

    if not edits:
        return {'file': rel, 'bytes': len(text.encode('utf-8')),
                'rules': len(pairs), 'applied': 0, 'already_applied': n_skipped,
                'restore_ok': True, 'changed': False}

    edits.sort()
    for k in range(1, len(edits)):
        assert edits[k][0] >= edits[k - 1][1],             '%s: overlapping edits at %d/%d' % (rel, edits[k - 1][0], edits[k][0])

    # 按位置拼接
    out = []
    last = 0
    for s0, e0, rep, ri in edits:
        out.append(text[last:s0])
        out.append(rep)
        last = e0
    out.append(text[last:])
    new = ''.join(out)

    # 还原式复核：把编辑按原位换回 ⇒ 必须逐字节等于原文
    back = []
    last = 0
    for s0, e0, rep, ri in edits:
        back.append(text[last:s0])
        back.append(text[s0:e0])
        last = e0
    back.append(text[last:])
    assert ''.join(back) == text, rel + ': restore != original'

    # 硬规则：行数、CRLF 数不变；每条规则的替换文本至少出现 n 次
    assert len(new.splitlines(keepends=True)) == len(text.splitlines(keepends=True)), \
        rel + ': line count changed'
    assert new.count('\r\n') == text.count('\r\n'), rel + ': CRLF changed'
    for ri, (a, b, n) in enumerate(pairs):
        assert new.count(b) >= n, '%s: rule %d replacement missing' % (rel, ri + 1)

    atomic_write(p, new.encode('utf-8'))
    return {'file': rel, 'bytes': len(new.encode('utf-8')),
            'rules': len(pairs), 'applied': n_applied,
            'already_applied': n_skipped, 'restore_ok': True, 'changed': True}


def load_mod(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    m = importlib.util.module_from_spec(spec)
    sys.modules[name] = m
    spec.loader.exec_module(m)
    return m


# ══════════════════════════════════════════════════════════════════
def apply_patches(resume=False):
    """把 APP-163 的定点补丁应用到 sp8 的三个文件。

    🔴 用的是**与开发树完全相同**的补丁表（从补丁脚本 import）
      ⇒ 施于 sp8 副本后，必须与开发树**逐字节相同**（这就是"定点替换 ⇒ 等价"）。
    🔴 `--resume` 模式：若该文件**已经**与开发树逐字节相同 ⇒ 跳过（幂等续跑）。
    """
    lim = load_mod('_app163_patch_telemetry_limiter',
                   REPO + '/results/app/_app163_patch_telemetry_limiter.py')
    cuda = load_mod('_app163_patch_cuda_and_check',
                    REPO + '/results/app/_app163_patch_cuda_and_check.py')
    plan = [
        ('app/tts_worker.py', lim.PATCHES),
        ('app/tts_cuda.py', cuda.CUDA_PATCHES),
        ('app/live_caption_app.py', cuda.APP_PATCHES),
    ]
    out = []
    for rel, patches in plan:
        p = os.path.join(SP8, rel)
        dev = io.open(os.path.join(DEV, os.path.basename(rel)), 'rb').read()
        if resume and io.open(p, 'rb').read() == dev:
            print('   跳过 %-28s（已与开发树逐字节相同）' % rel)
            out.append({'file': rel, 'bytes': len(dev), 'n_patches': 0,
                        'restore_ok': True, 'identical_to_dev_tree': True,
                        'skipped_already_applied': True})
            continue
        orig = io.open(p, 'rb').read()
        txt = orig.decode('utf-8')
        # 🔴 补丁表里的片段有 bytes（CRLF 目标）与 str 两种形态
        #   ⇒ 统一成 **str** 再在解码后的文本上做替换
        #   （bytes 片段 decode 后与文本里的 '\r\n' 完全等价 ⇒ 语义不变）。
        norm = []
        for a, b in patches:
            if isinstance(a, bytes):
                a = a.decode('utf-8')
            if isinstance(b, bytes):
                b = b.decode('utf-8')
            norm.append((a, b))
        cur = txt
        for a, b in norm:
            cnt = cur.count(a)
            assert cnt == 1, '%s: patch hit %d (expect 1): %r' % (rel, cnt, a[:60])
            cur = cur.replace(a, b, 1)
        # 还原式复核
        back = cur
        for a, b in reversed(norm):
            assert back.count(b) == 1, '%s: restore hit anomaly' % rel
            back = back.replace(b, a, 1)
        assert back == txt, rel + ': restore != original'
        atomic_write(p, cur.encode('utf-8'))
        # ⇒ 与开发树逐字节相同（最强的等价判据）
        same = (io.open(p, 'rb').read() == dev)
        out.append({'file': rel, 'bytes': len(cur.encode('utf-8')),
                    'n_patches': len(norm), 'restore_ok': True,
                    'identical_to_dev_tree': same})
        print('   补丁 %-28s %d 条 ⇒ 与开发树逐字节相同：%s'
              % (rel, len(norm), same))
        assert same, rel + ': sp8 copy != dev tree after patches'
    return out


# ══════════════════════════════════════════════════════════════════
def clean_manifest():
    """APP-163 §4：清掉 `app/MANIFEST.json` 里的**开发机路径**。

    口径：`source_path` 改为**包内相对路径**（`models\\<key>\\<file>`），
    `source_root` → `.`（包根），`pkg_models_root` → `models`（包内相对）。
    ⇒ 客户机上看到的都是**包内路径**，不含任何开发机布局。
    """
    rel = 'app/MANIFEST.json'
    p = os.path.join(SP8, rel)
    old_text = io.open(p, encoding='utf-8').read()
    old_obj = json.loads(old_text)
    new_obj = json.loads(old_text)

    new_obj['source_root'] = '.'
    new_obj['pkg_models_root'] = 'models'
    new_obj['created_at'] = NOW
    n_paths = 0
    for key, entry in new_obj.get('models', {}).items():
        if not isinstance(entry, dict):
            continue
        if 'source_path' in entry:
            entry['source_path'] = 'models\\' + key.replace('/', '\\')
            n_paths += 1
        for f in entry.get('files', []) or []:
            if isinstance(f, dict) and 'source_path' in f:
                f['source_path'] = ('models\\' + key.replace('/', '\\') + '\\'
                                    + f.get('name', ''))
                n_paths += 1

    new_text = json.dumps(new_obj, ensure_ascii=False, indent=1) + '\n'
    atomic_write(p, new_text.encode('utf-8'))
    back = json.loads(io.open(p, encoding='utf-8').read())
    assert back == new_obj, rel + ': read-back mismatch'
    # 真不变量：模型键集合不变
    assert set(back['models']) == set(old_obj['models']), 'model key set changed'
    # 复核：文件里不再有开发机根
    txt = io.open(p, encoding='utf-8').read()
    for r in DEV_ROOTS:
        assert r not in txt, rel + ': dev root still present: ' + r
    return {'file': rel, 'n_source_path_rewritten': n_paths,
            'bytes': len(new_text.encode('utf-8'))}


def clean_guides(resume=False):
    """APP-163 §4：`ext/USER_GUIDE.md` 里的开发机路径 → 包内相对路径。"""
    rel = 'ext/USER_GUIDE.md'
    # 🔴 定位要点：两条规则的原文**互为前缀**
    #   （`…\live_dub_ext\extension` 与 `…\live_dub_ext\extension\`）
    #   ⇒ 短的那条必须**带行上下文**（`\n…\n`）才能唯一定位，
    #     否则会同时命中两处（重叠编辑 ⇒ 被区间不重叠断言拦下）。
    pairs = [
        ('cd C:\\Users\\Trekker-PTL\\live_dub_ext',
         'cd <包根>（本包所在目录）', 1),
        ('"C:\\Users\\Trekker-PTL\\Confucius4_LiveCaption_v<版本号>\\python\\python.exe"',
         '"<包根>\\python\\python.exe"', 1),
        ('C:\\Users\\Trekker-PTL\\live_dub_ext\\extension\\',
         '<包根>\\ext\\extension\\', 1),
        ('\r\nC:\\Users\\Trekker-PTL\\live_dub_ext\\extension\r\n',
         '\r\n<包根>\\ext\\extension\r\n', 1),
        ('C:\\Users\\Trekker-PTL\\live_dub_ext\\ext\\',
         '<包根>\\ext\\', 1),
        ('C:\\Users\\Trekker-PTL\\live_dub_ext\\tools\\ext_launcher.py',
         '<包根>\\tools\\ext_launcher.py', 1),
    ]
    return sub_text(rel, pairs, resume=resume)


def clean_venv_scripts(resume=False):
    """APP-163 §4：venv 脚本里的开发机路径 → **相对脚本位置**（可搬移）。"""
    out = []
    # activate.bat：VIRTUAL_ENV 用 %~dp0..（脚本所在目录的上一级 = cuda_env）
    out.append(sub_text('cuda_env/Scripts/activate.bat', [
        ('set "VIRTUAL_ENV=C:\\Users\\Trekker-PTL\\_fq3tts_env"',
         'set "VIRTUAL_ENV=%~dp0.."', 1),
        ('set "VIRTUAL_ENV_PROMPT=(_fq3tts_env) "',
         'set "VIRTUAL_ENV_PROMPT=(cuda_env) "', 1),
    ], resume=resume))
    # activate（sh 版）：同样改成相对
    p = os.path.join(SP8, 'cuda_env/Scripts/activate')
    txt = io.open(p, encoding='utf-8', newline='').read()
    txt2 = txt.replace("C:\\Users\\Trekker-PTL\\_fq3tts_env",
                        "$(cygpath 'cuda_env')")
    if txt2 != txt:
        atomic_write(p, txt2.encode('utf-8'))
    else:
        assert resume, 'activate: no replacement (and not resume)'
    out.append({'file': 'cuda_env/Scripts/activate',
                'bytes': len(txt2.encode('utf-8'))})
    # numba：shebang 改成相对启动器
    p = os.path.join(SP8, 'cuda_env/Scripts/numba')
    txt = io.open(p, encoding='utf-8', newline='').read()
    txt2 = txt.replace('#!C:\\Users\\Trekker-PTL\\_fq3tts_env\\Scripts\\python.exe',
                       '#!../Scripts/python.exe')
    if txt2 != txt:
        atomic_write(p, txt2.encode('utf-8'))
    else:
        assert resume, 'numba: no replacement (and not resume)'
    out.append({'file': 'cuda_env/Scripts/numba',
                'bytes': len(txt2.encode('utf-8'))})
    # pip 的 direct_url.json（editable 安装的构建机路径）
    p = os.path.join(SP8, 'cuda_env/Lib/site-packages/'
                            'faster_qwen3_tts-0.5.4.dist-info/direct_url.json')
    if os.path.isfile(p):
        txt = io.open(p, encoding='utf-8', newline='').read()
        txt2 = txt.replace('file:///C:/Users/Trekker-PTL/_fq3tts_src/'
                           'faster-qwen3-tts-main', 'file:///bundled')
        if txt2 != txt:
            atomic_write(p, txt2.encode('utf-8'))
        else:
            assert resume, 'direct_url: no replacement (and not resume)'
        out.append({'file': 'cuda_env/.../direct_url.json',
                    'bytes': len(txt2.encode('utf-8'))})
    # 基础 python 的 site-packages/bin/* ：shebang 写死开发机路径
    #   （实测 `python/Lib/site-packages/bin/numba` 指向 v1.3 时代的路径）
    binroot = os.path.join(SP8, 'python', 'Lib', 'site-packages', 'bin')
    if os.path.isdir(binroot):
        for f in sorted(os.listdir(binroot)):
            p = os.path.join(binroot, f)
            if not os.path.isfile(p):
                continue
            txt = io.open(p, encoding='utf-8', newline='').read()
            if not any(r in txt for r in DEV_ROOTS):
                continue
            txt2 = txt.replace('#!C:\\Users\\Trekker-PTL\\Confucius4_LiveCaption_v1.3'
                               '\\python\\python.exe', '#!python.exe')
            assert txt2 != txt, 'bin/%s: no replacement' % f
            atomic_write(p, txt2.encode('utf-8'))
            out.append({'file': 'python/Lib/site-packages/bin/' + f,
                        'bytes': len(txt2.encode('utf-8'))})
    return out


def rewrite_pyvenv():
    """`cuda_env/pyvenv.cfg` 改指 **sp8 自己的包根**。

    🔴 换目录后由运行期 `_fix_pyvenv_cfg()` 自愈（见 APP-163 §2）；
      本次先把**随包出厂值**指对（⇒ 原地就能用）。
    """
    p = os.path.join(SP8, 'cuda_env', 'pyvenv.cfg')
    txt = io.open(p, encoding='utf-8', newline='').read()
    base_py = os.path.join(SP8, 'python', 'python.exe')
    want = {
        'home': os.path.join(SP8, 'python'),
        'executable': base_py,
        'command': '%s -m venv %s' % (base_py,
                                      os.path.join(SP8, 'cuda_env')),
    }
    out = []
    seen = set()
    for line in txt.splitlines():
        k = line.split('=', 1)[0].strip().lower()
        if k in want:
            out.append('%s = %s' % (k, want[k]))
            seen.add(k)
        else:
            out.append(line)
    for k in ('home', 'executable', 'command'):
        if k not in seen:
            out.append('%s = %s' % (k, want[k]))
    new = '\r\n'.join(out) + '\r\n'
    atomic_write(p, new.encode('utf-8'))
    return {'file': 'cuda_env/pyvenv.cfg', 'bytes': len(new.encode('utf-8'))}


def scan_dev_paths():
    """全包扫描**开发机路径**残留（§4 闸门）。"""
    ALLOW = {
        'cuda_env/pyvenv.cfg': '随包出厂值指向 sp8 自身包根；换目录时由 '
                               '运行期 _fix_pyvenv_cfg() 自愈（APP-163 §2）',
    }
    hits = {}
    for dp, dn, fn in os.walk(SP8):
        for f in fn:
            p = os.path.join(dp, f)
            rel = os.path.relpath(p, SP8).replace('\\', '/')
            if os.path.getsize(p) > 8 * 1024 * 1024:
                continue
            try:
                b = open(p, 'rb').read()
            except Exception:
                continue
            if b'\x00' in b[:4096]:
                continue
            try:
                t = b.decode('utf-8')
            except UnicodeDecodeError:
                continue
            for r in DEV_ROOTS:
                if r in t:
                    hits.setdefault(rel, []).append(r)
                    break
    return hits, ALLOW


def main():
    t0 = time.time()
    resume = '--resume' in sys.argv
    print('=== SpecialMVP %s 构建（基线 sp7，只读）%s===' %
          (VERSION, '【续跑】' if resume else ''))
    gate('G0 sp7 基线在位', os.path.isdir(SP7), SP7)
    if resume:
        gate('G0 sp8 目录已在位（续跑模式）', os.path.isdir(SP8), SP8)
    else:
        gate('G0 sp8 目标目录**不存在**（不覆盖）', not os.path.exists(SP8), SP8)
    fg = free_gib()
    gate('G0 磁盘余量 ≥ 25 GiB', fg >= 25, '%.1f GiB' % fg)

    # ① robocopy sp7 → sp8
    if resume:
        print('── ① 续跑：跳过 robocopy（目录已在位）──')
    else:
        cmd = ['robocopy', SP7.replace('/', '\\'), SP8.replace('/', '\\'), '/E',
               '/XF', '*.pyc', '/XD', '__pycache__', '/R:1', '/W:1',
               '/MT:16', '/NFL', '/NDL', '/NJH', '/NJS', '/NP']
        rc = subprocess.run(cmd, capture_output=True, text=True).returncode
        gate('G1 robocopy sp7→sp8 完成', rc < 8, 'rc=%d' % rc)

    # ② 定点补丁（APP-163 §1/§2/§3）
    print('── ② 应用 APP-163 定点补丁 ──')
    patched = apply_patches(resume=resume)
    for it in patched:
        gate('G2 %s 与开发树**逐字节相同**' % it['file'],
             it['identical_to_dev_tree'], '')

    # ③ pyvenv.cfg
    print('── ③ pyvenv.cfg 改指 sp8 包根 ──')
    pv = rewrite_pyvenv()
    pv_txt = io.open(os.path.join(SP8, 'cuda_env', 'pyvenv.cfg'),
                     encoding='utf-8', newline='').read()
    gate('G3 pyvenv.cfg 的 home 指向 sp8/python',
         ('home = ' + os.path.join(SP8, 'python')) in pv_txt, '')

    # ④ §4 开发机路径清理
    print('── ④ APP-163 §4 清开发机路径 ──')
    man = clean_manifest()
    guides = clean_guides(resume=resume)
    venvs = clean_venv_scripts(resume=resume)
    gate('G4 MANIFEST.json 无开发机路径',
         not any(r in io.open(os.path.join(SP8, 'app/MANIFEST.json'),
                               encoding='utf-8').read() for r in DEV_ROOTS), '')
    gate('G4 ext/USER_GUIDE.md 无开发机路径',
         not any(r in io.open(os.path.join(SP8, 'ext/USER_GUIDE.md'),
                               encoding='utf-8').read() for r in DEV_ROOTS), '')

    # ⑤ 版本号
    print('── ⑤ 版本号 → %s ──' % VERSION)
    rel_p = os.path.join(SP8, 'release.json')
    rel_new = json.loads(io.open(rel_p, encoding='utf-8').read())
    rel_new['version'] = VERSION
    rel_new['source_repo_head'] = HEAD
    rel_new['sp8_changes'] = [
        'APP-163 §1（BLOCKING）：app/tts_worker.py 的 _telemetry_snapshot 引用了 '
        'synth() 的局部变量 _app123_limiter ⇒ 每次调用抛 NameError ⇒ App 本体 '
        'TTS 每句都失败（sp7 诊断臂 21/21 句失败）。修法：limiter 字典作为参数'
        '传入（默认 None），三个调用点全部显式传参，不改模块级全局变量。',
        'APP-163 §2：cuda_env/pyvenv.cfg 的 home/executable/command 写死在'
        '开发机路径 ⇒ sp6 改名后连 A 机上的 sp7 都起不来、解压到客户机任意路径'
        '更坏。修法：主路不走 venv 启动器（<包根>/python/python.exe + PYTHONPATH='
        '<包根>/cuda_env/Lib/site-packages），兜底走 venv 启动器时按包根改写 '
        'pyvenv.cfg（幂等）。',
        'APP-163 §3：--check 在 CUDA 不可用时仍报「环境正常」rc=0 ⇒ 现在判失败 '
        'rc≠0 且结论不再出现「环境正常」；TTS state=error 或提交 0 句时收尾统计行'
        '显式标「TTS 未产出任何句子 ⇒ 本臂不算通过」；stdout 说写了 tts.jsonl ⇒ '
        '必须先判文件存在，否则只说「未生成」。',
        'APP-163 §4：清掉出包里的开发机路径（app/MANIFEST.json 的 source_path/'
        'source_root、ext/USER_GUIDE.md、cuda_env/Scripts/activate*、numba、'
        'pip 的 direct_url.json）；pyvenv.cfg 改指本包包根。',
        '本包基于 sp7（只读基线）；模型资产、MT3 口径、EXT 版本与 sp7 相同。',
    ]
    atomic_write(rel_p, (json.dumps(rel_new, ensure_ascii=False, indent=1)
                          + '\n').encode('utf-8'))
    gate('G5 release.json 版本 = %s' % VERSION,
         json.loads(io.open(rel_p, encoding='utf-8').read())['version'] == VERSION, '')

    edits = []
    edits.append(sub_text('README_zh.md', [('Special MVP 1.0-sp7',
                                             'Special MVP 1.0-sp8', 1)],
                          resume=resume))
    edits.append(sub_text('README_en.md', [('1.0-sp7', '1.0-sp8', 1)],
                          resume=resume))
    # 🔴 README_perftest.txt **不含版本号**（实测 0 处 '1.0-sp*'）⇒ 不做替换
    edits.append({'file': 'README_perftest.txt', 'rules': 0, 'applied': 0,
                  'note': '该文件不含版本号，无需改'})

    # ⑥ 开发机路径总闸
    print('── ⑥ 开发机路径总闸 ──')
    hits, allow = scan_dev_paths()
    bad = {k: v for k, v in hits.items() if k not in allow}
    for k in sorted(hits):
        print('     %-70s %s' % (k, '（允许：' + allow[k] + '）'
                                if k in allow else '🔴 未清'))
    gate('G6 除允许清单外**零**开发机路径残留', not bad, str(list(bad)))

    # ⑦ 只读确认旧包未动
    gate('G7 sp7 基线未被改动',
         json.loads(io.open(os.path.join(SP7, 'release.json'),
                            encoding='utf-8').read())['version'] == '1.0-sp7', '')

    n_files = 0
    n_bytes = 0
    for dp, dn, fn in os.walk(SP8):
        for f in fn:
            n_files += 1
            n_bytes += os.path.getsize(os.path.join(dp, f))

    out = {
        'verdict': 'PASS',
        'version': VERSION,
        'built_at': NOW,
        'repo_head': HEAD,
        'baseline': 'Confucius4_LiveCaption_SpecialMVP_v1.0-sp7 (read-only)',
        'free_gib_before': round(fg, 1),
        'n_files': n_files,
        'dir_bytes': n_bytes,
        'patched_files': patched,
        'manifest_clean': man,
        'guide_clean': guides,
        'venv_scripts_clean': venvs,
        'pyvenv': pv,
        'edits': edits,
        'dev_path_hits': hits,
        'dev_path_allowlist': allow,
        'gates': gates,
        'n_gate_pass': sum(1 for g in gates if g['pass']),
        'n_gate_fail': sum(1 for g in gates if not g['pass']),
        'elapsed_s': round(time.time() - t0, 1),
    }
    io.open(BUILD_JSON, 'w', encoding='utf-8').write(
        json.dumps(out, ensure_ascii=False, indent=2))
    print(json.dumps({k: v for k, v in out.items()
                      if k not in ('gates', 'patched_files', 'edits')},
                     ensure_ascii=False, indent=1))
    print('BUILD_JSON', BUILD_JSON)
    print('DONE')


if __name__ == '__main__':
    print('PID=' + str(os.getpid()), flush=True)
    main()
