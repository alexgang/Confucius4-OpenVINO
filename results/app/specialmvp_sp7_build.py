# -*- coding: utf-8 -*-
"""SpecialMVP v1.0-sp7 构建：sp6 只读基线 → 全新目录，MT2 资产整体换 MT3。

纪律：
- sp6 / sp5 / sp1.zip 一律只读，绝不覆盖、不删除、不原地修改。
- 本轮不重打 zip、不签 ACCEPTED、不取 MACHINE_LOCK（纯静态包内容工作）。
- 复制时用 /XD 排除 MT2 目录（本机安全删 shim 让「删文件」失败 ⇒ 一律不删）。
- 文本改写走「内存真不变量 + 还原式复核 + tmp→os.replace」。
- JSON 改写走结构 diff：只允许 MT 相关字段与新版本字段变化。
"""
from __future__ import annotations

import ctypes
import hashlib
import io
import json
import os
import shutil
import subprocess
import time
from datetime import datetime

HOME = 'C:/Users/Trekker-PTL'
REPO = HOME + '/confucius4-openvino'
SP6 = HOME + '/Confucius4_LiveCaption_SpecialMVP_v1.0-sp6'
SP7 = HOME + '/Confucius4_LiveCaption_SpecialMVP_v1.0-sp7'
MT3_SRC = HOME + '/hy_bench/ov/mt3-int8sym-cw-q'
MT2_SRC = HOME + '/hy_bench/ov/mt2-int8sym-cw-q'
MT3_BIN_SHA = 'ce1911275929d30612cddbde27f707aac8498f58df9f1c47dcf38d2ca5db1285'
MT2_BIN_SHA = 'a9956484ceba95a892c05fbd6f86aae5b93b147ccabcfc6ce6fe83e8cfc27c36'
VERSION = '1.0-sp7'
BUILD_JSON = REPO + '/results/app/specialmvp_sp7_build.json'
ACCEPT_JSON = REPO + '/results/app/specialmvp_sp7_acceptance.json'
HEAD = subprocess.check_output(['git', '-C', REPO, 'rev-parse', 'HEAD'], text=True).strip()
NOW = datetime.now().strftime('%Y-%m-%d %H:%M:%S')


def sha(path):
    h = hashlib.sha256()
    with open(path, 'rb') as f:
        for chunk in iter(lambda: f.read(1 << 20), b''):
            h.update(chunk)
    return h.hexdigest()


def free_gib():
    v = ctypes.c_ulonglong(0)
    ctypes.windll.kernel32.GetDiskFreeSpaceExW(ctypes.c_wchar_p(HOME), ctypes.byref(v), None, None)
    return v.value / 1024 ** 3


def atomic_write(path, data: bytes):
    tmp = path + '.tmp_sp7'
    with open(tmp, 'wb') as f:
        f.write(data)
    os.replace(tmp, path)
    assert io.open(path, 'rb').read() == data, 'write-back mismatch: ' + path


def sub_text(rel, pairs):
    """精确字符串替换：唯一命中 + 行数/行尾不变 + 还原式反推 == 原文。"""
    p = os.path.join(SP7, rel)
    old = io.open(p, 'rb').read()
    text = old.decode('utf-8')
    new = text
    for a, b, n in pairs:
        cnt = new.count(a)
        assert cnt == n, '%s: %r hit %d, expect %d' % (rel, a[:40], cnt, n)
        new = new.replace(a, b)
    assert len(new.splitlines(keepends=True)) == len(text.splitlines(keepends=True)), rel + ': line count changed'
    restored = new
    for a, b, n in reversed(pairs):
        restored = restored.replace(b, a)
    assert restored == text, rel + ': restore != original'
    atomic_write(p, new.encode('utf-8'))
    return {'file': rel, 'bytes': len(new.encode('utf-8')), 'rules': len(pairs), 'restore_ok': True}


def deep_diff(a, b, path=''):
    out = []
    if type(a) is not type(b):
        return [(path, a, b)]
    if isinstance(a, dict):
        for k in sorted(set(a) | set(b)):
            if k not in a:
                out.append((path + '/' + k, None, b[k]))
            elif k not in b:
                out.append((path + '/' + k, a[k], None))
            else:
                out += deep_diff(a[k], b[k], path + '/' + k)
    elif isinstance(a, list):
        if len(a) != len(b):
            out.append((path, a, b))
        else:
            for i, (x, y) in enumerate(zip(a, b)):
                out += deep_diff(x, y, path + '/%d' % i)
    elif a != b:
        out.append((path, a, b))
    return out


def json_edit(rel, mutator, checker):
    p = os.path.join(SP7, rel)
    old_text = io.open(p, encoding='utf-8').read()
    old_obj = json.loads(old_text)
    new_obj = json.loads(old_text)
    mutator(new_obj)
    changed = deep_diff(old_obj, new_obj)
    checker(changed, old_obj, new_obj)
    new_text = json.dumps(new_obj, ensure_ascii=False, indent=1) + '\n'
    atomic_write(p, new_text.encode('utf-8'))
    assert json.loads(io.open(p, encoding='utf-8').read()) == new_obj, rel + ': read-back mismatch'
    return {'file': rel, 'bytes': len(new_text.encode('utf-8')), 'changed_paths': len(changed)}


def mt3_size():
    return sum(os.path.getsize(os.path.join(MT3_SRC, f)) for f in os.listdir(MT3_SRC))


def build_mt3_entry(old):
    files = []
    for name in sorted(os.listdir(MT3_SRC)):
        src = os.path.join(MT3_SRC, name)
        pkg = os.path.join(SP7, 'models', 'mt', 'mt3-int8sym-cw-q', name)
        s, q = sha(src), sha(pkg)
        assert s == q, 'MT3 copy mismatch: ' + name
        files.append({
            'name': name,
            'bytes': os.path.getsize(pkg),
            'source_path': src.replace('/', '\\'),
            'source_exists': True,
            'sha256': q,
            'source_sha256': s,
            'match': True,
        })
    e = dict(old)
    e['source_path'] = MT3_SRC.replace('/', '\\')
    e['source_model'] = 'Hy-MT3-1.8B'
    e['note'] = ('Hy-MT3-1.8B OV IR，INT8_SYM 对称按通道（INT8-CW）；'
                 'APP-135 起全线以 MT3 为默认。🔴 MT3 与 MT2 的 IR bin '
                 '字节数同为 1792991738 B、xml/tokenizer 逐字节相同 ⇒ '
                 '只能按 SHA256 区分：MT3=' + MT3_BIN_SHA[:16] + '… / MT2=' + MT2_BIN_SHA[:16] +
                 '…。本包不带任何 MT2 资产。')
    e['optional'] = False
    e['source_exists'] = True
    e['pkg_exists'] = True
    e['files'] = files
    return e


def mutate_manifest(m):
    m['created_at'] = NOW
    m['pkg_models_root'] = (SP7.replace('/', '\\') + '\\models')
    m['n_models'] = '7'
    src = m['models']
    old_mt2 = src['mt/mt2-int8sym-cw-q']
    out = {}
    for k, v in src.items():
        if k == 'mt/mt2-int4sym-cw-q':
            continue  # INT4 只有 MT2 产物，随 MT2 停用一并移除
        if k == 'mt/mt2-int8sym-cw-q':
            out['mt/mt3-int8sym-cw-q'] = build_mt3_entry(old_mt2)
        else:
            out[k] = v
    m['models'] = out
    m['n_mismatches'] = 0
    m['mismatches'] = []
    m['all_match'] = True
    m['computed_sha'] = True


def check_manifest(changed, old, new):
    assert changed, 'manifest: no change (empty judgement)'
    for p, a, b in changed:
        assert (p.startswith('/models/mt/mt3-int8sym-cw-q')
                or p == '/models/mt/mt3-int8sym-cw-q'
                or p.startswith('/models/mt/mt2-int8sym-cw-q')
                or p == '/models/mt/mt2-int8sym-cw-q'
                or p.startswith('/models/mt/mt2-int4sym-cw-q')
                or p == '/models/mt/mt2-int4sym-cw-q'
                or p in ('/created_at', '/pkg_models_root', '/n_models')), 'unexpected manifest change: ' + p
    assert set(new['models']) == {
        'asr06b-decoder-int8', 'asr06b-encoder-fp16', 'asr06b-tokenizer',
        'embed_tokens_06b_f16.npy', 'mt/mt3-int8sym-cw-q', 'qwen3tts', 'tts_cuda'}, 'model key set'
    assert not any('mt2' in k for k in new['models']), 'mt2 key still in manifest'


RULES = [('Hy-MT2', 'Hy-MT3'), ('mt2-int8sym-cw-q', 'mt3-int8sym-cw-q'),
         ('mt2-int4sym-cw-q', 'mt3-int4sym-cw-q'), ('1 812 121 487 B', None)]


def apply_rules(s):
    out = s
    for a, b in RULES:
        if b is None:
            b = format(mt3_size(), ',').replace(',', ' ') + ' B'
        out = out.replace(a, b)
    return out


def mutate_release(m):
    def walk(x):
        if isinstance(x, str):
            return apply_rules(x)
        if isinstance(x, list):
            return [walk(v) for v in x]
        if isinstance(x, dict):
            return {k: walk(v) for k, v in x.items()}
        return x
    for k in list(m):
        m[k] = walk(m[k])
    m['version'] = VERSION
    m['source_repo_head'] = HEAD
    m['sp7_changes'] = [
        '用户 2026-11-30 15:55 决定：**所有客户包统一 Hy-MT3，停用 MT2，后续不再调试 MT2**；本包据该决定出新版本 sp7。',
        '模型资产整体替换：models/mt/ 下 mt2-int8sym-cw-q 改为 mt3-int8sym-cw-q（12 文件，拷贝源 hy_bench/ov/mt3-int8sym-cw-q）；INT4 档只有 MT2 产物 ⇒ 随 MT2 停用一并移除。',
        'app/MANIFEST.json：MT 键改名、12 个文件 SHA256 与体积逐条重算、n_models 8→7、pkg_models_root 重定位到 sp7；其余 84 个模型文件哈希保持原值。',
        'README_zh / README_en / README_perftest / THIRD_PARTY / package_profile 的 Hy-MT2 与 mt2 目录名按包内实际文件更正为 Hy-MT3 / mt3。',
        '修复 sp6 真实缺陷：sp6 同步了 MT3 版 app/translator.py 但模型目录仍是 mt2 ⇒ DEFAULT_MODEL 指向不存在的目录、mt_available(auto)=False；sp7 让代码期望目录与包内资产一致。',
        '新增「代码期望 MT 变体 ↔ 包内实际模型目录 ↔ MANIFEST 键 ↔ IR bin SHA256」四重交叉闸门，并以 sp6 作为有缺陷旧产物做反证（应 FAIL）。',
        '本轮只做静态包内容验收：未跑设备推理/计时/整链冒烟，未取 MACHINE_LOCK，未重打 zip，未签 ACCEPTED；EXT 与 app/*.py 与 dev/EXT 保持同源不改。',
    ]


def check_release(changed, old, new):
    assert changed, 'release: no change (empty judgement)'
    for p, a, b in changed:
        if p == '/version':
            assert a == '1.0-sp6' and b == VERSION
        elif p == '/source_repo_head':
            assert a != b
        elif p.startswith('/sp7_changes'):
            assert a is None
        elif isinstance(a, str) and isinstance(b, str):
            assert apply_rules(a) == b, 'unexpected string change at ' + p
        else:
            raise AssertionError('unexpected release change: ' + p)
    legacy = {k: v for k, v in new.items() if k != 'sp7_changes'}
    assert 'mt2' not in json.dumps(legacy, ensure_ascii=False).lower(), 'mt2 left in legacy release fields'


def main():
    t0 = time.time()
    assert not os.path.exists(SP7), 'sp7 dir already exists; refuse overwrite'
    assert os.path.isdir(SP6), 'sp6 baseline missing'
    assert os.path.isdir(MT3_SRC) and len(os.listdir(MT3_SRC)) == 12, 'MT3 source incomplete'
    assert sha(os.path.join(MT3_SRC, 'openvino_model.bin')) == MT3_BIN_SHA, 'MT3 bin SHA mismatch'
    assert sha(os.path.join(MT2_SRC, 'openvino_model.bin')) == MT2_BIN_SHA, 'MT2 bin SHA mismatch'
    fg = free_gib()
    assert fg >= 40, 'insufficient free GiB: %.1f' % fg

    actions = []
    # ① 复制 sp6 → sp7，排除 MT2 目录（不删任何旧文件）
    cmd = ['robocopy', SP6.replace('/', '\\'), SP7.replace('/', '\\'), '/E',
           '/XF', '*.pyc', '/XD', '__pycache__',
           (SP6 + '/models/mt/mt2-int8sym-cw-q').replace('/', '\\'),
           '/R:1', '/W:1', '/MT:16', '/NFL', '/NDL', '/NJH', '/NJS', '/NP']
    rc = subprocess.run(cmd, capture_output=True, text=True).returncode
    assert rc < 8, 'robocopy failed rc=%d' % rc
    actions.append({'step': 'robocopy sp6->sp7 /E /XD mt2', 'rc': rc, 'excluded': 'models/mt/mt2-int8sym-cw-q'})

    # ② 灌入 MT3 12 文件
    dst = os.path.join(SP7, 'models', 'mt', 'mt3-int8sym-cw-q')
    os.makedirs(dst, exist_ok=True)
    for f in sorted(os.listdir(MT3_SRC)):
        shutil.copy2(os.path.join(MT3_SRC, f), os.path.join(dst, f))
    subdirs = [d for d in os.listdir(os.path.join(SP7, 'models', 'mt'))]
    assert subdirs == ['mt3-int8sym-cw-q'], 'models/mt content: %r' % subdirs
    assert sha(os.path.join(dst, 'openvino_model.bin')) == MT3_BIN_SHA
    actions.append({'step': 'copy MT3 12 files', 'bytes': mt3_size(), 'bin_sha256': MT3_BIN_SHA,
                    'models_mt_subdirs': subdirs})

    # ③ 定点改写（备份 → 真不变量 → tmp→os.replace → 复核）
    edits = []
    edits.append(json_edit('app/MANIFEST.json', mutate_manifest, check_manifest))
    sub_mt3_size = format(mt3_size(), ',').replace(',', ' ') + ' B'
    edits.append(json_edit('release.json', mutate_release, check_release))
    edits.append(sub_text('README_zh.md', [
        ('Special MVP 1.0-sp6', 'Special MVP 1.0-sp7', 1),
        ('Hy-MT2-1.8B', 'Hy-MT3-1.8B', 2),
        ('（Hy-MT2）', '（Hy-MT3）', 1),
        ('Hy-MT2 /', 'Hy-MT3 /', 1),
        ('mt2-int8sym-cw-q', 'mt3-int8sym-cw-q', 2),
        ('1 812 121 487 B', sub_mt3_size, 1),
    ]))
    edits.append(sub_text('README_en.md', [
        ('1.0-sp6', '1.0-sp7', 1),
        ('Hy-MT2-1.8B', 'Hy-MT3-1.8B', 2),
        ('mt2-int8sym-cw-q', 'mt3-int8sym-cw-q', 2),
        ('1 812 121 487 B', sub_mt3_size, 1),
    ]))
    edits.append(sub_text('README_perftest.txt', [
        ('Hy-MT2-1.8B', 'Hy-MT3-1.8B', 1),
        ('mt2-int8sym-cw-q', 'mt3-int8sym-cw-q', 4),
        ('1 812 121 487 B', sub_mt3_size, 2),
    ]))
    tp_old = ('- Hy-MT2-1.8B (tencent/Hy-MT2-1.8B, converted to OpenVINO IR, '
              'INT4_SYM per-channel quantization) — use is subject to the license '
              'of the model provider. Bundled in `models\\mt\\mt2-int4sym-cw-q\\` '
              '(~993 MB) and used for the optional real-time translation feature.')
    tp_new = ('- Hy-MT3-1.8B (ModelScope Tencent-Hunyuan/Hy-MT3-1.8B, converted to '
              'OpenVINO IR, INT8_SYM per-channel quantization) — use is subject to '
              'the license of the model provider. Bundled in '
              '`models\\mt\\mt3-int8sym-cw-q\\` (~1.69 GiB) and used for the '
              'translation feature.')
    edits.append(sub_text('THIRD_PARTY.md', [(tp_old, tp_new, 1)]))
    edits.append(sub_text('package_profile.json', [('Hy-MT2 INT8-CW', 'Hy-MT3 INT8-CW', 1)]))
    actions.append({'step': 'precise text/json edits', 'edits': edits})

    # ④ 只读确认旧包未动
    assert os.path.isdir(os.path.join(SP6, 'models', 'mt', 'mt2-int8sym-cw-q')), 'sp6 baseline was modified!'
    assert json.load(io.open(os.path.join(SP6, 'release.json'), encoding='utf-8'))['version'] == '1.0-sp6'

    n_files = 0
    n_bytes = 0
    for dp, dn, fn in os.walk(SP7):
        for f in fn:
            n_files += 1
            n_bytes += os.path.getsize(os.path.join(dp, f))

    out = {
        'verdict': 'PASS',
        'version': VERSION,
        'built_at': NOW,
        'repo_head': HEAD,
        'baseline': 'Confucius4_LiveCaption_SpecialMVP_v1.0-sp6 (read-only)',
        'free_gib_before': round(fg, 1),
        'n_files': n_files,
        'dir_bytes': n_bytes,
        'mt3_dir_bytes': mt3_size(),
        'mt3_bin_sha256': MT3_BIN_SHA,
        'mt2_bin_sha256_excluded': MT2_BIN_SHA,
        'actions': actions,
        'elapsed_s': round(time.time() - t0, 1),
    }
    io.open(BUILD_JSON, 'w', encoding='utf-8').write(json.dumps(out, ensure_ascii=False, indent=2))
    print(json.dumps({k: v for k, v in out.items() if k != 'actions'}, ensure_ascii=False, indent=1))


if __name__ == '__main__':
    print('PID=' + str(os.getpid()), flush=True)
    main()
