# -*- coding: utf-8 -*-
"""APP-167 §1/§3/§4 + APP-165 §2: isolated factory-default runtime measurement.

Must be launched through shared/tools/machine_lock.py run --module app.
Uses the package's own python (APP-120) and a package copy with ONLY the dev
App sources swapped in; no customer package directory is modified.
"""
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
SRC_PKG = os.path.join('C:\\Temp', 'verify_v121_app157', 'LiveCaption_MiniMVP_v1.2.1')
DEV = os.path.join(REPO, 'live_caption')
BASE = os.path.join(ROOT, 'Temp', 'app167_iso_20261202')
OUT = os.path.join(REPO, 'results', 'app', 'app167_runtime_evidence.json')
LOGDIR = os.path.join(REPO, 'results', 'app', 'app167_logs')
os.makedirs(LOGDIR, exist_ok=True)
os.makedirs(BASE, exist_ok=True)

PY = os.path.join(BASE, 'python', 'python.exe')
APPPY = os.path.join(BASE, 'app', 'live_caption_app.py')
WORKER = os.path.join(BASE, 'app', 'tts_worker.py')
AUDIO = os.path.join(BASE, 'test_en_60s.wav')


def junction(dst, src):
    if os.path.exists(dst):
        return
    if os.path.lexists(dst):  # stale junction from a failed run
        subprocess.run(['cmd', '/c', 'rmdir', dst], capture_output=True)
    assert os.path.isdir(src), src
    subprocess.run(['cmd', '/c', 'mklink', '/J', dst, src], capture_output=True)
    assert os.path.exists(dst) and os.path.isdir(dst), (dst, src)


def prepare():
    junction(os.path.join(BASE, 'models'), os.path.join(SRC_PKG, 'models'))
    junction(os.path.join(BASE, 'python'), os.path.join(SRC_PKG, 'python'))
    for d in ('app', 'tools', 'ext', 'docs', 'results'):
        src_d = os.path.join(SRC_PKG, d)
        dst = os.path.join(BASE, d)
        if os.path.isdir(src_d) and not os.path.isdir(dst):
            shutil.copytree(src_d, dst)
    for f in ('live_caption_app.py', 'tts_worker.py', 'app165_finalize.py',
              'bridge_bootstrap.py'):
        shutil.copy2(os.path.join(DEV, f), os.path.join(BASE, 'app', f))
    if not os.path.isfile(AUDIO):
        shutil.copy2(os.path.join(DEV, 'test_en_60s.wav'), AUDIO)
    for d in ('localappdata', 'roaming', 'temp'):
        os.makedirs(os.path.join(BASE, d), exist_ok=True)
    assert os.path.isfile(PY) and os.path.isfile(APPPY) and os.path.isfile(AUDIO)


def env_iso(extra=None):
    e = dict(os.environ)
    for k in list(e):
        if k.startswith('LIVECAP_TTS_CACHE_DIR') or k.startswith('LIVECAP_NPU_TURBO'):
            e.pop(k, None)
    e['LOCALAPPDATA'] = os.path.join(BASE, 'localappdata')
    e['USERPROFILE'] = BASE
    e['HOMEDRIVE'] = os.path.splitdrive(BASE)[0]
    e['HOMEPATH'] = os.path.splitdrive(BASE)[1]
    e['APPDATA'] = os.path.join(BASE, 'roaming')
    e['TEMP'] = e['TMP'] = os.path.join(BASE, 'temp')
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
        v = last(lines, pat)
        m = re.search(pat, v)
        if m:
            return float(m.group(1))
    return None


def run_process(cmd, tag, timeout, env=None, cwd=None, input_bytes=None):
    lp = os.path.join(LOGDIR, tag + '.log')
    t0 = time.perf_counter()
    with io.open(lp, 'wb') as lf:
        p = subprocess.Popen(cmd, stdout=lf, stderr=subprocess.STDOUT,
                             stdin=subprocess.PIPE if input_bytes else subprocess.DEVNULL,
                             env=env or env_iso(), cwd=cwd or BASE)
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
            'lines': lines, 'ready_s': ready_seconds(lines)}


def cli_arm(tag):
    jsonl = os.path.join(BASE, tag + '.tts.jsonl')
    cmd = [PY, APPPY, '--cli', '--source', 'file', '--file', AUDIO,
           '--max-seconds', '60', '--translate', 'zh', '--tts', 'on',
           '--asr-device', 'GPU.0', '--mt-device', 'GPU.0', '--tts-device', 'NPU',
           '--tts-ready-timeout', '600', '--tts-drain-cap', '300',
           '--tts-jsonl', jsonl]
    r = run_process(cmd, tag, 1200)
    n_sent = sum(1 for _ in io.open(jsonl, encoding='utf-8', errors='replace')) \
        if os.path.isfile(jsonl) else 0
    r.update({'n_tts_jsonl': n_sent,
              'ready_wait_line': last(r['lines'], r'收尾等就绪'),
              'drain_line': last(r['lines'], r'收尾排空超时'),
              'first_hint_line': last(r['lines'], r'首次运行需要编译模型'),
              'tick_line': last(r['lines'], r'首次运行编译模型进行中'),
              'dropped_line': last(r['lines'], r'计入丢弃')})
    return r


def bridge_arm(tag, port):
    if tag.endswith('cold'):
        shutil.rmtree(os.path.join(BASE, 'localappdata', 'Confucius4LiveCaption',
                                   'tts_npu_cache'), ignore_errors=True)
    e = env_iso({'EXT_APP_ROOT': BASE, 'EXT_APP_SEARCH_ROOT': BASE,
                 'PYTHONPATH': os.pathsep.join([BASE, os.path.join(BASE, '.runtime_deps')])})
    cmd = [PY, '-m', 'ext.bridge', '--real', '--pipeline', '--target-lang', 'zh',
           '--port', str(port)]
    lp = os.path.join(LOGDIR, tag + '.log')
    t0 = time.perf_counter()
    with io.open(lp, 'wb') as lf:
        p = subprocess.Popen(cmd, stdout=lf, stderr=subprocess.STDOUT,
                             stdin=subprocess.DEVNULL, env=e, cwd=BASE)
        rc = None
        while time.perf_counter() - t0 < 900:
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
                rc = -10  # stopped after readiness landmarks (bridge has no quit)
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
    r = {'tag': tag, 'cmd': cmd, 'rc': rc, 'wall_s': wall, 'log': lp,
         'lines': lines, 'ready_s': ready_seconds(lines)}
    blog = os.path.join(e['LOCALAPPDATA'], 'LiveDubEXT', 'bridge.log')
    blines = io.open(blog, encoding='utf-8', errors='replace').read().splitlines() \
        if os.path.isfile(blog) else []
    r.update({'bridge_log': blog, 'bridge_ready_s': ready_seconds(blines),
              'asr_ready_line': last(blines, r'ASR 就绪'),
              'mt_ready_line': last(blines, r'MT 就绪'),
              'first_hint_line': last(blines + r['lines'], r'首次运行需要编译模型'),
              'tick_line': last(blines + r['lines'], r'首次运行编译模型进行中'),
              'timeout_line': last(blines + r['lines'], r'连接超时|timeout|丢句'),
              'n_log_lines': len(blines)})
    return r


def compile_arm(tag, turbo):
    cache = os.path.join(BASE, 'compile_' + tag)
    shutil.rmtree(cache, ignore_errors=True)
    os.makedirs(cache, exist_ok=True)
    e = env_iso({'LIVECAP_NPU_TURBO': str(turbo), 'LIVECAP_TTS_CACHE_DIR': cache})
    cmd = [PY, WORKER, '--device', 'NPU', '--tts-cache-dir', cache,
           '--model-dir', os.path.join(BASE, 'models', 'qwen3tts')]
    r = run_process(cmd, tag, 900, env=e, cwd=BASE,
                    input_bytes=b'{"cmd":"synth","id":1,"text":"hello"}\n{"cmd":"quit"}\n')
    r.update({'turbo': turbo, 'cache': cache,
              'compile_lines': [ln for ln in r['lines'] if re.search(r'编译|compile|静态桶|模型加载完成', ln)][-40:]})
    return r


def save(doc):
    with io.open(OUT, 'w', encoding='utf-8', newline='\n') as f:
        f.write(json.dumps(doc, ensure_ascii=False, indent=2))


def main():
    mode = os.environ.get('APP167_MODE', 'all')
    if mode == 'bridge_compile' and os.path.isfile(OUT):
        doc = json.loads(io.open(OUT, encoding='utf-8').read())
    else:
        doc = {'suite': 'APP-167 runtime', 'base': BASE, 'src_pkg': SRC_PKG,
               'python': PY, 'started': time.strftime('%Y-%m-%d %H:%M:%S'),
               'env_watch_note': 'machine_lock.py v3.1 env watch writes shared/env_watch/app_*.jsonl'}
    save(doc)
    prepare()
    if mode != 'bridge_compile':
        doc['cli_cold'] = cli_arm('app167_cli_cold')
        save(doc)
        doc['cli_warm'] = cli_arm('app167_cli_warm')
        save(doc)
    doc['bridge_cold'] = bridge_arm('app167_bridge_cold', 8793)
    save(doc)
    doc['bridge_warm'] = bridge_arm('app167_bridge_warm', 8794)
    save(doc)
    doc['compile_abba'] = [compile_arm('app167_compile_A1', 1),
                           compile_arm('app167_compile_B1', 0),
                           compile_arm('app167_compile_B2', 0),
                           compile_arm('app167_compile_A2', 1)]
    doc['finished'] = time.strftime('%Y-%m-%d %H:%M:%S')
    save(doc)
    print('DONE', OUT, flush=True)
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
