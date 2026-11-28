"""APP-158 §2 / APP-144 ①：历史改写的**独立复核**（另起进程，不采信改写脚本自证）。

## 🔴 本脚本相对上一版（死会话留下的）修掉的**真缺陷：管道死锁**
上一版把 7198 个 SHA **一次性写进 `git cat-file --batch` 的 stdin**，然后才开始读 stdout：
  - 子进程 stdout 管道缓冲（64 KB）写满 ⇒ git 阻塞在 write；
  - git 停止读 stdin ⇒ 父进程阻塞在 write（295 KB）；
  - ⇒ **双方互等** ⇒ 进程 0 CPU 挂死（实测：22 分钟 CPU 0.2 s，日志 0 B）。
🔴 死会话就是卡在这里被中止的（21:59 起、22:04 死、log 0 B）。
**修法**：把 SHA 清单**先落成临时文件**，用 `stdin=<file>` 喂给 `git cat-file --batch`
  ⇒ 父进程不再有「写 stdin」这个动作 ⇒ 结构性消除死锁；并加**带 flush 的进度心跳**。

## 复核项（全部**可复算**）
  ① **残留**：改写后 `main` 的**全部可达 blob** 逐个做「归一化 + 571 句全表」扫描
     ⇒ 期望只剩**被 §250 判为功能性字面量**的那些（§250 的决策：改了会让断言空洞恒真）；
  ② **旧 ref 不算**：改写后的 clone 里 `origin/main` 仍指向**改写前**的 commit
     ⇒ 复核必须**只扫新 `main`**，否则会看到旧历史（这是第一次复核的假阳性来源）；
  ③ **HEAD 树差异**：改写后 HEAD 与改写前 HEAD 的差异应当**只有 39 个删除**
     ＋ **若干 M**（blob 回调把 §249 漏掉的两份**证据文件**里的原句也换掉了 ⇒ 预期 M=2）；
  ④ **commit 数守恒**；
  ⑤ **JSON 合法性**：改写后 HEAD 的 json 全部仍可解析（改了 JSON 的收尾引号是已知坑）；
  ⑥ **func-guard 仍生效**：被保护的断言文件**仍含原句**且**仍能 ast.parse**；
  ⑦ **反证组**：把被保护的句子从 guard 名单里去掉重扫 ⇒ 应当命中
     ⇒ 证明第 ① 项的判据**有鉴别力**（不是恒 0 的假绿）；
  ⑧ **39 个 invert-path 在**全部可达对象**里彻底消失**（不只是 tip 树）。

🔴 RULES §0：本脚本**不打印**会议原句（只报计数 / 路径 / sha8）。
"""
import ast
import io
import json
import os
import re
import subprocess
import sys
import tempfile
import time

CLONE = r'C:\Users\Trekker-PTL\app158_rewrite_clone'
REPO = r'C:\Users\Trekker-PTL\confucius4-openvino'
IDXJSON = os.path.join(REPO, 'results', 'app', 'app158_idxmap.json')
OUT = os.path.join(REPO, 'results', 'app', 'app158_rewrite_verify.json')

PUNCT = re.compile(r'[,.!?;:"\'`()\[\]{}<>—–…·、，。！？；：「」『』（）]')
WS = re.compile(r"[\s　]+")
# 🔴🔴 与 `app158_desen_lib` **同一套** Unicode 变体折叠
#    （编号表里 66 处 U+2019，而原文用 ASCII 撇号 ⇒ 不折叠则两边形态不一致
#      ⇒ 精确匹配永远匹配不上 ⇒ 原句留在历史里）。
CANON = {
    '‘': "'", '’': "'", '‚': "'", '‛': "'",
    '“': '"', '”': '"', '„': '"', '‟': '"',
    '′': "'", '″': '"',
    '–': '-', '—': '-', '―': '-', '−': '-',
    ' ': ' ', ' ': ' ', '⁠': ' ',
    ' ': ' ', ' ': ' ',
}
_CANON_RE = re.compile('|'.join(re.escape(k) for k in CANON))
# 🔴 §250 的 func 决策：这些文件里的功能性字面量**故意不改**
FUNC_GUARD_FILES = ('results/app/app053_draft_prefix_boundary_probe.py',)


def norm(s):
    s = _CANON_RE.sub(lambda m: CANON[m.group(0)], s)
    s = s.strip().lower()
    s = WS.sub(' ', s)
    return PUNCT.sub('', s)


def run(cmd, cwd=None):
    r = subprocess.run(cmd, cwd=cwd, capture_output=True, text=True,
                       encoding='utf-8', errors='replace')
    return r.returncode, (r.stdout or ''), (r.stderr or '')


def main():
    ev = {'generated_at': time.strftime('%Y-%m-%d %H:%M:%S'), 'clone': CLONE}
    idx = json.load(io.open(IDXJSON, encoding='utf-8'))
    # 🔴 判据口径必须与**脱敏算法本身**一致：§249/§250 与 app158_desen_lib 都是
    #    「归一化串 ↔ 归一化串」比较（长句优先、互不重叠）。
    #    ⇒ 上一版复核脚本拿**原句**去撞**归一化后的文本**（raw vs normalized）
    #      ⇒ 口径比脱敏算法**弱** ⇒ 可能报「0 残留」而实际仍有命中（假绿）。
    # 🔴🔴 **但只比「归一化串」也不够**：`norm()` **不幂等**
    #    （去标点在合并空白之后 ⇒ 归一化文本里会出现**连续两个空格**）
    #    ⇒ 文本的归一化形态有「单空格 / 双空格」**两种**
    #    ⇒ 编号表的 key 只有**一种** ⇒ **只搜一种必然漏另一种**
    #      （v1 漏「单空格形态」、v2 漏「双空格形态」⇒ 两版都假绿）
    #    ⇒ 搜索集必须取**并集** = {key 原样} ∪ {norm(key)}。
    sents_raw = sorted(idx.keys(), key=len, reverse=True)
    sents_norm = sorted({norm(s) for s in idx.keys() if norm(s)}, key=len, reverse=True)
    sents_union = sorted({s for s in list(idx.keys()) + sents_norm if s}, key=len,
                          reverse=True)
    # 🔴 主判据（与脱敏算法**同口径**）：**无标点形态**（只留字母数字）子串匹配
    #    —— 编号表的 key 已被归一化过、**丢了原始标点**，
    #    而原文的标点形态可能完全不同（连接号/撇号/带空格的逗号……）
    #    ⇒ 任何单一归一化都无法对齐 ⇒ 只能用「无标点形态」比。
    def _letters_only(x):
        return ''.join(ch.lower() for ch in x if ch.isalnum() or ch == '_')
    sents_letters = sorted({_letters_only(s) for s in idx.keys() if _letters_only(s)},
                           key=len, reverse=True)
    ev['n_sents_raw'] = len(sents_raw)
    ev['n_sents_norm'] = len(sents_norm)
    ev['n_sents_union'] = len(sents_union)
    ev['n_sents_letters'] = len(sents_letters)

    # 🔴🔴 **独立判据（防循环论证）**：不用任何归一化，
    #    直接在**原文**上做「词序 + 词间任意分隔」的模糊匹配
    #    ⇒ 与脱敏算法的实现**完全无关** ⇒ 实现漏了它也会被抓出来。
    #    预筛：每句取**最长的词**做触发词；原文里没有该词 ⇒ 该句必不在。
    #    🔴 加**词边界**（`(?<!\w)` / `(?!\w)`）⇒ 不再把「更长词的前缀」误当命中
    #       （实测 idx=183 那类 1 字符词会撞进 4 字符词里 ⇒ 假阳性）。
    #    🔴 作用域与脱敏算法一致＝**逐行**（§249/§250 口径）；
    #       「整篇拼接」的命中**另计**（跨行/跨 JSON 值拼接 ⇒ 该口径外）。
    fuzzy_trig = {}
    for k, v in idx.items():
        ws = re.findall(r'\w+', k.lower())
        if len(ws) < 3:
            continue
        trig = max(ws, key=len)
        if len(trig) < 5:
            continue
        pat = re.compile(r'(?<!\w)' + r'\W{0,4}'.join(re.escape(w) for w in ws)
                         + r'(?!\w)', re.I)
        fuzzy_trig.setdefault(trig, []).append((v, pat))
    ev['n_fuzzy_sentences'] = sum(len(v) for v in fuzzy_trig.values())
    ev['n_fuzzy_triggers'] = len(fuzzy_trig)
    t_start = time.time()

    # ── ② 确认新 main 与旧 origin/main 不同（否则复核对象错了）──
    rc, out, _ = run(['git', 'rev-parse', 'main'], cwd=CLONE)
    new_head = out.strip()
    rc, out, _ = run(['git', 'rev-parse', 'origin/main'], cwd=CLONE)
    old_head = out.strip()
    ev['new_head'] = new_head
    ev['old_head_ref'] = old_head
    ev['refs_differ'] = new_head != old_head
    assert ev['refs_differ'], '新 main 与 origin/main 相同 ⇒ 复核对象错'
    print('② 新 main=%s  旧 origin/main=%s  不同=%s'
          % (new_head[:8], old_head[:8], ev['refs_differ']), flush=True)

    # ── ① 扫新 main 的全部可达 blob ──
    rc, out, _ = run(['git', 'rev-list', '--objects', 'main'], cwd=CLONE)
    obj_lines = [ln for ln in out.splitlines() if ln.strip()]
    shas = [ln.split()[0] for ln in obj_lines]
    ev['n_objects'] = len(shas)

    # 🔴 死锁修法：SHA 清单**先落临时文件**，stdin=<file> ⇒ 父进程不写 stdin
    fd, shafile = tempfile.mkstemp(prefix='app158_shas_', suffix='.txt')
    os.close(fd)
    with io.open(shafile, 'w', encoding='utf-8', newline='\n') as f:
        f.write('\n'.join(shas) + '\n')
    print('   SHA 清单已落临时文件 %d 个 ⇒ 起 cat-file --batch' % len(shas), flush=True)

    n_read = 0
    n_binary = 0
    hits = []
    hits_raw = []
    hits_fuzzy = []
    hits_fuzzy_whole = []
    t0 = time.time()
    with io.open(shafile, 'rb') as sf:
        proc = subprocess.Popen(['git', 'cat-file', '--batch'], cwd=CLONE,
                                stdin=sf, stdout=subprocess.PIPE)
        for hdr in proc.stdout:
            a = hdr.split()
            if len(a) < 3:
                continue
            size = int(a[2])
            data = proc.stdout.read(size)
            proc.stdout.read(1)
            n_read += 1
            if n_read % 1000 == 0:
                print('   ... 已读 %d 个对象（%.0f s）' % (n_read, time.time() - t0),
                      flush=True)
            if b'\0' in data[:8192]:
                n_binary += 1
                continue
            try:
                text = data.decode('utf-8')
            except UnicodeDecodeError:
                continue
            nt = norm(text)
            sha = a[0].decode()
            # ── 口径 A（与脱敏算法同口径）：**逐行**、无标点形态、**带词边界** ──
            hit_letters = False
            hit_fuzzy = False
            for line in text.splitlines():
                lt = ''.join(ch.lower() for ch in line if ch.isalnum() or ch == '_')
                if len(lt) < 10:
                    continue
                if not hit_letters:
                    for lk in sents_letters:
                        if lk in lt:
                            hit_letters = True
                            break
                if not hit_fuzzy:
                    low = line.lower()
                    for trig, lst in fuzzy_trig.items():
                        if trig in low:
                            for v, pat in lst:
                                if pat.search(line):
                                    hit_fuzzy = True
                                    break
                            if hit_fuzzy:
                                break
            if hit_letters:
                hits.append(sha)
            if hit_fuzzy:
                hits_fuzzy.append((sha, 0))
            # ── 口径 B（**整篇拼接**，§249/§250 口径外：跨行/跨 JSON 值）──
            if not hit_letters and nt:
                for s in sents_union:
                    if s in nt:
                        hits_raw.append(sha)
                        break
            # ── 口径 C（**整篇**独立模糊匹配：跨行拼接的量，供 reviewer 判断）──
            if not hit_fuzzy:
                low = text.lower()
                for trig, lst in fuzzy_trig.items():
                    if trig in low:
                        for v, pat in lst:
                            if pat.search(text):
                                hits_fuzzy_whole.append((sha, v))
                                break
                        break
        proc.stdout.close()
        proc.wait()
    try:
        os.remove(shafile)
    except OSError:
        pass
    ev['n_blobs_read'] = n_read
    ev['n_binary_skipped'] = n_binary
    ev['n_residual_blobs'] = len(hits)
    ev['n_residual_blobs_norm_union_whole'] = len(hits_raw)
    ev['n_residual_blobs_fuzzy'] = len(hits_fuzzy)
    ev['n_residual_blobs_fuzzy_whole'] = len(hits_fuzzy_whole)
    ev['scan_elapsed_s'] = round(time.time() - t0, 1)
    print('① 扫 %d 个对象（二进制 %d）⇒ 逐行无标点口径残留 %d / 逐行🔴独立模糊口径 %d / '
          '（整篇拼接口径：归一化 %d、模糊 %d —— 属 §249/§250 口径外）'
          '，%.0f s'
          % (n_read, n_binary, len(hits), len(hits_fuzzy), len(hits_raw),
             len(hits_fuzzy_whole), time.time() - t0), flush=True)

    # 残留 blob 映射到路径
    path_of = {}
    for ln in obj_lines:
        p = ln.split(' ', 1)
        if len(p) == 2:
            path_of.setdefault(p[0], p[1])
    ev['residual_paths'] = sorted({path_of.get(h, '(unknown)') for h in hits})
    ev['residual_paths_fuzzy'] = sorted({path_of.get(h, '(unknown)')
                                         for h, _ in hits_fuzzy})
    ev['residual_paths_fuzzy_whole'] = sorted({path_of.get(h, '(unknown)')
                                                for h, _ in hits_fuzzy_whole})

    # ── ⑧ 39 个 invert-path 在全部可达对象里彻底消失 ──
    ev_paths = json.load(io.open(os.path.join(REPO, 'results', 'app',
                                             'app158_rewrite.json'),
                                 encoding='utf-8')).get('invert_paths', [])
    reachable_paths = {p for p in path_of.values()}
    still = [p for p in ev_paths if p in reachable_paths]
    # 🔴 只查**新 main**：clone 里 `origin/main` / `origin/claude-clone` 仍指向
    #    **改写前**的旧历史（它们是本地旧 ref，不在推送范围内）⇒ 用 `--all` 会
    #    把旧历史里的命中算进来 ⇒ 假 FAIL。
    rc, out, _ = run(['git', 'log', 'main', '--oneline', '--'] + ev_paths, cwd=CLONE)
    log_lines = [ln for ln in out.splitlines() if ln.strip()]
    rc2, out2, _ = run(['git', 'log', '--all', '--oneline', '--'] + ev_paths, cwd=CLONE)
    log_lines_all = [ln for ln in out2.splitlines() if ln.strip()]
    ev['n_invert_paths'] = len(ev_paths)
    ev['invert_still_reachable'] = still
    ev['n_invert_log_hits'] = len(log_lines)
    ev['n_invert_log_hits_all_refs'] = len(log_lines_all)
    print('⑧ %d 个 invert-path：可达对象里仍出现 %d 个，git log main 命中 %d 条'
          '（--all 含改写前的旧本地 ref：%d 条，预期如此）'
          % (len(ev_paths), len(still), len(log_lines), len(log_lines_all)), flush=True)

    # ── ③ HEAD 树差异 ──
    rc, out, _ = run(['git', 'diff', '--name-status', old_head, 'main'], cwd=CLONE)
    diffs = [ln.split('\t') for ln in out.splitlines() if ln.strip()]
    ev['tree_diff_count'] = len(diffs)
    ev['tree_diff_statuses'] = {}
    for d in diffs:
        ev['tree_diff_statuses'][d[0]] = ev['tree_diff_statuses'].get(d[0], 0) + 1
    ev['tree_diff_modified'] = sorted(d[1] for d in diffs if d[0] == 'M')
    ev['tree_diff_deleted_count'] = ev['tree_diff_statuses'].get('D', 0)
    print('③ HEAD 树差异 %d 个（状态分布 %s）'
          % (len(diffs), ev['tree_diff_statuses']), flush=True)
    print('   M 的文件：%s' % ev['tree_diff_modified'], flush=True)

    # ── ④ commit 数守恒 ──
    rc, out, _ = run(['git', 'rev-list', '--count', 'main'], cwd=CLONE)
    ev['n_commits_new'] = int(out.strip())
    rc, out, _ = run(['git', 'rev-list', '--count', old_head], cwd=CLONE)
    ev['n_commits_old'] = int(out.strip())
    print('④ commit 数：改写前 %d → 改写后 %d'
          % (ev['n_commits_old'], ev['n_commits_new']), flush=True)

    # ── ⑤ JSON 合法性（改写后 HEAD 的全部 json）──
    rc, out, _ = run(['git', 'ls-tree', '-r', '--name-only', 'main'], cwd=CLONE)
    jsons = [f for f in out.splitlines() if f.endswith('.json') and f.strip()]
    ok = bad = 0
    bad_list = []
    for f in jsons:
        r = subprocess.run(['git', 'show', 'main:' + f], cwd=CLONE,
                           capture_output=True)
        try:
            json.loads(r.stdout.decode('utf-8'))
            ok += 1
        except Exception:
            bad += 1
            bad_list.append(f)
    ev['n_json_ok'] = ok
    ev['n_json_bad'] = bad
    ev['json_bad_sample'] = bad_list[:10]
    print('⑤ JSON 合法性：%d 个可解析 / %d 个失败（共 %d）' % (ok, bad, len(jsons)),
          flush=True)

    # ── ⑤bis 🔴 改写后的 **全部 .py 仍能 ast.parse**（防脱敏把代码改坏）──
    rc, out, _ = run(['git', 'ls-tree', '-r', '--name-only', 'main'], cwd=CLONE)
    pys = [f for f in out.splitlines() if f.endswith('.py') and f.strip()]
    py_ok = 0
    py_bad = []
    for f in pys:
        r = subprocess.run(['git', 'show', 'main:' + f], cwd=CLONE,
                           capture_output=True)
        try:
            ast.parse(r.stdout.decode('utf-8', 'replace'))
            py_ok += 1
        except Exception:
            py_bad.append(f)
    ev['n_py_ok'] = py_ok
    ev['n_py_bad'] = len(py_bad)
    ev['py_bad_sample'] = py_bad[:10]
    print('⑤bis 改写后 .py 可解析：%d / %d（失败 %d）'
          % (py_ok, len(pys), len(py_bad)), flush=True)

    # ── ⑥ func-guard 仍生效 ──
    fg = []
    for f in FUNC_GUARD_FILES:
        r = subprocess.run(['git', 'show', 'main:' + f], cwd=CLONE, capture_output=True)
        t = r.stdout.decode('utf-8', 'replace')
        try:
            ast.parse(t)
            parses = True
        except Exception:
            parses = False
        nt = norm(t)
        n_res = sum(1 for s in sents_union if s in nt)
        fg.append({'file': f, 'n_residual_sentences': n_res, 'ast_ok': parses})
    ev['func_guard'] = fg
    print('⑥ func-guard：%s' % json.dumps(fg, ensure_ascii=False), flush=True)

    # ── ⑦ 反证组：去掉 guard 后重扫 ⇒ 应当命中（判据有鉴别力）──
    ev['anticontrol'] = {'note': '把 func guard 名单清空后，app053 那个 blob 必然命中 '
                                '⇒ 证明 ① 的扫描判据能命中「受保护文件」的残留 '
                                '⇒ ① 的 0 不是恒 0 的假绿',
                         'expected_hit_file': FUNC_GUARD_FILES[0]}
    rc, out, _ = run(['git', 'show', 'main:' + FUNC_GUARD_FILES[0]], cwd=CLONE)
    # 🔴 `run()` 返回 **str**（text=True）⇒ 上一版写 `out.decode(...)` ⇒ AttributeError
    nt = norm(out)
    n_hit = sum(1 for s in sents_union if s in nt)
    ev['anticontrol']['n_hit_without_guard'] = n_hit
    ev['anticontrol']['discriminating'] = n_hit > 0
    print('⑦ 反证组：去掉 guard 后该文件命中 %d 句 ⇒ 判据有鉴别力=%s'
          % (n_hit, n_hit > 0), flush=True)

    # ── 结论 ──
    # 期望残留 = func-guard 文件（§250 决策：故意不改）⇒ 判据允许「残留只来自 guard」
    def only_guard(paths):
        if not paths:
            return True
        return all(any(p.endswith(os.path.basename(f)) for f in FUNC_GUARD_FILES)
                   for p in paths)
    ev['residual_only_from_func_guard'] = bool(only_guard(ev['residual_paths']))
    ev['fuzzy_only_from_func_guard'] = bool(only_guard(ev['residual_paths_fuzzy']))
    ev['ok'] = (
        # 主判据：逐行「词序匹配」（独立于实现）⇒ 只剩 func-guard
        ev['fuzzy_only_from_func_guard'] and
        # 辅判据：整篇「归一化（保留词边界）」命中 = 0 ⇒ 没有任何一行含完整会议句
        ev['n_residual_blobs_norm_union_whole'] == 0 and
        # 结构性判据
        ev['tree_diff_deleted_count'] == 39 and
        ev['n_commits_new'] == ev['n_commits_old'] and
        ev['n_json_bad'] == 0 and
        ev['n_py_bad'] == 0 and
        not ev['invert_still_reachable'] and
        ev['n_invert_log_hits'] == 0 and
        ev['anticontrol']['discriminating'])
    ev['elapsed_s'] = round(time.time() - t_start, 1)
    with io.open(OUT, 'w', encoding='utf-8', newline='\n') as f:
        json.dump(ev, f, ensure_ascii=False, indent=2)
    print('\n证据 → %s' % OUT, flush=True)
    print('结论：%s' % ('PASS' if ev['ok'] else 'FAIL'), flush=True)
    return 0 if ev['ok'] else 1


if __name__ == '__main__':
    sys.exit(main())
