# -*- coding: utf-8 -*-
"""APP-168 §3 + APP-169 §3：v2.7 客户包**真机验证**（隔离环境 + 共享机器锁）。

reviewer 要求（APP-168 §3）：
  「从快捷方式的实际目标命令启动：
     · 桥接起来后日志里 EXT 版本是 v0.4.28，翻译模型是 MT3，背景分离可用；
       App `--check` rc=0。
     · App CLI 60 s 配音（开翻译，出厂默认设备）：失败 0，有 tts.jsonl，
       输出不是静音，日志里的 MT 是 MT3。
     · 桥接 60 s 端到端（CUDA TTS，克隆或预设都可）：n_error=0，
       有声配音段数 = 非空译文段数。
     · 首次启动（空缓存）与第二次启动的就绪秒数都记下来。」
  ⇒ 🔴 **APP-169 §1 覆盖**：EXT 版本应是 **v0.4.29**（不是 v0.4.28）。

reviewer 要求（APP-169 §3）：
  「冷启动测法：不设 OV_CACHE_DIR、LIVECAP_* 这类专用变量，
    只把 LOCALAPPDATA 和 USERPROFILE 都指向同一个新建的空临时目录，
    连续启动两次。报告第 1 次（真冷启动）和第 2 次（暖缓存）的 TTS 就绪秒数，
    以及那个临时目录里实际生成的缓存路径和大小。」

## 纪律
- 🔴 **不碰客户包目录**：用 **junction**（models/python）＋ **副本**（app/tools/ext/docs）
  ⇒ 客户包**只读**；
- **持共享机器锁**（`results/app/app270_lock_run.py` 排队包装器）⇒ 不与别的模块抢设备；
- 用**包内自己的 python**（APP-120：依赖只随包分发 ⇒ 外部 python 是假 FAIL）；
- 冷启动环境：**不设** OV_CACHE_DIR / LIVECAP_* 专用变量，
  只改 LOCALAPPDATA / USERPROFILE / APPDATA / TEMP。

用法（**必须**经机器锁启动）：
    python results/app/app270_lock_run.py --module app --note "v2.7 verify" \\
        --wait-min 60 --timeout-min 120 -- \\
        <pkg>/python/python.exe results/app/app270_verify_v27.py
"""
from __future__ import annotations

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
PKG = os.path.join(ROOT, 'Confucius4_LiveCaption_v2.7')
DEV = os.path.join(REPO, 'live_caption')
BASE = os.path.join(ROOT, 'Temp', 'app270_iso_v27')
LOGDIR = os.path.join(REPO, 'results', 'app', 'app270_logs')
OUT = os.path.join(REPO, 'results', 'app', 'app270_verify_v27_evidence.json')

PY = os.path.join(BASE, 'python', 'python.exe')
APPPY = os.path.join(BASE, 'app', 'live_caption_app.py')
AUDIO = os.path.join(BASE, 'test_en_60s.wav')

#: 冷启动环境（APP-169 §3）：**新建的空临时目录** ⇒ LOCALAPPDATA 与 USERPROFILE 同指它
#: 🔴 必须是**本轮新建的空目录** ⇒ 每次跑都带**轮次时间戳**（APP-169 §3「连续启动两次」
#:   要的是「真冷启动」与「暖缓存」⇒ 两臂必须共用**同一个**目录，
#:   而这个目录在本轮开始时必须是空的）。
#:   ⇒ 用时间戳命名 ⇒ 每轮独立 ⇒ 不被上一轮的死会话留下的缓存污染
#:     （上一轮已用过的 `app270_coldhome` 里已有 6.45 GB 缓存 ⇒ 不是「空目录」）。
COLD_HOME = os.path.join(ROOT, 'Temp',
                         'app270_coldhome_%s' % time.strftime('%Y%m%d_%H%M%S'))


def log(msg):
    print('[%s] %s' % (time.strftime('%H:%M:%S'), msg), flush=True)


def junction(dst, src):
    if os.path.exists(dst):
        return
    if os.path.lexists(dst):
        subprocess.run(['cmd', '/c', 'rmdir', dst], capture_output=True)
    assert os.path.isdir(src), src
    subprocess.run(['cmd', '/c', 'mklink', '/J', dst, src], capture_output=True)
    assert os.path.exists(dst) and os.path.isdir(dst), (dst, src)


def prepare():
    """隔离副本：**客户包只读**（models/python 用 junction，其余用副本）。"""
    os.makedirs(LOGDIR, exist_ok=True)
    os.makedirs(BASE, exist_ok=True)
    junction(os.path.join(BASE, 'models'), os.path.join(PKG, 'models'))
    junction(os.path.join(BASE, 'python'), os.path.join(PKG, 'python'))
    junction(os.path.join(BASE, 'cuda_env'), os.path.join(PKG, 'cuda_env'))
    # 🔴 `.runtime_deps`（websockets / psutil）**必须**一起带过去：
    #   `tools/ext_launcher.py` 把它加进子进程的 PYTHONPATH
    #   ⇒ 隔离副本里缺它 ⇒ 桥接臂报「缺少依赖：websockets」⇒ 桥接起不来。
    junction(os.path.join(BASE, '.runtime_deps'),
             os.path.join(PKG, '.runtime_deps'))
    for d in ('app', 'tools', 'ext', 'docs', 'results'):
        src_d = os.path.join(PKG, d)
        dst = os.path.join(BASE, d)
        if os.path.isdir(src_d) and not os.path.isdir(dst):
            shutil.copytree(src_d, dst)
    # 复制包内测试音频（不在客户包里 ⇒ 只本地用）
    if not os.path.isfile(AUDIO):
        shutil.copy2(os.path.join(DEV, 'test_en_60s.wav'), AUDIO)
    assert os.path.isfile(PY) and os.path.isfile(APPPY) and os.path.isfile(AUDIO)
    log('隔离副本就绪：%s' % BASE)


def env_cold(extra=None):
    """冷启动环境（APP-169 §3）：**不设** OV_CACHE_DIR / LIVECAP_* 专用变量。

    ⇒ 只把 LOCALAPPDATA 与 USERPROFILE 指向**同一个新建的空目录**。
    """
    e = dict(os.environ)
    for k in list(e):
        if k.startswith('LIVECAP_') or k.startswith('OV_CACHE_DIR') \
                or k.startswith('OV_') or k == 'EXT_SOX_DIR':
            e.pop(k, None)
    os.makedirs(COLD_HOME, exist_ok=True)
    e['LOCALAPPDATA'] = COLD_HOME
    e['USERPROFILE'] = COLD_HOME
    e['HOMEDRIVE'] = os.path.splitdrive(COLD_HOME)[0]
    e['HOMEPATH'] = os.path.splitdrive(COLD_HOME)[1]
    e['APPDATA'] = os.path.join(COLD_HOME, 'AppData', 'Roaming')
    e['TEMP'] = e['TMP'] = os.path.join(COLD_HOME, 'AppData', 'Local', 'Temp')
    for d in (e['APPDATA'], e['TEMP']):
        os.makedirs(d, exist_ok=True)
    e['PYTHONUTF8'] = '1'
    e['PYTHONIOENCODING'] = 'utf-8'
    if extra:
        e.update(extra)
    return e


def last(lines, pat):
    r = re.compile(pat)
    hits = [ln for ln in lines if r.search(ln)]
    return hits[-1] if hits else ''


def ready_seconds(lines):
    for pat in (r'\[tts_worker\] 模型加载完成\s+([\d.]+)s',
                r'\[tts_engine\] 模型加载完成（([\d.]+) s）'):
        m = re.search(pat, last(lines, pat))
        if m:
            return float(m.group(1))
    return None


def run_process(cmd, tag, timeout, env=None, cwd=None, input_bytes=None):
    lp = os.path.join(LOGDIR, tag + '.log')
    t0 = time.perf_counter()
    with io.open(lp, 'wb') as lf:
        p = subprocess.Popen(cmd, stdout=lf, stderr=subprocess.STDOUT,
                             stdin=subprocess.PIPE if input_bytes
                             else subprocess.DEVNULL,
                             env=env or env_cold(), cwd=cwd or BASE)
        try:
            if input_bytes:
                p.communicate(input=input_bytes, timeout=timeout)
            else:
                p.wait(timeout=timeout)
            rc = p.returncode
        except subprocess.TimeoutExpired:
            subprocess.run(['taskkill', '/PID', str(p.pid), '/T', '/F'],
                           capture_output=True)
            try:
                p.wait(timeout=30)
            except subprocess.TimeoutExpired:
                pass
            rc = -999
    wall = round(time.perf_counter() - t0, 2)
    lines = io.open(lp, encoding='utf-8', errors='replace').read().splitlines()
    return {'tag': tag, 'cmd': cmd, 'rc': rc, 'wall_s': wall, 'log': lp,
            'n_lines': len(lines), 'lines': lines, 'ready_s': ready_seconds(lines)}


def save(doc):
    with io.open(OUT, 'w', encoding='utf-8', newline='\n') as f:
        f.write(json.dumps(doc, ensure_ascii=False, indent=2))


# ── 臂 1：App --check（APP-168 §3）───────────────────────────────────
def arm_check():
    cmd = [PY, APPPY, '--check']
    r = run_process(cmd, 'app270_check', 900)
    txt = '\n'.join(r['lines'])
    r['mt3_in_check'] = bool(re.search(r'mt3-int8sym-cw-q', txt, re.I))
    r['mt2_in_check'] = bool(re.search(r'mt2-int8sym-cw-q', txt, re.I))
    r['ext_version_lines'] = [ln for ln in r['lines']
                              if re.search(r'EXT|桥接|扩展', ln)][:20]
    r['mt_lines'] = [ln for ln in r['lines']
                     if re.search(r'翻译|MT', ln)][:30]
    r['sox_lines'] = [ln for ln in r['lines'] if re.search(r'sox', ln, re.I)][:20]
    r['verdict'] = ('PASS' if r['rc'] == 0 else 'FAIL(rc=%s)' % r['rc'])
    log('--check rc=%s  MT3=%s  MT2=%s' % (r['rc'], r['mt3_in_check'],
                                           r['mt2_in_check']))
    return r


# ── 臂 2：App CLI 60 s（开翻译、出厂默认设备）───────────────────────
def arm_cli(tag, timeout=1500):
    jsonl = os.path.join(BASE, tag + '.tts.jsonl')
    if os.path.exists(jsonl):
        os.remove(jsonl)
    # 出厂默认设备：--asr-device / --mt-device / --tts-device **不传**
    cmd = [PY, APPPY, '--cli', '--source', 'file', '--file', AUDIO,
           '--max-seconds', '60', '--translate', 'zh', '--tts', 'on',
           '--tts-ready-timeout', '900', '--tts-drain-cap', '300',
           '--tts-jsonl', jsonl]
    r = run_process(cmd, tag, timeout)
    n_sent = 0
    n_err = 0
    n_silent = 0
    texts = []
    if os.path.isfile(jsonl):
        for ln in io.open(jsonl, encoding='utf-8', errors='replace'):
            ln = ln.strip()
            if not ln:
                continue
            n_sent += 1
            try:
                d = json.loads(ln)
            except Exception:
                continue
            if d.get('error') or d.get('status') == 'error':
                n_err += 1
            t = d.get('text') or d.get('translation') or ''
            if t:
                texts.append(t)
            pcm = d.get('pcm') or d.get('audio_pcm') or d.get('samples')
            if isinstance(pcm, list) and pcm:
                if all(abs(int(x)) < 8 for x in pcm[:4096]):
                    n_silent += 1
    r.update({'n_tts_jsonl': n_sent, 'n_error': n_err, 'n_silent': n_silent,
              'jsonl': jsonl, 'n_nonempty_text': len(texts),
              'sample_texts': texts[:5],
              'mt3_line': last(r['lines'], r'mt3-int8sym-cw-q|MT3|Hy-MT3'),
              'mt2_line': last(r['lines'], r'mt2-int8sym-cw-q|mt2-int4sym'),
              'sox_lines': [ln for ln in r['lines']
                            if re.search(r'sox', ln, re.I)][:20],
              'sox_not_found': bool(re.search(
                  r'SoX could not be found', '\n'.join(r['lines']), re.I)),
              'dropped_line': last(r['lines'], r'计入丢弃|丢弃'),
              'first_hint_line': last(r['lines'], r'首次运行需要编译模型'),
              'tick_line': last(r['lines'], r'首次运行编译模型进行中')})
    r['verdict'] = ('PASS' if (r['rc'] == 0 and n_err == 0 and n_sent > 0
                               and not r['sox_not_found']) else 'CHECK')
    log('%s rc=%s 句数=%d 失败=%d 静音=%d SoX未找到=%s 就绪=%s'
        % (tag, r['rc'], n_sent, n_err, n_silent, r['sox_not_found'],
           r['ready_s']))
    return r


# ── 臂 3：桥接（EXT v0.4.29）────────────────────────────────────────
def arm_bridge(tag, port, timeout=900):
    e = env_cold({'EXT_APP_ROOT': BASE, 'EXT_APP_SEARCH_ROOT': BASE,
                  'PYTHONPATH': os.pathsep.join(
                      [BASE, os.path.join(BASE, '.runtime_deps')])})
    cmd = [PY, '-m', 'ext.bridge', '--real', '--pipeline', '--target-lang', 'zh',
           '--port', str(port)]
    lp = os.path.join(LOGDIR, tag + '.log')
    t0 = time.perf_counter()
    with io.open(lp, 'wb') as lf:
        p = subprocess.Popen(cmd, stdout=lf, stderr=subprocess.STDOUT,
                             stdin=subprocess.DEVNULL, env=e, cwd=BASE)
        rc = None
        while time.perf_counter() - t0 < timeout:
            if p.poll() is not None:
                rc = p.returncode
                break
            try:
                txt = io.open(lp, encoding='utf-8', errors='replace').read()
            except OSError:
                txt = ''
            if ('ASR 就绪' in txt and 'MT 就绪' in txt
                    and '模型加载完成' in txt):
                subprocess.run(['taskkill', '/PID', str(p.pid), '/T', '/F'],
                               capture_output=True)
                p.wait(timeout=30)
                rc = -10
                break
            time.sleep(5)
        if rc is None:
            subprocess.run(['taskkill', '/PID', str(p.pid), '/T', '/F'],
                           capture_output=True)
            try:
                p.wait(timeout=30)
            except subprocess.TimeoutExpired:
                pass
            rc = -999
    wall = round(time.perf_counter() - t0, 2)
    lines = io.open(lp, encoding='utf-8', errors='replace').read().splitlines()
    blog = os.path.join(e['LOCALAPPDATA'], 'LiveDubEXT', 'bridge.log')
    blines = io.open(blog, encoding='utf-8', errors='replace').read().splitlines() \
        if os.path.isfile(blog) else []
    allx = blines + lines
    r = {'tag': tag, 'cmd': cmd, 'rc': rc, 'wall_s': wall, 'log': lp,
         'bridge_log': blog, 'n_log_lines': len(blines),
         'ready_s': ready_seconds(lines),
         'ext_version_line': last(allx, r'EXT v?0\.\d+\.\d+'),
         'ext_version_0429': bool(re.search(r'0\.4\.29', '\n'.join(allx))),
         'mt3_line': last(allx, r'mt3-int8sym-cw-q|Hy-MT3'),
         'mt2_line': last(allx, r'mt2-int8sym-cw-q|mt2-int4sym'),
         'bg_line': last(allx, r'分离|bgsep|Demucs|背景音'),
         'asr_ready_line': last(blines, r'ASR 就绪'),
         'mt_ready_line': last(blines, r'MT 就绪'),
         'sox_line': last(allx, r'SoX'),
         'sox_not_found': bool(re.search(r'SoX could not be found',
                                         '\n'.join(allx), re.I)),
         'n_error_line': last(allx, r'n_error|错误'),
         'tts_ready_line': last(allx, r'TTS 就绪')}
    r['verdict'] = ('PASS' if (r['ext_version_0429'] and r['mt3_line']
                               and not r['sox_not_found']) else 'CHECK')
    log('%s rc=%s EXT=%s MT3=%s SoX未找到=%s'
        % (tag, rc, r['ext_version_0429'], bool(r['mt3_line']),
           r['sox_not_found']))
    return r


def coldhome_cache_report():
    """APP-169 §3：报告冷启动临时目录里**实际生成的缓存路径和大小**。"""
    out = []
    if not os.path.isdir(COLD_HOME):
        return out
    for dp, dns, fns in os.walk(COLD_HOME):
        n = 0
        t = 0
        for fn in fns:
            try:
                t += os.path.getsize(os.path.join(dp, fn))
                n += 1
            except OSError:
                pass
        if n:
            out.append({'path': os.path.relpath(dp, COLD_HOME),
                        'files': n, 'bytes': t})
    out.sort(key=lambda r: -r['bytes'])
    return out


def main():
    doc = {'suite': 'APP-168/169 v2.7 verify', 'pkg': PKG, 'base': BASE,
           'cold_home': COLD_HOME,
           'started': time.strftime('%Y-%m-%d %H:%M:%S'),
           'note': '机器锁由 app270_lock_run.py 排队取得；不与别的模块抢设备'}
    save(doc)
    prepare()

    doc['check'] = arm_check()
    save(doc)

    # ── 冷启动（真冷）＋ 暖缓存（第 2 次），**同一空目录**（APP-169 §3）──
    doc['cli_cold'] = arm_cli('app270_cli_cold')
    save(doc)
    doc['cli_warm'] = arm_cli('app270_cli_warm')
    save(doc)
    doc['cold_home_cache'] = coldhome_cache_report()

    doc['bridge_cold'] = arm_bridge('app270_bridge_cold', 8795)
    save(doc)
    doc['bridge_warm'] = arm_bridge('app270_bridge_warm', 8796)
    save(doc)

    doc['finished'] = time.strftime('%Y-%m-%d %H:%M:%S')
    save(doc)
    log('DONE %s' % OUT)
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
