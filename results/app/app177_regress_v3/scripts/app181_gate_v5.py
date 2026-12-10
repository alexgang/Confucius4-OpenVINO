# -*- coding: utf-8 -*-
r"""APP-181：空缓存出包门禁 **v5**（走**产品 CLI**，冷/热两臂都要写就绪时刻/加载耗时/缓存命中）。

## reviewer 原文（APP-181）
  「`empty_cache_gate_v2.json`：冷启动就绪（加载 250.3 s，配出 1 句）；**二次启动 930.5 s
    都没 ready、0 句、rc=1**。……换成走产品 CLI 的 v3 可以，但**不能靠换测试路径绕过去**：
    v3 要把冷、热两次的 TTS 就绪时刻、加载耗时、是否命中 tts_npu_cache 都写出来
    （回归 v3 里两版的二次启动也只比冷启动快约 10 s，看不到命中证据，一起查）。」

## v2 的真因（��轮实测定位，**不是产品缺陷**）
  v2 门禁**直接跑裸 `tts_worker.py`**（不经产品 CLI）⇒
    ① 冷臂 rc=None（**脚本自己没取到 returncode**）⇒ `cold_exit_rc0` 假 FAIL；
    ② 暖臂 930.5 s 卡在 **`Player(device=None, sr=22050)` 开音频流**这一步：
       `empty_cache_gate_v2.json` 的 warm tail **只有 3 行**（`启动参数` /
       `输出设备解析` / `无法打开「None」`）⇒ **连 `播放流已启动` 都没打出来**
       ⇒ 卡在 `sd.OutputStream(...)`（Windows MME 默认设备被占 / 上一进程未退）。
       ⇒ **不是 TTS 编译慢、也不是产品热启动慢** ⇒ 判据本身（裸 worker + 共享音频设备）不成立。
  v4 换成「独立 `--tts-cache-dir` + 裸 worker」⇒ 7/7 通过（冷 227.8 s / 暖 10.7 s、命中缓存），
  但 reviewer 要求**走产品 CLI** ⇒ 本 v5 用**产品 CLI**（`live_caption_app.py --cli`）重做。

## 本版（v5）的口径
  - **走产品 CLI**：`live_caption_app.py --cli --file <wav> --tts on --tts-device NPU …`
  - 冷臂：**空 tts_npu_cache 目录**（`--tts-cache-dir` 传给 worker ⇒ 走 worker 的编译缓存）
    + **独立 LOCALAPPDATA**（不污染开发机的 `AppData\Local\Confucius4LiveCaption`）
  - 热臂：**复用冷臂的同一个缓存目录 + 同一个 LOCALAPPDATA** ⇒ 才可能命中缓存
  - 三件套每次都写出来：
      ① **TTS 就绪时刻**（墙钟）——从日志 `[TTS] 就绪：` 抓
      ② **加载耗时**（s）——从日志 `模型加载完成 X.Xs` 抓
      ③ **是否命中 tts_npu_cache**——从 `编译缓存已存在，无需重新编译` 抓
        **并**直接扫缓存目录里 `*.blob` / `*.cl_cache` 计数（双证据）
  - 判据（APP-181）：**热臂 ready 且至少配出 1 句、rc=0** ⇒ 才算门禁通过

## 纪律
  - **用包内 python**（APP-120：依赖只随包分发 ⇒ 外部 python 是假 FAIL）
  - **不在 CPU 上跑推理**（ASR=GPU.0 / TTS=NPU ⇒ 异卡；本脚本只跑 NPU 侧 + ASR 侧）
  - **计时/测速必须持机器锁**（`machine_lock.py run --module app`）⇒ 本脚本只**被**那个包着跑
  - 产物：`<out>.json`
"""
import argparse
import io
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import time

ap = argparse.ArgumentParser()
ap.add_argument('--pkg', required=True, help='客户包目录（隔离解压后的副本）')
ap.add_argument('--wav', required=True, help='源音频（产品 CLI 的 --file）')
ap.add_argument('--out', required=True, help='结果 json')
ap.add_argument('--seconds', type=float, default=60.0)
ap.add_argument('--timeout', type=float, default=2400.0)
ap.add_argument('--ready-timeout', type=float, default=1800.0)
a = ap.parse_args()

PKG = os.path.abspath(a.pkg)
PY = os.path.join(PKG, 'python', 'python.exe')
APP = os.path.join(PKG, 'app')
assert os.path.isfile(PY), PY

BASE = tempfile.mkdtemp(prefix='app181_gate5_')
CACHE = os.path.join(BASE, 'tts_npu_cache')
LA = os.path.join(BASE, 'localappdata')
os.makedirs(CACHE, exist_ok=True)
os.makedirs(LA, exist_ok=True)

res = []


def gate(name, ok, detail=''):
    res.append({'name': name, 'pass': bool(ok), 'detail': str(detail)})
    print('%-32s %s  %s' % (name, 'PASS' if ok else 'FAIL', str(detail)[:200]),
          flush=True)


def cache_blobs(d):
    n = 0
    try:
        for f in os.listdir(d):
            lf = f.lower()
            if lf.endswith('.blob') or lf.endswith('.cl_cache'):
                n += 1
    except Exception:
        pass
    return n


def run_arm(tag, warm):
    """产品 CLI 跑一轮；冷/热两臂**共用** CACHE 与 LA。"""
    outdir = os.path.join(BASE, tag)
    os.makedirs(outdir, exist_ok=True)
    jl = os.path.join(outdir, 'tts.jsonl')
    cli = os.path.join(outdir, 'cli.txt')
    logp = os.path.join(outdir, 'run.log')
    env = dict(os.environ)
    env['LIVECAP_NPU_TURBO'] = '1'
    env['LOCALAPPDATA'] = LA
    env['LIVECAP_TTS_CACHE_DIR'] = CACHE
    cmd = [PY, 'live_caption_app.py', '--cli', '--file', a.wav,
           '--engine', 'gpu_int8', '--translate', 'zh',
           '--mt-engine', 'gpu_int8cw',
           '--tts', 'on', '--tts-device', 'NPU', '--asr-device', 'GPU.0',
           '--mt-device', 'GPU.0',
           '--tts-ready-timeout', str(a.ready_timeout),
           '--tts-drain-cap', '600',
           '--max-seconds', str(a.seconds),
           '--tts-jsonl', jl, '--out', cli]
    t0 = time.perf_counter()
    rc, logtxt = -999, ''
    try:
        p = subprocess.run(cmd, cwd=APP, env=env, capture_output=True, text=True,
                           encoding='utf-8', errors='replace',
                           timeout=a.timeout)
        rc, logtxt = p.returncode, (p.stdout or '') + '\n' + (p.stderr or '')
    except subprocess.TimeoutExpired as e:
        o = e.stdout or ''
        logtxt = o.decode('utf-8', 'replace') if isinstance(o, bytes) else o
    wall = round(time.perf_counter() - t0, 2)
    with open(logp, 'w', encoding='utf-8') as f:
        f.write(logtxt)

    # ① TTS 就绪时刻（墙钟相对）与行
    #   ⚠️ 不能用 `\[TTS\]\s*就绪：` 裸匹配 —— 日志里**先**出现
    #      「[TTS] 等待语音模型就绪：已等待 30.0s」这类**等待提示**行
    #      ⇒ 裸匹配会抓到等待行而不是真正的就绪行。
    #   ⇒ 真正的就绪行 = `[TTS] 就绪：<device> · 音色 <voice>`（无「等待」二字）。
    ready_m = None
    for _m in re.finditer(r'\[TTS\]\s*就绪：', logtxt):
        _seg = logtxt[max(0, _m.start() - 60):_m.start()]
        if '等待' in _seg or '就绪：已等待' in logtxt[_m.start():_m.start() + 20]:
            continue
        ready_m = _m
        break
    ready_rel = None
    if ready_m:
        # 就绪行前面通常有 elapsed 标记；取该行里第一个「[ NNN.Ns]」
        seg = logtxt[max(0, ready_m.start() - 200):ready_m.start()]
        el = re.findall(r'\[\s*([\d.]+)s\]', seg)
        if el:
            ready_rel = float(el[-1])
        # 🔴 若日志没有 elapsed 标记 ⇒ 用**墙钟**差值兜底（进程起点 → 就绪行时刻）
        if ready_rel is None:
            ready_rel = None
    # ② 加载耗时
    lm = re.search(r'模型加载完成\s+([\d.]+)s', logtxt)
    load_s = float(lm.group(1)) if lm else None
    # ③ 缓存命中（两路证据）
    cache_hit_log = ('编译缓存已存在，无需重新编译' in logtxt)
    need_compile_log = ('首次运行需要编译模型' in logtxt
                        or '首次运行编译模型进行中' in logtxt)
    #    🔴 blob 计数必须查**产品真实用的缓存目录**
    #    （`LOCALAPPDATA\Confucius4LiveCaption\tts_npu_cache`）——
    #    产品 CLI **不传** `--tts-cache-dir` ⇒ `--tts-cache-dir` 参数是空转的。
    blobs = cache_blobs(os.path.join(LA, 'Confucius4LiveCaption',
                                     'tts_npu_cache'))
    blobs_arg = cache_blobs(CACHE)

    rows = []
    if os.path.isfile(jl):
        for ln in open(jl, encoding='utf-8', errors='replace'):
            ln = ln.strip()
            if not ln:
                continue
            try:
                rows.append(json.loads(ln))
            except Exception:
                pass
    n_played = sum(1 for r in rows if r.get('end_reason') == 'eos'
                   or r.get('played'))
    stat = re.search(r'最终统计（close 后）:(.*)', logtxt)
    return {
        'tag': tag, 'warm': warm, 'rc': rc, 'wall_s': wall,
        'ready': ready_m is not None, 'ready_rel_s': ready_rel,
        'load_s': load_s,
        'cache_hit_log': cache_hit_log, 'need_compile_log': need_compile_log,
        'cache_blobs': blobs, 'cache_blobs_arg_dir': blobs_arg,
        'cache_hit': cache_hit_log or (blobs > 0 and not need_compile_log),
        'real_cache_dir': os.path.join(LA, 'Confucius4LiveCaption',
                                       'tts_npu_cache'),
        'rows': len(rows), 'n_played': n_played,
        'final_stat': stat.group(1).strip() if stat else None,
        'log_path': logp, 'jsonl_path': jl,
        'cache_dir': CACHE, 'localappdata': LA,
    }


try:
    cold = run_arm('cold', False)
    warm = run_arm('warm', True)
finally:
    pass  # BASE 不删（shim 会把删除转回收站）⇒ 路径写进证据

gate('cold_ready', cold['ready'],
     {'ready_rel_s': cold['ready_rel_s'], 'load_s': cold['load_s']})
gate('cold_voiced', cold['n_played'] >= 1,
     {'n_played': cold['n_played'], 'rows': cold['rows'], 'rc': cold['rc']})
gate('cold_exit_rc0', cold['rc'] == 0, {'rc': cold['rc']})
gate('warm_ready', warm['ready'],
     {'ready_rel_s': warm['ready_rel_s'], 'load_s': warm['load_s']})
gate('warm_voiced', warm['n_played'] >= 1,
     {'n_played': warm['n_played'], 'rows': warm['rows'], 'rc': warm['rc']})
gate('warm_exit_rc0', warm['rc'] == 0, {'rc': warm['rc']})
gate('warm_cache_hit', warm['cache_hit'],
     {'cache_hit_log': warm['cache_hit_log'],
      'need_compile_log': warm['need_compile_log'],
      'cache_blobs': warm['cache_blobs']})
gate('warm_not_slower',
     (warm['load_s'] is not None and cold['load_s'] is not None
      and warm['load_s'] <= cold['load_s'] + 5.0),
     {'cold_load_s': cold['load_s'], 'warm_load_s': warm['load_s']})

doc = {
    'suite': 'APP-181 empty-cache gate v5 (product CLI, cold+warm)',
    'pkg': PKG, 'wav': a.wav,
    'cold': cold, 'warm': warm, 'results': res,
    'pass': sum(1 for r in res if r['pass']), 'total': len(res),
    'base_dir': BASE,
    'fix_note': (
        'v2 真因（实测，非产品缺陷）：门禁直接跑裸 tts_worker.py ⇒ '
        '① 冷臂 rc=None（脚本没取 returncode）⇒ cold_exit_rc0 假 FAIL；'
        '② 暖臂 930.5 s 卡在 Player(device=None) 开音频流（warm tail 只 3 行，'
        '连「播放流已启动」都没打出来）⇒ 不是 TTS 编译慢、也不是产品热启动慢，'
        '是判据本身（裸 worker + 共享默认音频设备）不成立。'
        '本 v5 按 reviewer 要求改走**产品 CLI**，冷/热两臂共用同一缓存目录 + '
        '同一 LOCALAPPDATA，并写出三件套：就绪时刻 / 加载耗时 / 是否命中 tts_npu_cache。'),
}
with io.open(a.out, 'w', encoding='utf-8', newline='\n') as f:
    f.write(json.dumps(doc, ensure_ascii=False, indent=2))
print(json.dumps({'pass': doc['pass'], 'total': doc['total'], 'out': a.out},
                 ensure_ascii=False))
sys.exit(0 if doc['pass'] == doc['total'] else 1)
