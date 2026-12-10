# -*- coding: utf-8 -*-
r"""app177_regress_v2.py —— APP-176 §1/§2 回归（2026.5 vs 2026.4.1，代码相同只换 OV）。

## 相对 v1 的修订（本轮实测发现的判据缺陷）
1. **v1 缺陷**：`--mt-engine mt3` **不是合法取值**（argparse choices 只有
   `auto|gpu_int8cw|npu_int8cw`）⇒ v1 的 `cold` / `tts3` stage 全部 rc=2 立即失败。
   ⇒ v2 改用 `--mt-engine gpu_int8cw`（MT3 的 INT8-CW 候选 ⇒ 落在 GPU.0，
   与 APP-176 §2(b)「MT3 在 GPU.0 上」一致）。
   ⚠️ `mt3` 是**模型目录名**（`models/mt/mt3-int8sym-cw-q`），不是 engine key。
2. **v1 缺陷**：自检探针调的是**不存在的** `tts_engine.npu_turbo_props` /
   `npu_code_predictor_selfcheck` ⇒ 两臂都报 AttributeError（判据无效）。
   ⇒ v2 改调**真实 API**：
     * `npu_turbo.turbo_requested()` / `turbo_state()`；
     * `tts_engine.cp_selfcheck_report()`（APP-130 的 code predictor 自检报告）。
3. **v1 缺陷**：cold stage 的「第二次启动」用的是**另一个** `LOCALAPPDATA`
   和**另一个** TTS 缓存目录 ⇒ **物理上不可能命中缓存**，`cache_hit_second_run`
   恒为 false，判据无鉴别力。
   ⇒ v2：run1 用空缓存，run2 **复用 run1 的同一个** `LOCALAPPDATA`/缓存目录 ⇒
   第二次启动才真正命中；并从日志抓「编译缓存已存在」证据行。

## 纪律
* 所有输出**只写 json + 逐句文本**，不贴会议原文（参考文本只算指标）。
* 每个 stage 独立进程，父进程负责比对。
* 空缓存目录 = 每次 stage 独立临时目录（避免暖缓存污染冷编译数字）。
"""
from __future__ import annotations

import argparse
import json
import os
import shutil
import subprocess
import sys
import tempfile
import time


def log(m):
    print('[app177v2] %s' % m, flush=True)


#: APP-176 §2(b)：MT3 走 GPU.0 的 INT8-CW 候选（`mt3` 是模型目录名，不是 engine key）
MT_ENGINE_KEY = 'gpu_int8cw'


# ─────────────────────────────────────────────────────────────
# §1 冷编译 + 二次命中
# ─────────────────────────────────────────────────────────────
def stage_cold(a):
    """run1：空缓存起一次（冷编译）；run2：**复用同一缓存目录**再起一次（命中缓存）。

    🔴 v1 缺陷：run2 用了新的 LOCALAPPDATA/缓存目录 ⇒ 必然不命中 ⇒ 判据无鉴别力。
    """
    pkg = a.pkg
    app = os.path.join(pkg, 'app')
    wav = a.wav
    out = {'stage': 'cold', 'pkg': pkg, 'runs': [],
           'mt_engine_key': MT_ENGINE_KEY}
    base = tempfile.mkdtemp(prefix='app177v2_cold_')
    # 🔴 关键：**同一个** LOCALAPPDATA + **同一个** TTS 缓存目录 ⇒ run2 才可能命中
    la = os.path.join(base, 'la')
    os.makedirs(la, exist_ok=True)
    cache = os.path.join(base, 'cache')
    os.makedirs(cache, exist_ok=True)
    for i, tag in enumerate(('run1_cold', 'run2_warm')):
        env = dict(os.environ)
        env['LOCALAPPDATA'] = la
        env['LIVECAP_NPU_TURBO'] = '1'
        env['LIVECAP_TTS_CACHE_DIR'] = cache
        cmd = [sys.executable, 'live_caption_app.py', '--cli', '--file', wav,
               '--engine', 'gpu_int8', '--translate', 'zh',
               '--mt-engine', MT_ENGINE_KEY,
               '--tts', 'on', '--tts-device', 'NPU', '--asr-device', 'GPU.0',
               '--mt-device', 'GPU.0',
               '--tts-ready-timeout', '1800', '--tts-drain-cap', '600',
               '--max-seconds', str(a.cold_seconds),
               '--tts-jsonl', os.path.join(base, 'tts_%s.jsonl' % tag),
               '--out', os.path.join(base, 'cli_%s.txt' % tag)]
        t0 = time.perf_counter()
        rc = -999
        logtxt = ''
        try:
            p = subprocess.run(cmd, cwd=app, env=env, capture_output=True,
                               text=True, encoding='utf-8', errors='replace',
                               timeout=a.cold_timeout)
            rc = p.returncode
            logtxt = (p.stdout or '') + '\n' + (p.stderr or '')
        except subprocess.TimeoutExpired as e:
            logtxt = ((e.stdout or '') if isinstance(e.stdout, str) else
                      (e.stdout or b'').decode('utf-8', 'replace'))
        wall = round(time.perf_counter() - t0, 2)
        with open(os.path.join(base, 'log_%s.txt' % tag), 'w',
                  encoding='utf-8') as _f:
            _f.write(logtxt)
        rec = {'tag': tag, 'rc': rc, 'wall_s': wall,
               'localappdata': la, 'cache_dir': cache,
               'cache_files': sorted(os.listdir(cache)) if os.path.isdir(cache) else [],
               'localappdata_files': sorted(os.listdir(la)) if os.path.isdir(la) else []}
        import re
        # 抓编译/加载计时（各设备冷编译耗时）
        for pat, key in ((r'模型加载完成（([\d.]+) s）', 'tts_model_load_s'),
                         (r'模型加载完成\s+([\d.]+)s', 'tts_worker_load_s'),
                         (r'\[TTS\] 首次运行需要编译模型[^\n]*?已等待 ([0-9.]+) s', 'tts_first_wait_s'),
                         (r'编译完成[^\n]*?([\d.]+) ?s', 'compile_s'),
                         (r'首包[^\n]*?([0-9.]+) ?s', 'first_packet_s')):
            hits = re.findall(pat, logtxt)
            if hits:
                rec[key] = hits[-1]
        # 🔴 缓存命中的**日志证据行**（判据要有鉴别力 ⇒ 必须能从日志里指认）
        rec['cache_hit_evidence'] = [
            ln.strip() for ln in logtxt.splitlines()
            if ('编译缓存已存在' in ln or '无需重新编译' in ln)]
        rec['needs_compile_evidence'] = [
            ln.strip() for ln in logtxt.splitlines()
            if ('首次运行需要编译模型' in ln or '编译模型进行中' in ln)]
        rec['device_lines'] = [
            ln.strip() for ln in logtxt.splitlines()
            if ('device=' in ln and ('加载模型' in ln or '编译' in ln))][:12]
        rec['nan_inf_hits'] = logtxt.count('nan_inf') + logtxt.count('NaN')
        rec['eos_hits'] = logtxt.count('EOS')
        rec['turbo_lines'] = [ln for ln in logtxt.splitlines()
                              if 'turbo' in ln.lower()][:12]
        out['runs'].append(rec)
        log('%s rc=%s wall=%.1fs cache_files=%d'
            % (tag, rc, wall, len(rec['cache_files'])))
    # 🔴 命中判据：**日志证据**（不只看耗时长短）⇒ run2 必须出现「编译缓存已存在」
    r1, r2 = out['runs'][0], out['runs'][1]
    out['cache_hit_second_run'] = bool(r2.get('cache_hit_evidence'))
    out['run1_needed_compile'] = bool(r1.get('needs_compile_evidence'))
    out['run2_needed_compile'] = bool(r2.get('needs_compile_evidence'))
    out['wall_delta_s'] = round(r1['wall_s'] - r2['wall_s'], 2)
    out['base_dir'] = base
    out['log_files'] = {
        'run1': os.path.join(base, 'log_run1_cold.txt'),
        'run2': os.path.join(base, 'log_run2_warm.txt'),
    }
    return out


# ─────────────────────────────────────────────────────────────
# §2(a) NPU TTS 自检
# ─────────────────────────────────────────────────────────────
def stage_npu_tts(a):
    pkg = a.pkg
    app = os.path.join(pkg, 'app')
    out = {'stage': 'npu_tts', 'pkg': pkg, 'selfcheck': {}}
    # 🔴 v1 缺陷：调了不存在的 `tts_engine.npu_turbo_props` / `npu_code_predictor_selfcheck`
    #    ⇒ v2 改调**真实 API**（npu_turbo.turbo_requested/turbo_state、
    #    tts_engine.cp_selfcheck_report = APP-130 的 code predictor 自检）。
    code = (
        "import json,sys,os\n"
        "sys.path.insert(0, APPDIR)\n"
        "os.chdir(APPDIR)\n"
        "d={}\n"
        "try:\n"
        "    import tts_engine as E\n"
        "    d['map_language']=E.map_language('zh')\n"
        "except Exception as e: d['map_language']='ERR '+repr(e)\n"
        "try:\n"
        "    import npu_turbo as NT\n"
        "    d['turbo_requested']=NT.turbo_requested()\n"
        "    d['turbo_state']=repr(NT.turbo_state())\n"
        "except Exception as e: d['turbo_state']='ERR '+repr(e)\n"
        "try:\n"
        "    import tts_engine as E\n"
        "    d['cp_selfcheck_report']=repr(E.cp_selfcheck_report())\n"
        "except Exception as e: d['cp_selfcheck_report']='ERR '+repr(e)\n"
        "print(json.dumps(d, ensure_ascii=False))\n"
    ).replace('APPDIR', repr(app))
    r = subprocess.run([sys.executable, '-c', code], cwd=app,
                       capture_output=True, text=True, encoding='utf-8',
                       errors='replace', timeout=600)
    out['selfcheck']['raw'] = (r.stdout or '').strip()[-2000:]
    out['selfcheck']['stderr'] = (r.stderr or '').strip()[-1500:]
    try:
        out['selfcheck']['json'] = json.loads(out['selfcheck']['raw'].splitlines()[-1])
    except Exception:
        out['selfcheck']['json'] = None
    # 真实跑一轮 NPU TTS（看 NaN / EOS / turbo）
    cache = tempfile.mkdtemp(prefix='app177v2_npitts_')
    env = dict(os.environ)
    env['LIVECAP_TTS_CACHE_DIR'] = cache
    env['LIVECAP_NPU_TURBO'] = '1'
    jl = os.path.join(cache, 'tts.jsonl')
    cmd = [sys.executable, 'live_caption_app.py', '--cli', '--file', a.wav,
           '--engine', 'gpu_int8', '--translate', 'off', '--tts', 'on',
           '--tts-device', 'NPU', '--asr-device', 'GPU.0',
           '--tts-ready-timeout', '1800', '--tts-drain-cap', '600',
           '--max-seconds', '20', '--tts-jsonl', jl,
           '--out', os.path.join(cache, 'cli.txt')]
    t0 = time.perf_counter()
    try:
        p = subprocess.run(cmd, cwd=app, env=env, capture_output=True, text=True,
                           encoding='utf-8', errors='replace', timeout=2400)
        rc, logtxt = p.returncode, (p.stdout or '') + '\n' + (p.stderr or '')
    except subprocess.TimeoutExpired as e:
        rc = -999
        logtxt = (e.stdout or '') if isinstance(e.stdout, str) else \
            (e.stdout or b'').decode('utf-8', 'replace')
    out['run'] = {'rc': rc, 'wall_s': round(time.perf_counter() - t0, 2)}
    out['run']['nan_inf'] = logtxt.count('nan_inf')
    out['run']['nan_text'] = logtxt.count('NaN')
    out['run']['inf_text'] = logtxt.count('inf')
    out['run']['eos'] = logtxt.count('EOS')
    out['run']['runaway'] = logtxt.count('失控')
    out['run']['resynth'] = logtxt.count('重合成')
    out['run']['turbo_accepted'] = any(
        ('turbo' in ln.lower() and ('接受' in ln or 'accepted' in ln.lower()
                                    or 'True' in ln or '注入' in ln))
        for ln in logtxt.splitlines())
    out['run']['turbo_lines'] = [ln for ln in logtxt.splitlines()
                                 if 'turbo' in ln.lower()][:20]
    out['run']['cache_hit_evidence'] = [
        ln.strip() for ln in logtxt.splitlines() if '编译缓存已存在' in ln]
    # tts.jsonl 逐句遥测
    rows = []
    if os.path.exists(jl):
        for ln in open(jl, encoding='utf-8', errors='replace'):
            ln = ln.strip()
            if not ln:
                continue
            try:
                rows.append(json.loads(ln))
            except Exception:
                pass
    out['tts_jsonl_rows'] = len(rows)
    out['tts_jsonl_path'] = jl
    out['tts_jsonl_keys'] = sorted(rows[0].keys()) if rows else []
    out['tts_jsonl_summary'] = [
        {k: row.get(k) for k in ('nan_inf', 'n_resynth_triggered', 'n_resynth_failed',
                                 'synth_rtf', 'n_samples', 'play_wall_s', 'eos')
         if k in row} for row in rows[:200]]
    out['log_path'] = os.path.join(cache, 'npu_tts.log')
    with open(out['log_path'], 'w', encoding='utf-8') as f:
        f.write(logtxt)
    return out


# ─────────────────────────────────────────────────────────────
# §2(b) MT3 GPU.0 greedy 20 句
# ─────────────────────────────────────────────────────────────
def stage_mt(a):
    """用包内 translator 跑 20 句 greedy，逐句译文落盘（供父进程比对）。"""
    pkg = a.pkg
    app = os.path.join(pkg, 'app')
    sents = json.loads(open(a.mt_sents, encoding='utf-8').read())
    out_path = a.out + '.mt.jsonl'
    code = r'''
import json, os, sys, time
sys.path.insert(0, APPDIR); os.chdir(APPDIR)
import translator as T
sents = json.load(open(SENTS, encoding='utf-8'))
tr = T.HunyuanTranslator(device=DEV, model_dir=None, cache_dir=CACHE, on_log=lambda m: None)
# 🔴 APP-176 §2(b)：**greedy 解码**（不采样）⇒ 逐句可复现 ⇒ 两版可比。
try:
    tr.gc.do_sample = False
    tr.gc.temperature = 1.0
    tr.gc.top_k = 0
    tr.gc.top_p = 1.0
except Exception as e:
    print('WARN greedy set failed: %s' % e, flush=True)
res = []
for i, s in enumerate(sents):
    t0 = time.perf_counter()
    txt = None
    err = None
    try:
        r = tr.translate(s, TGT)
        txt = r.get('text') if isinstance(r, dict) else r
        if isinstance(r, dict):
            extra = {k: r.get(k) for k in ('lat_ms', 'ttft_ms', 'n_in', 'n_out', 'skipped')
                     if k in r}
        else:
            extra = {}
    except Exception as e:
        err = '%s: %s' % (type(e).__name__, e)
        extra = {}
    res.append({'i': i, 'src_len': len(s), 'out': txt, 'err': err,
                'lat_ms': round((time.perf_counter() - t0) * 1000, 1), **extra})
    with open(OUTP, 'a', encoding='utf-8') as f:
        f.write(json.dumps(res[-1], ensure_ascii=False) + '\n')
'''
    cache = tempfile.mkdtemp(prefix='app177v2_mt_')
    src = code.replace('APPDIR', repr(app)).replace('SENTS', repr(a.mt_sents)) \
              .replace('DEV', repr(a.mt_device)).replace('CACHE', repr(cache)) \
              .replace('TGT', repr(a.mt_tgt)).replace('OUTP', repr(out_path))
    sp = os.path.join(cache, 'mt_run.py')
    with open(sp, 'w', encoding='utf-8') as f:
        f.write(src)
    t0 = time.perf_counter()
    try:
        p = subprocess.run([sys.executable, sp], cwd=app, capture_output=True,
                           text=True, encoding='utf-8', errors='replace',
                           timeout=a.mt_timeout)
        rc, err = p.returncode, (p.stderr or '')[-2000:]
    except subprocess.TimeoutExpired:
        rc, err = -999, 'timeout'
    rows = []
    if os.path.exists(out_path):
        for ln in open(out_path, encoding='utf-8', errors='replace'):
            try:
                rows.append(json.loads(ln))
            except Exception:
                pass
    return {'stage': 'mt', 'pkg': pkg, 'rc': rc, 'stderr': err,
            'wall_s': round(time.perf_counter() - t0, 2),
            'n': len(rows), 'rows': rows, 'path': out_path,
            'device': a.mt_device, 'tgt': a.mt_tgt}


# ─────────────────────────────────────────────────────────────
# §2(c) ASR SPE 0–600 s
# ─────────────────────────────────────────────────────────────
def stage_asr(a):
    pkg = a.pkg
    app = os.path.join(pkg, 'app')
    out_path = a.out + '.asr.txt'
    cache = tempfile.mkdtemp(prefix='app177v2_asr_')
    env = dict(os.environ)
    env['LOCALAPPDATA'] = os.path.join(cache, 'la')
    os.makedirs(env['LOCALAPPDATA'], exist_ok=True)
    cmd = [sys.executable, 'live_caption_app.py', '--cli', '--file', a.wav,
           '--engine', 'gpu_int8', '--translate', 'off', '--tts', 'off',
           '--asr-device', 'GPU.0', '--max-seconds', str(a.asr_seconds),
           '--speaker', 'off', '--out', out_path]
    t0 = time.perf_counter()
    try:
        p = subprocess.run(cmd, cwd=app, env=env, capture_output=True, text=True,
                           encoding='utf-8', errors='replace', timeout=a.asr_timeout)
        rc, logtxt = p.returncode, (p.stdout or '') + '\n' + (p.stderr or '')
    except subprocess.TimeoutExpired as e:
        rc = -999
        logtxt = (e.stdout or '') if isinstance(e.stdout, str) else \
            (e.stdout or b'').decode('utf-8', 'replace')
    wall = round(time.perf_counter() - t0, 2)
    txt = ''
    if os.path.exists(out_path):
        txt = open(out_path, encoding='utf-8', errors='replace').read()
    lp = os.path.join(cache, 'asr.log')
    with open(lp, 'w', encoding='utf-8') as f:
        f.write(logtxt)
    import re
    rtf = None
    m = re.findall(r'RTF[^0-9]{0,12}([0-9.]+)', logtxt)
    if m:
        rtf = float(m[-1])
    dur = re.findall(r'(?:音频|时长|duration)[^\n]{0,20}?([0-9.]+)\s*s', logtxt)
    return {'stage': 'asr', 'pkg': pkg, 'rc': rc, 'wall_s': wall,
            'transcript_path': out_path, 'log_path': lp,
            'transcript_chars': len(txt),
            'rtf': rtf, 'rtf_all': m[-8:] if m else [],
            'dur_hits': dur[-5:]}


# ─────────────────────────────────────────────────────────────
# §2(d) TTS 三轮
# ─────────────────────────────────────────────────────────────
def stage_tts3(a):
    pkg = a.pkg
    app = os.path.join(pkg, 'app')
    base = tempfile.mkdtemp(prefix='app177v2_tts3_')
    rounds = []
    for i in range(1, a.tts_rounds + 1):
        cache = os.path.join(base, 'r%d' % i)
        os.makedirs(cache, exist_ok=True)
        env = dict(os.environ)
        env['LIVECAP_TTS_CACHE_DIR'] = cache
        env['LIVECAP_NPU_TURBO'] = '1'
        jl = os.path.join(cache, 'tts.jsonl')
        # 🔴 v1 缺陷：`--mt-engine mt3` 非法 ⇒ argparse 直接 rc=2 ⇒ 本 stage 全灭。
        #    v2 用真实 engine key `gpu_int8cw`（MT3 / GPU.0）。
        cmd = [sys.executable, 'live_caption_app.py', '--cli', '--file', a.wav,
               '--engine', 'gpu_int8', '--translate', 'zh',
               '--mt-engine', MT_ENGINE_KEY,
               '--tts', 'on', '--tts-device', 'NPU', '--asr-device', 'GPU.0',
               '--mt-device', 'GPU.0',
               '--tts-ready-timeout', '1800', '--tts-drain-cap', '600',
               '--max-seconds', str(a.tts_seconds),
               '--tts-jsonl', jl, '--out', os.path.join(cache, 'cli.txt')]
        t0 = time.perf_counter()
        try:
            p = subprocess.run(cmd, cwd=app, env=env, capture_output=True, text=True,
                               encoding='utf-8', errors='replace', timeout=3600)
            rc, logtxt = p.returncode, (p.stdout or '') + '\n' + (p.stderr or '')
        except subprocess.TimeoutExpired as e:
            rc = -999
            logtxt = (e.stdout or '') if isinstance(e.stdout, str) else \
                (e.stdout or b'').decode('utf-8', 'replace')
        wall = round(time.perf_counter() - t0, 2)
        rows = []
        if os.path.exists(jl):
            for ln in open(jl, encoding='utf-8', errors='replace'):
                ln = ln.strip()
                if not ln:
                    continue
                try:
                    rows.append(json.loads(ln))
                except Exception:
                    pass
        lp = os.path.join(cache, 'tts.log')
        with open(lp, 'w', encoding='utf-8') as f:
            f.write(logtxt)
        nan_inf = sum(int(r.get('nan_inf') or 0) for r in rows)
        resynth = sum(int(r.get('n_resynth_triggered') or 0) for r in rows)
        resynth_failed = sum(int(r.get('n_resynth_failed') or 0) for r in rows)
        silence = logtxt.count('静音') + logtxt.count('silence_fallback')
        rounds.append({
            'round': i, 'rc': rc, 'wall_s': wall, 'rows': len(rows),
            'nan_inf': nan_inf, 'n_resynth_triggered': resynth,
            'n_resynth_failed': resynth_failed, 'silence_fallback': silence,
            'runaway_text': logtxt.count('失控'),
            'log_path': lp, 'jsonl_path': jl,
            'submitted': sum(1 for r in rows if r.get('submitted') is not False),
            'played': sum(1 for r in rows if r.get('played') is True),
            'keys': sorted(rows[0].keys()) if rows else [],
        })
        log('round %d rc=%s wall=%.1f rows=%d' % (i, rc, wall, len(rows)))
    return {'stage': 'tts3', 'pkg': pkg, 'rounds': rounds, 'base_dir': base}


# ─────────────────────────────────────────────────────────────
# §2(e) Demucs bgsep
# ─────────────────────────────────────────────────────────────
def stage_bgsep(a):
    """EXT 侧 bg_separator（Demucs）：加载模型 + 真的分离出 4 路源（含背景音）。

    🔴 v1/v2 缺陷：探针找的类名（BackgroundSeparator/BgSeparator/Separator/build）
       **EXT 里都不存在** ⇒ ctor_ok=False ⇒ 判据无鉴别力。
       v3 改用真实 API：DemucsCore（OV 模型 + separate）。
    """
    pkg = a.pkg
    out = {'stage': 'bgsep', 'pkg': pkg}
    code = r'''
import json, os, sys, wave, time
sys.path.insert(0, PKGROOT)
os.chdir(PKGROOT)
sys.path.insert(0, os.path.join(PKGROOT, 'ext'))
d = {}
try:
    import bridge_bootstrap  # noqa
except Exception:
    pass
try:
    from ext.bridge import bg_separator as B
    d['module'] = 'ext.bridge.bg_separator'
except Exception:
    import importlib
    B = importlib.import_module('bridge.bg_separator')
    d['module'] = 'bridge.bg_separator'

d['attrs'] = sorted([a for a in dir(B) if not a.startswith('_')])[:60]
xml = None
try:
    xml = B.default_model_path()
    d['model_path'] = xml
    d['model_exists'] = bool(xml and os.path.isfile(xml))
except Exception as e:
    d['model_err'] = '%s: %s' % (type(e).__name__, e)

if d.get('model_exists'):
    try:
        import numpy as np
        t0 = time.perf_counter()
        core = B.DemucsCore(xml, device=DEVICE)
        d['compile_s'] = round(time.perf_counter() - t0, 2)
        d['device'] = core.device
        # 造一段 44.1 kHz 立体声混合（正弦 + 噪声），SEG 是静态长度
        SEG = int(B.SEG)
        sr = int(B.SR_MODEL)
        tt = np.arange(SEG, dtype='float64') / sr
        mix = np.stack([
            0.20 * np.sin(2 * np.pi * 220.0 * tt) + 0.02 * np.random.RandomState(0).randn(SEG),
            0.18 * np.sin(2 * np.pi * 330.0 * tt) + 0.02 * np.random.RandomState(1).randn(SEG),
        ], axis=0).astype('float32')
        t1 = time.perf_counter()
        src = core.separate(mix)
        d['sep_s'] = round(time.perf_counter() - t1, 2)
        arr = np.asarray(src)
        d['sep_shape'] = list(arr.shape)
        d['sep_sources'] = int(arr.shape[0]) if arr.ndim >= 1 else 0
        d['sep_rms'] = [round(float(np.sqrt((arr[i].astype('float64') ** 2).mean())), 6)
                        for i in range(min(4, arr.shape[0]))]
        d['sep_rms_nonzero'] = sum(1 for v in d['sep_rms'] if v > 1e-5)
        d['sep_max_abs'] = round(float(np.abs(arr).max()), 6)
        d['sep_finite'] = bool(np.isfinite(arr).all())
        d['sep_source_names'] = list(B.SOURCES) if hasattr(B, 'SOURCES') else None
    except Exception as e:
        d['sep_err'] = '%s: %s' % (type(e).__name__, e)
else:
    d['skip_reason'] = 'model_not_found'
print(json.dumps(d, ensure_ascii=False))
'''
    src = code.replace('PKGROOT', repr(pkg)).replace('DEVICE', repr(a.bgsep_device))
    sp = os.path.join(tempfile.mkdtemp(prefix='app177v3_bgsep_'), 'bg.py')
    with open(sp, 'w', encoding='utf-8') as f:
        f.write(src)
    try:
        p = subprocess.run([sys.executable, sp], cwd=pkg, capture_output=True,
                           text=True, encoding='utf-8', errors='replace',
                           timeout=a.bgsep_timeout)
        raw = (p.stdout or '').strip().splitlines()
        out['json'] = json.loads(raw[-1]) if raw else None
        out['rc'] = p.returncode
        out['stderr'] = (p.stderr or '')[-2000:]
    except subprocess.TimeoutExpired:
        out['rc'] = -999
        out['json'] = None
    return out


STAGES = {
    'cold': stage_cold,
    'npu_tts': stage_npu_tts,
    'mt': stage_mt,
    'asr': stage_asr,
    'tts3': stage_tts3,
    'bgsep': stage_bgsep,
}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--pkg', required=True)
    ap.add_argument('--out', required=True)
    ap.add_argument('--stage', required=True, choices=sorted(STAGES))
    ap.add_argument('--wav', required=True)
    ap.add_argument('--mt-sents', default=None)
    ap.add_argument('--mt-device', default='GPU.0')
    ap.add_argument('--mt-tgt', default='zh')
    ap.add_argument('--cold-seconds', type=float, default=60.0)
    ap.add_argument('--cold-timeout', type=float, default=3600.0)
    ap.add_argument('--mt-timeout', type=float, default=1800.0)
    ap.add_argument('--asr-seconds', type=float, default=600.0)
    ap.add_argument('--asr-timeout', type=float, default=3600.0)
    ap.add_argument('--tts-rounds', type=int, default=3)
    ap.add_argument('--tts-seconds', type=float, default=120.0)
    ap.add_argument('--bgsep-timeout', type=float, default=900.0)
    ap.add_argument('--bgsep-device', default='GPU.0')
    a = ap.parse_args()
    a.pkg = os.path.abspath(a.pkg)
    a.out = os.path.abspath(a.out)
    res = STAGES[a.stage](a)
    res['ov_version'] = None
    try:
        import openvino as ov
        res['ov_version'] = ov.__version__
    except Exception:
        pass
    os.makedirs(os.path.dirname(a.out), exist_ok=True)
    with open(a.out, 'w', encoding='utf-8', newline='\n') as f:
        f.write(json.dumps(res, ensure_ascii=False, indent=2))
    print(json.dumps({'stage': a.stage, 'out': a.out, 'ov': res['ov_version']},
                     ensure_ascii=False))


if __name__ == '__main__':
    main()
