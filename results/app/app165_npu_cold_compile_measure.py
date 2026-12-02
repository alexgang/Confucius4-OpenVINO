# -*- coding: utf-8 -*-
"""APP-165 §2：NPU TTS 冷编译 +430 s 分项测量（空缓存，turbo 0/1 各两次交替）。

🔴 本脚本是**长作业**：4 次冷编译，每次可达 ~430 s ⇒ 约 30 分钟。
🔴 必须由 `machine_lock.py run --module app` 持锁运行；锁被占就排队，不抢。
🔴 只测**编译/模型加载**耗时（不跑 5 分钟素材推理）；空缓存写独立临时目录。
🔴 依赖只随包分发 ⇒ harness 必须用**包内 python**（APP-120）。

用法：
  python shared/tools/machine_lock.py run --module app \
      --note "APP-165 §2 NPU cold compile turbo 0/1 ABBA" -- \
      <sp8 包内 python.exe> results/app/app165_npu_cold_compile_measure.py \
      --pkg <SpecialMVP 包目录> --out <结果 json>

输出：每个子模型/静态桶的编译秒数（从 tts_worker 的 `模型加载完成 X s` 日志
与 engine 的分项 log 解析），turbo=0/1 各两次、交替顺序 1,0,0,1（ABBA）。
"""
import argparse, io, json, os, re, shutil, subprocess, sys, tempfile, time

ap = argparse.ArgumentParser()
ap.add_argument('--pkg', required=True)
ap.add_argument('--out', required=True)
ap.add_argument('--worker-timeout', type=float, default=900.0)
a = ap.parse_args()

PKG = os.path.abspath(a.pkg)
WORKER = os.path.join(PKG, 'app', 'tts_worker.py')
PY = sys.executable

# 空缓存目录（每次臂独立，避免暖缓存污染）
BASE = tempfile.mkdtemp(prefix='app165_npu_cold_')
ARMS = [(1, 'A1'), (0, 'B1'), (0, 'B2'), (1, 'A2')]   # ABBA 交替
LOG_RE = re.compile(r'编译|compile|\bbucket\b|静态桶|模型加载完成\s+([\d.]+)s')

results = []
for turbo, arm in ARMS:
    cache = os.path.join(BASE, 'cache_' + arm)
    os.makedirs(cache, exist_ok=True)
    env = dict(os.environ)
    env['LIVECAP_NPU_TURBO'] = str(turbo)
    env['LIVECAP_TTS_CACHE_DIR'] = cache
    # 只发 quit ⇒ worker 起来编译完就退，不跑推理
    cmd = [PY, WORKER, '--device', 'NPU', '--tts-cache-dir', cache]
    t0 = time.perf_counter()
    try:
        p = subprocess.run(cmd, input=b'{"cmd":"quit"}\n',
                           stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                           env=env, timeout=a.worker_timeout, cwd=PKG)
        out = p.stdout.decode('utf-8', 'replace')
        rc = p.returncode
    except subprocess.TimeoutExpired as e:
        out = (e.stdout or b'').decode('utf-8', 'replace')
        rc = -999
    wall = round(time.perf_counter() - t0, 2)
    lines = [ln for ln in out.splitlines() if LOG_RE.search(ln)]
    m = re.search(r'模型加载完成\s+([\d.]+)s', out)
    results.append({'arm': arm, 'turbo': turbo, 'wall_s': wall,
                    'load_s': float(m.group(1)) if m else None,
                    'rc': rc, 'compile_log_lines': len(lines),
                    'compile_log': lines[-40:]})   # 不抄会议内容（只编译日志）

doc = {'suite': 'APP-165 §2 NPU cold compile',
       'pkg': PKG, 'python': PY, 'arms': results,
       'order': 'ABBA (1,0,0,1)',
       'note': '空缓存独立目录；只测编译/加载，不跑素材推理；'
               '必须持 MACHINE_LOCK 运行'}
with io.open(a.out, 'w', encoding='utf-8', newline='\n') as f:
    f.write(json.dumps(doc, ensure_ascii=False, indent=2))
print(json.dumps({'out': a.out, 'arms': len(results)}, ensure_ascii=False))
shutil.rmtree(BASE, ignore_errors=True)
