# -*- coding: utf-8 -*-
r"""app177_driver.py —— APP-176 §1/§2 的**单次持锁**驱动（A/B 两臂同锁连跑）。

## 为什么必须同一次锁里跑完两臂
「A/B 两臂须同次持锁会话内连跑；顺序对照≠ABBA」⇒ 2026.4.1 与 2026.5
两臂之间**不释放锁**，避免别的模块插进来污染计时/性能。

## 臂
  A = 2026.5（候选包）  B = 2026.4.1（基线包，代码逐字节相同）

## stage
  §1 cold   —— 每臂：空 ov_cache 起一次（冷编译）＋ 再起一次（命中缓存）
  §2 npu_tts —— 每臂：NPU TTS 自检 ＋ 真跑一轮（NaN / EOS / turbo）
  §2 mt     —— 每臂：MT3 GPU.0 greedy 20 句（逐句译文落盘，父进程比对一致率）
  §2 asr    —— 每臂：ASR SPE 0–600 s（转写落盘，父进程算 CER/WER/RTF）
  §2 tts3   —— 每臂：TTS 三轮（失控 / 重合成 / 静音兜底计数）
  §2 bgsep  —— 每臂：Demucs bgsep 加载并出背景音

## 用法
  machine_lock.py run --module app --note "..." -- \
      <pkg>/python/python.exe app177_driver.py --stages cold,npu_tts,mt,asr,tts3,bgsep \
      --cand <2026.5 包> --base <2026.4.1 包> --outdir <结果目录> --wav <wav>
"""
from __future__ import annotations

import argparse
import json
import os
import subprocess
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
REGRESS = os.path.join(HERE, 'app177_regress_v3.py')

#: 20 句 MT 测试集（通用对话字幕，非会议原文）
MT_SENTS = r'C:\Users\Trekker-PTL\confucius4-openvino\results\app\app177_mt_sents.json'
#: ASR 参考转写（离线转写稿，非人工校对稿 ⇒ 口径见 STATUS）
ASR_REF = r'C:\Users\Trekker-PTL\confucius4-openvino\reports\spe_61min_transcript.txt'


def log(m):
    print('[driver] %s' % m, flush=True)


def run_stage(pkg, outdir, stage, wav, extra):
    """跑一个 stage（用**该包自带的 python** ⇒ 依赖只随包分发，APP-120）。"""
    py = os.path.join(pkg, 'python', 'python.exe')
    out = os.path.join(outdir, '%s.json' % stage)
    cmd = [py, REGRESS, '--pkg', pkg, '--out', out, '--stage', stage,
           '--wav', wav] + extra
    log('RUN %s  pkg=%s' % (stage, os.path.basename(pkg)))
    t0 = time.perf_counter()
    try:
        p = subprocess.run(cmd, capture_output=True, text=True,
                           encoding='utf-8', errors='replace', timeout=14400)
        rc, err = p.returncode, (p.stderr or '')[-2500:]
    except subprocess.TimeoutExpired as e:
        rc = -999
        err = 'TIMEOUT: %s' % (e.stdout or '')[-1500:] if isinstance(e.stdout, str) else 'TIMEOUT'
    wall = round(time.perf_counter() - t0, 2)
    log('  -> rc=%s wall=%.1fs out=%s exists=%s' % (rc, wall, out, os.path.exists(out)))
    if rc != 0:
        log('  STDERR: %s' % err[:1500])
    return {'stage': stage, 'pkg': pkg, 'rc': rc, 'wall_s': wall,
            'out': out, 'exists': os.path.exists(out), 'stderr': err}


# ── §2(b) 逐句一致率 ────────────────────────────────────────────────
def cmp_mt(outdir):
    """两版 20 句译文逐句完全一致的比例；不一致只报句号与字数差（不贴原文）。"""
    pa = os.path.join(outdir, 'mt.jsonl')
    pb = os.path.join(outdir, 'mt.jsonl')
    # 两个包各自写自己的 .mt.jsonl（后缀不同）
    return pa


def load_mt(path):
    rows = {}
    if not os.path.exists(path):
        return rows
    for ln in open(path, encoding='utf-8', errors='replace'):
        try:
            d = json.loads(ln)
            rows[d['i']] = d
        except Exception:
            pass
    return rows


def compare_mt(outdir):
    a = load_mt(os.path.join(outdir, 'mt_2025.mt.jsonl'))
    b = load_mt(os.path.join(outdir, 'mt_2024.mt.jsonl'))
    keys = sorted(set(a) & set(b))
    same = 0
    diffs = []
    for k in keys:
        ta, tb = a[k].get('out'), b[k].get('out')
        if ta == tb:
            same += 1
        else:
            la = len(ta or '')
            lb = len(tb or '')
            # 只报句号与字数差（不贴原文）
            da = (ta or '').count('。') + (ta or '').count('.')
            db = (tb or '').count('。') + (tb or '').count('.')
            diffs.append({'i': k, 'len_2025': la, 'len_2024': lb,
                          'dot_2025': da, 'dot_2024': db,
                          'len_delta': la - lb,
                          'err_2025': a[k].get('err'), 'err_2024': b[k].get('err')})
    res = {'n_compared': len(keys), 'n_identical': same,
           'identical_ratio': (same / len(keys)) if keys else None,
           'diffs': diffs}
    with open(os.path.join(outdir, 'mt_compare.json'), 'w', encoding='utf-8',
              newline='\n') as f:
        f.write(json.dumps(res, ensure_ascii=False, indent=2))
    log('MT compare: %d/%d 逐句一致 (%.1f%%)'
        % (same, len(keys), 100.0 * res['identical_ratio'] if keys else 0))
    return res


# ── §2(c) CER / WER ────────────────────────────────────────────────
def norm_text(s):
    """归一：去标点、空白、全角半角统一、小写。"""
    import re
    import unicodedata
    s = unicodedata.normalize('NFKC', s or '').lower()
    s = re.sub(r'[\s\u3000]+', '', s)
    s = re.sub(r'[^\w\u4e00-\u9fff]', '', s)
    return s


def load_ref(path, max_s):
    """参考转写（离线转写稿）：取 [起-止] 段里 t0 < max_s 的文本拼接。"""
    import re
    if not os.path.exists(path):
        return None
    txt = open(path, encoding='utf-8', errors='replace').read()
    out = []
    for m in re.finditer(r'\[\s*([\d.]+)\s*-\s*([\d.]+)\s*\]\s*(.+)', txt):
        t0 = float(m.group(1))
        if t0 >= max_s:
            break
        out.append(m.group(3))
    return ' '.join(out)


def lev(a, b):
    if not a:
        return len(b)
    prev = list(range(len(b) + 1))
    for i, ca in enumerate(a, 1):
        cur = [i]
        for j, cb in enumerate(b, 1):
            cur.append(min(prev[j] + 1, cur[j - 1] + 1, prev[j - 1] + (ca != cb)))
        prev = cur
    return prev[-1]


def cer_wer(ref, hyp):
    r, h = norm_text(ref), norm_text(hyp)
    if not r:
        return None
    dist = lev(r, h)
    cer = dist / len(r)
    # WER：中文按字、英文按词
    def words(s):
        import re
        en = re.findall(r'[a-z0-9]+', s)
        zh = re.findall(r'[\u4e00-\u9fff]', s)
        return len(en) + len(zh)
    wr, wh = words(r), words(h)
    wer = (dist / wr) if wr else None
    return {'cer': round(cer, 6), 'wer': round(wer, 6) if wer is not None else None,
            'ref_chars': len(r), 'hyp_chars': len(h), 'dist': dist,
            'ref_units': wr, 'hyp_units': wh}


def compare_asr(outdir, max_s):
    import re
    ta = os.path.join(outdir, 'asr_2025.asr.txt')
    tb = os.path.join(outdir, 'asr_2024.asr.txt')
    ref = load_ref(ASR_REF, max_s)
    res = {'ref_available': ref is not None, 'ref_chars': len(norm_text(ref)) if ref else 0}
    for tag, p in (('2025', ta), ('2024', tb)):
        hyp = open(p, encoding='utf-8', errors='replace').read() if os.path.exists(p) else ''
        m = cer_wer(ref or '', hyp)
        m['hyp_path'] = p
        m['hyp_raw_chars'] = len(hyp)
        res[tag] = m
    with open(os.path.join(outdir, 'asr_compare.json'), 'w', encoding='utf-8',
              newline='\n') as f:
        f.write(json.dumps(res, ensure_ascii=False, indent=2))
    log('ASR compare: %s' % json.dumps({k: v for k, v in res.items()
                                        if k in ('2025', '2024')}, ensure_ascii=False))
    return res


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--cand', required=True)
    ap.add_argument('--base', required=True)
    ap.add_argument('--outdir', required=True)
    ap.add_argument('--wav', required=True)
    ap.add_argument('--stages', default='cold,npu_tts,mt,asr,tts3,bgsep')
    ap.add_argument('--asr-seconds', type=float, default=600.0)
    ap.add_argument('--tts-rounds', type=int, default=3)
    ap.add_argument('--tts-seconds', type=float, default=120.0)
    ap.add_argument('--cold-seconds', type=float, default=60.0)
    ap.add_argument('--arm-order', default='fwd',
                    choices=['fwd', 'rev', 'abba'])
    a = ap.parse_args()

    os.makedirs(a.outdir, exist_ok=True)
    stages = [s.strip() for s in a.stages.split(',') if s.strip()]
    arms = [('2025', os.path.abspath(a.cand)),
            ('2024', os.path.abspath(a.base))]
    if a.arm_order == 'rev':
        arms = list(reversed(arms))
    elif a.arm_order == 'abba':
        arms = [('2025', os.path.abspath(a.cand)),
                ('2024', os.path.abspath(a.base)),
                ('2024', os.path.abspath(a.base)),
                ('2025', os.path.abspath(a.cand))]
    report = {'started': time.strftime('%Y-%m-%d %H:%M:%S'),
              'stages': stages, 'arms': {}, 'runs': []}

    for stage in stages:
        for tag, pkg in arms:
            outdir_arm = os.path.join(a.outdir, tag)
            os.makedirs(outdir_arm, exist_ok=True)
            extra = []
            if stage == 'mt':
                extra = ['--mt-sents', MT_SENTS, '--mt-device', 'GPU.0',
                         '--mt-tgt', 'zh']
            if stage == 'asr':
                extra = ['--asr-seconds', str(a.asr_seconds)]
            if stage == 'tts3':
                extra = ['--tts-rounds', str(a.tts_rounds),
                         '--tts-seconds', str(a.tts_seconds)]
            if stage == 'cold':
                extra = ['--cold-seconds', str(a.cold_seconds)]
            # 输出目录分离 ⇒ mt/asr 的中间文件不互相覆盖
            tag_suffix = ''
            if len(arms) > 2:
                tag_suffix = '_p%d' % arms.index((tag, pkg))
            out = os.path.join(outdir_arm, '%s%s.json'
                                 % (stage, tag_suffix))
            py = os.path.join(pkg, 'python', 'python.exe')
            cmd = [py, REGRESS, '--pkg', pkg, '--out', out, '--stage', stage,
                   '--wav', a.wav] + extra
            log('RUN stage=%s arm=%s' % (stage, tag))
            t0 = time.perf_counter()
            try:
                p = subprocess.run(cmd, capture_output=True, text=True,
                                   encoding='utf-8', errors='replace',
                                   timeout=14400)
                rc, err = p.returncode, (p.stderr or '')[-2500:]
            except subprocess.TimeoutExpired:
                rc, err = -999, 'TIMEOUT'
            wall = round(time.perf_counter() - t0, 2)
            rec = {'stage': stage, 'arm': tag, 'pkg': pkg, 'rc': rc,
                   'wall_s': wall, 'out': out, 'exists': os.path.exists(out),
                   'stderr': err}
            report['runs'].append(rec)
            log('  -> rc=%s wall=%.1fs' % (rc, wall))
            if rc != 0:
                log('  STDERR %s' % err[:1200])
            # mt/asr 的中间文件移到臂目录（regress 写在 out 同名后缀）
            for suf in ('.mt.jsonl', '.asr.txt'):
                cand_f = out + suf
                if os.path.exists(cand_f):
                    dstf = os.path.join(a.outdir, ('mt_%s.mt.jsonl' % tag)
                                        if suf == '.mt.jsonl'
                                        else ('asr_%s.asr.txt' % tag))
                    try:
                        if os.path.exists(dstf):
                            os.remove(dstf)
                        os.replace(cand_f, dstf)
                    except Exception as e:
                        log('  move fail %s: %s' % (suf, e))

    # 比对
    if 'mt' in stages:
        report['mt_compare'] = compare_mt(a.outdir)
    if 'asr' in stages:
        report['asr_compare'] = compare_asr(a.outdir, a.asr_seconds)
    report['finished'] = time.strftime('%Y-%m-%d %H:%M:%S')
    rp = os.path.join(a.outdir, 'driver_report.json')
    with open(rp, 'w', encoding='utf-8', newline='\n') as f:
        f.write(json.dumps(report, ensure_ascii=False, indent=2))
    log('DONE -> %s' % rp)


if __name__ == '__main__':
    main()
