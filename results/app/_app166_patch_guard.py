# -*- coding: utf-8 -*-
"""APP-166 §1：修补 app163_commit_guard.py（路径段/提交说明/stdin refs）。"""
import os, shutil, ast
P = 'results/app/app163_commit_guard.py'
b = open(P, 'rb').read()
assert b.count(b'\r\n') == 0
s = b.decode('utf-8')
ops = []
def rep(old, new, tag):
    global s
    c = s.count(old)
    assert c == 1, (tag, c)
    s = s.replace(old, new, 1)
    ops.append(tag)

rep("""    base = p.rsplit('/', 1)[-1]
    low = p.lower()
    ext = os.path.splitext(base)[1].lower()
    if base.startswith(GLOBAL_BLOCK_PREFIX):
        return 'tmp 文件（`.tmp*`）'""",
"""    base = p.rsplit('/', 1)[-1]
    low = p.lower()
    ext = os.path.splitext(base)[1].lower()
    # 🔴🔴🔴 APP-166 §1：`.tmp*` 按**路径段**拦（旧只看文件名 ⇒ 漏了
    #   `.tmp_recover_app/` 这类目录）⇒ 任一段以 .tmp 开头即拦。
    for seg in p.split('/'):
        if seg.lower().startswith(GLOBAL_BLOCK_PREFIX):
            return 'tmp 路径段（`%s`）' % seg""", 'tmp_pathseg')

NUL = chr(0)
rep("""def main():
    ap = argparse.ArgumentParser()""",
"""def commit_messages(base):
    \"\"\"APP-166 §1：扫描范围加**提交说明**（要推范围内的 commit message）。\"\"\"
    rc, out = run(['git', 'log', '--format=%H%x00%B%x00',
                   '%s..HEAD' % base])
    raw = out.decode('utf-8', 'replace')
    parts = raw.split(chr(0))
    msgs = []
    for i in range(1, len(parts), 2):
        if i < len(parts):
            msgs.append((parts[i - 1][:8], parts[i]))
    return msgs


def stdin_push_refs():
    \"\"\"APP-166 §1：pre-push 读 stdin 里实际要推的 refs（不写死 origin/main..HEAD）。

    stdin 每行：``<local_ref> <local_sha> <remote_ref> <remote_sha>``。
    \"\"\"
    out = []
    try:
        for ln in sys.stdin.read().splitlines():
            f = ln.split()
            if len(f) >= 4:
                out.append((f[0], f[1], f[2], f[3]))
    except Exception:
        pass
    return out


def main():
    ap = argparse.ArgumentParser()""", 'helper_fns')

rep("""    else:
        base, commits, items3 = push_entries()
        print('[commit_guard] 推送范围 %s..HEAD ＝ %d 个提交 / %d 个改动 blob'
              % (base, len(commits), len(items3)))""",
"""    else:
        base, commits, items3 = push_entries()
        # APP-166 §1：读 stdin 里实际要推的 refs（写进证据，不写死范围）
        refs = stdin_push_refs()
        print('[commit_guard] pre-push stdin refs（APP-166 §1）：%d 条' % len(refs))
        print('[commit_guard] 推送范围 %s..HEAD ＝ %d 个提交 / %d 个改动 blob'
              % (base, len(commits), len(items3)))
        # APP-166 §1：提交说明纳入内容闸
        for c8, msg in commit_messages(base):
            n = residual_of(msg, keys)
            if n:
                content_hits.append({'path': '<commit-msg:%s>' % c8,
                                     'n_hit_keys': n})""", 'wire_msg')

rep("""    path_hits = []
    content_hits = []
    n_scan = 0""",
"""    path_hits = []
    content_hits = []
    n_scan = 0
    refs = []""", 'init_refs')

rep("""            f.write(json.dumps({'mode': a.mode, 'n_corpus': len(keys),
                                'n_scanned': n_scan,""",
"""            f.write(json.dumps({'mode': a.mode, 'n_corpus': len(keys),
                                'n_scanned': n_scan,
                                'push_refs': refs,""", 'json_refs')

ast.parse(s)
tmp = P + '.app166.tmp'
with open(tmp, 'w', encoding='utf-8', newline='\n') as f:
    f.write(s)
os.replace(tmp, P)
assert open(P, encoding='utf-8').read() == s
print('OK ops=', ops, 'bytes', len(b), '->', len(s.encode('utf-8')))
