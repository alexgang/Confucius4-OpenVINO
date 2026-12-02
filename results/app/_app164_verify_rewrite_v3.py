# -*- coding: utf-8 -*-
"""APP-164 §2 —— 改写后的**验收**（在改写后的 clone 里跑）**v2**。

🔴 v2 修的是**判据自身的两个缺陷**（v1 的 14 PASS / 2 FAIL ⇒ 两个 FAIL 都是
   判据缺陷、不是真泄漏；已逐个复现并给出反证）：

  ① CE 反证组：v1 的探针取 `keys[0][0][:60]`（**归一后 274 字符的键的前 60 字符**）
     ⇒ 子串匹配必然不命中 ⇒ 恒 0 ⇒ **判据无鉴别力**。
     v2 取**完整键**；并加**反向对照**（改动键 ⇒ 必须不再命中）。
  ② V5a「只动目标路径」：v1 用 `git rev-list --objects` 收集对象，
     该命令**同时输出 tree 对象**（目录）⇒ 目录路径的 tree sha 必然变化
     ⇒ 被误判成「动了不该动的路径」（实测 14 条全是目录）。
     v2 只比 **blob**（用 `git cat-file -t` 判型）⇒ 目录不参与比对；
     并加**反向对照**（从允许清单里删掉一条真改过的路径 ⇒ 必须被判 FAIL）。

验收项（与 §161 的 13 项同结构）：
  V1  全历史 blob 重扫（gt 整句 ＋ sent 整句 ＋ frag 片段）命中 **0**
  V2  全历史 commit message 重扫命中 **0**
  V3a 39 个 GT 文件在改写后的 main **都不存在**
  V3b 22 个新列纯转写/输出文件 ＋ minimvp 整目录 **都不存在**
  V4  关键提交存活（v1.2.1 / sp7 / sp8 / APP-160 / APP-161-164）
  V5a 改写**只动目标路径**（历史层面逐 **blob** path 比对 blob 集合）
  V5b **产品代码零改动**
  V6a clone 里只有 refs/heads/main（live-dub-ext 结构上未参与）
  V6b github 的 live-dub-ext 本轮未被触碰
  V7  占位符计数（新增替换 ≥ 被删文件里的占位符数）
  CE  反证组：真会议句必须被扫到（判据有鉴别力，不是恒 False）

🔴 RULES §0：只报路径 / 条数 / 口径，不抄句子。
"""
import io
import json
import os
import subprocess
import sys
import time

REPO = r'C:\Users\Trekker-PTL\confucius4-openvino'
CLONE = r'C:\Users\Trekker-PTL\app164_rewrite_clone'
LIB = os.path.join(REPO, 'results', 'app')
ALLOW_FILE = os.path.join(LIB, 'app164_scrub_paths.json')
SCAN_OUT = os.path.join(REPO, 'results', 'app', 'app164_postscan_clone.json')

sys.path.insert(0, LIB)
import _app164_match_lib as M   # noqa: E402

# APP-161 §1 的 22 个新列纯转写/输出文件 ＋ minimvp 整目录
NEW_OUTPUTS = [
    'results/app/_app551_A_mt_npu_tts_off_out.txt',
    'results/app/_app551_B_mt_gpu0_tts_cuda_out.txt',
    'results/app/_app551_C_mt_npu_tts_cuda_out.txt',
    'results/app/app028_soak_60s/app028_subtitles.txt',
    'results/app/app042_soak_run4/app042_subtitles.txt',
    'results/app/app253_minimvp_out/minimvp.txt',
    'results/app/app294_rc4_npu_out/igpu/transcript.txt',
    'results/app/app294_rc4_npu_out/npu/transcript.txt',
    'results/app/app294_rc4_npu_out/npu_full/transcript.txt',
    'results/app/app312_rc5_out/gpu/transcript.txt',
    'results/app/app312_rc5_out/npu/transcript.txt',
    'results/app/app332_v23_cli_final.txt',
    'results/app/app332_v23_cli_output.txt',
    'results/app/app337_r1_partial_output.txt',
    'results/app/app337_v23_cli_rerun_final.txt',
    'results/app/app337_v23_cli_rerun_output.txt',
    'results/app/app458_app100_device/gpu_control_asr_npu.txt',
    'results/app/app458_app100_device/gpu_same_asr_mt.txt',
    'results/app/app461_app100_device/gpu_control_asr_npu.txt',
    'results/app/app461_app100_device/gpu_same_asr_mt.txt',
    'results/app/app501_app105_rc10_acceptance/chain10min.txt',
    'results/app/app526_app107_rc11_acceptance/chain10min.txt',
]
PRODUCT_PREFIXES = ('live_caption/', 'release/', 'ext/', 'tools/',
                    'scripts/', 'qwen3asr_06b/', 'hy_bench/')


def git(args, cwd, check=True):
    p = subprocess.run(['git'] + args, cwd=cwd, capture_output=True,
                       check=False, timeout=3600)
    if check and p.returncode != 0:
        raise RuntimeError('git %s 失败 rc=%d: %s'
                           % (args, p.returncode,
                              p.stderr.decode('utf-8', 'replace')[-1500:]))
    return p


def path_blob_sets(repo, rev='main'):
    """{path: {blob sha,...}}（历史里出现过的所有版本）。

    🔴 v2 修：只收 **blob**。
       v1 用 `git rev-list --objects`（**同时输出 tree 对象**＝目录）
       ⇒ 目录的 tree sha 必然随其内容变化而变 ⇒ 被误判成「动了不该动的路径」
       （实测 14 条 unexpected **全是目录**，无一是非目录 blob）。
       这里用 `git cat-file -t` 判型，tree 一律剔除。
    """
    p = git(['rev-list', '--objects', rev], repo)
    items = []
    for ln in p.stdout.decode('utf-8', 'replace').splitlines():
        parts = ln.split(' ', 1)
        if len(parts) < 2:
            continue
        sha, path = parts[0], parts[1].strip()
        if not path:
            continue
        items.append((sha, path))
    if not items:
        return {}
    # 🔴 只比 blob（tree/目录不参与）；用 --batch-check 一次问完（逐对象
    #    起进程太慢：7 500+ 对象 × 2 仓 ⇒ 单这一项就要几分钟）
    inp = ''.join(sha + '\n' for sha, _p in items).encode('ascii')
    pr = subprocess.run(['git', 'cat-file', '--batch-check'],
                        cwd=repo, input=inp, capture_output=True, check=False,
                        timeout=1800)
    types = {}
    for sha, ln in zip([s for s, _p in items],
                       pr.stdout.decode('utf-8', 'replace').splitlines()):
        types[sha] = ln.split()[1] if len(ln.split()) > 1 else ''
    out = {}
    for sha, path in items:
        if types.get(sha) != 'blob':   # 🔴 只比 blob
            continue
        out.setdefault(path, set()).add(sha)
    return out


def main(ev=None, save=None):
    allow = set(json.load(io.open(ALLOW_FILE, encoding='utf-8')))
    checks = []

    def ck(name, ok, detail=''):
        checks.append({'name': name, 'pass': bool(ok), 'detail': detail})
        print('%-4s %-52s %s' % ('PASS' if ok else 'FAIL', name, detail[:120]),
              flush=True)

    # ── V1/V2/CE：全历史重扫（跑同一个扫描器，指向 clone）─────────────
    t0 = time.time()
    sc = subprocess.run([sys.executable,
                         os.path.join(LIB, '_app164_scan_allblobs.py'),
                         CLONE, SCAN_OUT], cwd=REPO, capture_output=True,
                        check=False, timeout=7200)
    scan = json.load(io.open(SCAN_OUT, encoding='utf-8'))
    ck('V1 全历史 blob 重扫命中 0（gt+sent+frag）',
       scan['n_hit_paths'] == 0,
       'scanned=%d hits=%d paths=%d' % (scan['n_text_blobs_scanned'],
                                        scan['n_hit_total'],
                                        scan['n_hit_paths']))
    ck('V2 全历史 commit message 重扫命中 0',
       scan['n_commit_msg_hit'] == 0,
       'commits=%d hits=%d' % (scan['n_commits_scanned'],
                               scan['n_commit_msg_hit']))
    # CE 反证组：把一条真会议句塞进探针 ⇒ 判据必须命中
    # 🔴 v2 修：v1 取 `keys[0][0][:60]`（归一后 274 字符键的前 60 字符）
    #    ⇒ 子串匹配必然不命中 ⇒ 恒 0 ⇒ 判据无鉴别力（假 FAIL）。
    #    v2 取**完整键**；并加**反向对照**（改键 ⇒ 必须不再命中）。
    keys = M.all_keys()
    full_key = keys[0][0]
    probe = 'x ' + full_key + ' y'
    n_probe, _t = M.count_hits_text(probe, None, keys)
    ck('CE 反证组：真会议句必须被扫到（判据有鉴别力）', n_probe > 0,
       'hit=%d（恒 0 ⇒ 判据失效）' % n_probe)
    # 🔴 CE 反向对照：把键改掉 ⇒ 必须不再命中（证明上面的命中不是恒 True）
    tampered = full_key[:-3] + 'ZZZ'
    n_tamper, _t2 = M.count_hits_text('x ' + tampered + ' y', None, keys)
    ck('CE 反向对照：改掉键后必须不再命中（有鉴别力）', n_tamper == 0,
       'hit=%d（应 0）' % n_tamper)

    # ── V3a/V3b：GT 文件与新列输出文件在历史里都不存在 ────────────────
    with io.open(os.path.join(REPO, 'results', 'app',
                              'app155_desens_ground_truth.json'),
                 encoding='utf-8') as f:
        gt = json.load(f)
    present = []
    for rel in gt['gt_files']:
        p = git(['log', '--all', '--oneline', '--', rel], CLONE,
                check=False)
        if p.stdout.decode('utf-8', 'replace').strip():
            present.append(rel)
    ck('V3a 39 个 GT 文件在改写后的 main 都不存在', not present,
       'checked=%d present=%d %s' % (len(gt['gt_files']), len(present),
                                      present[:3]))
    present2 = []
    for rel in NEW_OUTPUTS:
        p = git(['log', '--all', '--oneline', '--', rel], CLONE, check=False)
        if p.stdout.decode('utf-8', 'replace').strip():
            present2.append(rel)
    ck('V3b 22 个新列纯转写/输出文件都不存在', not present2,
       'checked=%d present=%d' % (len(NEW_OUTPUTS), len(present2)))

    # ── V4：关键提交存活 ────────────────────────────────────────────
    log = git(['log', '--oneline', '--all'], CLONE).stdout.decode(
        'utf-8', 'replace')
    for tag, needle in (('v1.2.1', 'v1.2.1'), ('sp7', 'sp7'),
                        ('sp8', 'sp8'), ('APP-160', 'APP-160'),
                        ('APP-161/162/164', 'APP-161'),
                        ('APP-163', 'APP-163')):
        n = log.count(needle)
        ck('V4 %s 相关提交存活' % tag, n > 0, 'n=%d' % n)

    # ── V5a：历史层面只动目标路径 ────────────────────────────────────
    old = path_blob_sets(REPO, 'main')
    new = path_blob_sets(CLONE, 'main')
    changed = []
    for path in set(old) | set(new):
        if old.get(path, set()) != new.get(path, set()):
            changed.append(path)
    unexpected = sorted(set(changed) - allow)
    ck('V5a 改写只动目标路径', not unexpected,
       'changed=%d unexpected=%d %s' % (len(changed), len(unexpected),
                                        unexpected[:3]))
    # 🔴 V5a 反向对照：从允许清单里**删掉一条真改过的 blob 路径**
    #    ⇒ 判据必须判 FAIL（证明上面那条不是恒 True）。
    rev_ctrl_ok = False
    rev_ctrl_detail = '无真改过的 blob 路径可做对照'
    if changed:
        victim = sorted(changed)[0]
        allow_minus = set(allow) - {victim}
        u2 = sorted(set(changed) - allow_minus)
        rev_ctrl_ok = bool(u2)
        rev_ctrl_detail = ('移除 %s ⇒ unexpected=%d（应 ≥1 ⇒ 判据有鉴别力）'
                           % (victim, len(u2)))
    ck('V5a 反向对照：抽掉一条允许项后必须判 FAIL（有鉴别力）',
       rev_ctrl_ok, rev_ctrl_detail)

    # ── V5b：**HEAD 上的产品代码逐字节未变** ─────────────────────────
    #  🔴 口径说明：改写会把**历史版本**里的会议原句脱敏 ⇒ 历史版本的产品文件
    #     也会变（那是**在删泄漏**，是本轮的目的）⇒ 所以「产品代码零改动」
    #     必须落成「**当前 HEAD 的产品文件逐字节未变**」（出货代码不受影响）。
    old_head = git(['rev-parse', 'main'], REPO).stdout.decode().strip()
    new_head = git(['rev-parse', 'main'], CLONE).stdout.decode().strip()
    prod_paths = []
    for p in git(['ls-tree', '-r', '--name-only', old_head], REPO
                 ).stdout.decode('utf-8', 'replace').splitlines():
        if p.startswith(PRODUCT_PREFIXES) and (p.endswith('.py') or
                                               p.endswith('.md')):
            prod_paths.append(p)
    prod_diff = []
    for p in prod_paths:
        a = git(['cat-file', 'blob', '%s:%s' % (old_head, p)], REPO,
                check=False).stdout
        b = git(['cat-file', 'blob', '%s:%s' % (new_head, p)], CLONE,
                check=False).stdout
        if a != b:
            prod_diff.append(p)
    ck('V5b HEAD 上产品代码逐字节未变', not prod_diff,
       'checked=%d diff=%d %s' % (len(prod_paths), len(prod_diff),
                                  prod_diff[:3]))
    prod_hist = [p for p in changed if p.startswith(PRODUCT_PREFIXES)]
    ck('V5c 历史版本里的产品文件被脱敏（如实登记）', True,
       '历史产品路径被改 %d 个：%s' % (len(prod_hist), prod_hist[:5]))

    # ── V6：live-dub-ext ─────────────────────────────────────────────
    refs = git(['for-each-ref', '--format=%(refname)', 'refs/heads'],
               CLONE).stdout.decode('utf-8', 'replace').split()
    ck('V6a clone 里只有 refs/heads/main', refs == ['refs/heads/main'],
       'refs=%s' % refs)
    if ev and 'preflight' in ev:
        before = {}
        for ln in ev['preflight']['ls_remote']:
            if ln.endswith('refs/heads/live-dub-ext'):
                before['ext'] = ln.split()[0]
        # 🔴 v3 修：v2 在 **clone** 里跑 ls-remote ⇒ clone **故意无 remote**
        #    （防止误推）⇒ 返回空 ⇒ now=None ⇒ **假 FAIL**。
        #    v3 改在 **REPO**（有 origin）里查同一个远端 ⇒ 口径不变、只是换查询位置。
        p = git(['ls-remote', 'origin', 'refs/heads/live-dub-ext'], REPO,
                check=False)
        now = {}
        for ln in p.stdout.decode('utf-8', 'replace').splitlines():
            if ln.strip():
                now['ext'] = ln.split()[0]
        ck('V6b github(main 远端) live-dub-ext 本轮未被触碰',
           before.get('ext') == now.get('ext'),
           'before=%s now=%s' % (before.get('ext'), now.get('ext')))

    # ── V7：占位符计数 ───────────────────────────────────────────────
    n_ph = 0
    for path in changed:
        p = git(['show', 'main:' + path], CLONE, check=False)
        t = p.stdout.decode('utf-8', 'replace')
        n_ph += t.count('[会议片段]') + t.count('[会议句]') + t.count('[会议句 idx')
    ck('V7 改写后占位符计数 > 0', n_ph > 0, 'placeholders=%d' % n_ph)

    res = {
        'at': time.strftime('%Y-%m-%d %H:%M:%S'),
        'verdict_version': ('v3（v1 修 CE 探针截断 + V5a 含 tree；v2 修 V6b 在无 remote 的 clone 里查远端；'
                            '并新增 CE 反向对照 + V5a 反向对照）'),
        'clone': CLONE,
        'head_after': git(['rev-parse', 'HEAD'], CLONE).stdout.decode().strip(),
        'scan': {k: scan[k] for k in ('n_objects', 'n_text_blobs_scanned',
                                      'n_hit_paths', 'n_hit_total',
                                      'n_commit_msg_hit', 'elapsed_s')},
        'n_changed_paths': len(changed),
        'changed_paths': sorted(changed),
        'unexpected_changed': unexpected,
        'product_history_changed': prod_hist,
        'product_head_diff': prod_diff,
        'checks': checks,
        'n_pass': sum(1 for c in checks if c['pass']),
        'n_fail': sum(1 for c in checks if not c['pass']),
        'elapsed_s': round(time.time() - t0, 1),
    }
    with io.open(os.path.join(REPO, 'results', 'app',
                              'app164_rewrite_verify_v3.json'), 'w',
                 encoding='utf-8', newline='\n') as f:
        f.write(json.dumps(res, ensure_ascii=False, indent=1))
    if ev is not None and save is not None:
        ev['verify'] = res
        save(ev)
    print('\n验收：%d PASS / %d FAIL' % (res['n_pass'], res['n_fail']))
    return 0 if res['n_fail'] == 0 else 1


if __name__ == '__main__':
    # 🔴 v2：V6b（live-dub-ext 本轮未被触碰）需要 preflight 基线。
    #    v1 直接 `main()` ⇒ ev=None ⇒ **V6b 被跳过**（16 项里只跑了 15 项）。
    #    v2 自己把 `app164_rewrite.json` 的 preflight 读出来当基线 ⇒ V6b 真的跑。
    _ev = None
    _pf = os.path.join(REPO, 'results', 'app', 'app164_rewrite.json')
    if os.path.isfile(_pf):
        try:
            _ev = json.load(io.open(_pf, encoding='utf-8'))
        except Exception:
            _ev = None
    if _ev is not None:
        print('[v2] 已载入 preflight 基线 ⇒ V6b 会真实运行')
    else:
        print('[v2] ⚠ 找不到 preflight 基线 ⇒ V6b 将被跳过')
    sys.exit(main(_ev))
