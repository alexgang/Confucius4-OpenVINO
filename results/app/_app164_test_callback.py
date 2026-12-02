# -*- coding: utf-8 -*-
"""APP-164 §2 —— **改写前的回调自检**（在真 clone 上试跑一次 file-info-callback）。

🔴 为什么必须先自检：
   `--file-info-callback` 是把**函数体** exec 进 filter-repo 的回调里
   ⇒ 一旦写错（返回 None / 语法错 / 名单读错），filter-repo 会**崩**或
   **静默不改** ⇒ 浪费一次几十分钟的改写 ⇒ 所以先在**真 clone** 上
   用**真回调文件**跑一遍，确认「命中 ⇒ 真的被替换」。

🔴 自检方式（不改 clone 的历史）：
   ① 复制 clone 的一个命中文件到**临时目录**；
   ② 用**真回调文件**（`_app164_fileinfo_callback.py`）的内容 exec 成函数，
      模拟 filter-repo 的调用方式（filename 是 bytes、value 是带
      `get_contents_by_identifier` / `insert_file_with_contents` 的对象）；
   ③ 断言：命中文件 ⇒ 内容变短且含占位符；**不在名单**的文件 ⇒ 逐字节不变。

🔴 反证组：把文件里的原句删掉 ⇒ 回调**不再**改动它（判据有鉴别力）。
🔴 RULES §0：不打印原句，只报长度与占位符计数。
"""
import io
import json
import os
import shutil
import subprocess
import sys
import tempfile
import time

REPO = r'C:\Users\Trekker-PTL\confucius4-openvino'
LIB = os.path.join(REPO, 'results', 'app')
CLONE = r'C:\Users\Trekker-PTL\app164_rewrite_clone'
CB_FILE = os.path.join(LIB, '_app164_fileinfo_callback.py')
OUT = os.path.join(LIB, 'app164_callback_selftest.json')
sys.path.insert(0, LIB)
import _app164_match_lib as M   # noqa: E402


class FakeValue(object):
    """模拟 filter-repo 的 `value` 对象（只需两个方法）。"""

    def __init__(self):
        self.store = {}
        self.n_insert = 0

    def get_contents_by_identifier(self, blob_id):
        return self.store.get(blob_id)

    def insert_file_with_contents(self, data):
        self.n_insert += 1
        bid = 'new%d' % self.n_insert
        self.store[bid] = data
        return bid


def run_callback(path_bytes, blob_id, value):
    """按 filter-repo 的真实方式调用回调。

    filter-repo 的做法：把回调文件**内容**当成函数体，包进
    `def file_info_callback(filename, mode, blob_id, value):` 里 exec。
    ⇒ 这里完全照做（**不**先裸 exec 一次，那会因 `return` 在函数外而 SyntaxError）。
    """
    src = io.open(CB_FILE, encoding='utf-8').read()
    body = 'def __cb(filename, mode, blob_id, value):\n'
    body += '\n'.join('    ' + ln for ln in src.split('\n'))
    ns2 = {}
    exec(compile(body, CB_FILE, 'exec'), ns2)
    return ns2['__cb'](path_bytes, b'100644', blob_id, value)


def main():
    checks = []

    def ck(name, ok, detail=''):
        checks.append({'name': name, 'pass': bool(ok), 'detail': str(detail)})
        print('%-4s %-52s %s' % ('PASS' if ok else 'FAIL', name, str(detail)[:100]),
              flush=True)

    allow = set(json.load(io.open(os.path.join(LIB,
                                                'app164_scrub_only_paths.json'),
                                 encoding='utf-8')))
    keys = M.all_keys()
    # 取一个**确实有命中**且在 REP 名单里的路径
    scan = json.load(io.open(os.path.join(LIB, 'app164_postscan_clone.json'),
                             encoding='utf-8'))
    cand = [r['path'] for r in scan['paths']
            if r['path'] in allow and r['n_hit_total'] > 0]
    target = cand[0]
    print('测试目标（REP 名单内、有命中）：%s' % target)

    p = subprocess.run(['git', '-C', CLONE, 'show', 'main:%s' % target],
                       capture_output=True)
    orig = p.stdout
    assert orig, '取不到目标文件内容'

    # ① 命中文件 ⇒ 被替换
    v = FakeValue()
    v.store['b1'] = orig
    out_id = run_callback(target.encode('utf-8'), 'b1', v)[2]
    new = v.store.get(out_id, orig)
    if isinstance(new, bytes):
        new = new.decode('utf-8', 'replace')
    n_ph = new.count('[会议片段]') + new.count('[会议句]') + new.count('[会议句 idx')
    ck('① 命中文件被回调替换（内容变短）', len(new) < len(orig),
       'orig=%d new=%d delta=%d' % (len(orig), len(new), len(new) - len(orig)))
    ck('①b 替换后含占位符', n_ph > 0, 'placeholders=%d' % n_ph)
    n_left, _t = M.count_hits_text(new, target, keys)
    ck('①c 替换后命中归零', n_left == 0, 'hits_after=%d' % n_left)

    # ② 不在名单的文件 ⇒ 逐字节不变
    other = 'README.md' if 'README.md' not in allow else 'live_caption/live_caption_app.py'
    v2 = FakeValue()
    v2.store['b2'] = orig
    out2 = run_callback(other.encode('utf-8'), 'b2', v2)[2]
    ck('② 不在名单的路径 ⇒ 内容逐字节不变',
       v2.store.get(out2) == orig, 'unchanged=%s' % (v2.store.get(out2) == orig))

    # ③ 反证组：把**全部**原句去掉 ⇒ 回调不再改动（判据有鉴别力）
    #    🔴 早先版本只去掉**一个** span（该文件有 490 个命中）⇒ 其余命中仍在
    #       ⇒ 回调**理应**继续脱敏 ⇒ 那不是缺陷，是**反证组设计错误**
    #       ⇒ 正确做法：把**所有** span 挖掉（或用一份**完全干净**的文本）
    txt = orig.decode('utf-8', 'replace')
    spans = M.find_spans(txt, keys)
    if spans:
        # 挖掉全部命中 span
        cut = []
        for a, b, _c, _i in spans:
            cut.append((a, b))
        cut.sort(reverse=True)
        s = txt
        for a, b in cut:
            s = s[:a] + s[b:]
        n_left, _t2 = M.count_hits_text(s, target, keys)
        v3 = FakeValue()
        v3.store['b3'] = s.encode('utf-8')
        out3 = run_callback(target.encode('utf-8'), 'b3', v3)[2]
        unchanged = (v3.store.get(out3) == s.encode('utf-8'))
        ck('③ 反证组：去掉全部原句后回调不再改动（有鉴别力）',
           unchanged and n_left == 0,
           'unchanged=%s residual_hits=%d' % (unchanged, n_left))
    else:
        ck('③ 反证组：去掉全部原句后回调不再改动（有鉴别力）', False,
           '目标无命中 span（异常）')

    res = {
        'at': time.strftime('%Y-%m-%d %H:%M:%S'),
        'target': target,
        'n_allow': len(allow),
        'checks': checks,
        'n_pass': sum(1 for c in checks if c['pass']),
        'n_fail': sum(1 for c in checks if not c['pass']),
    }
    with io.open(OUT, 'w', encoding='utf-8', newline='\n') as f:
        f.write(json.dumps(res, ensure_ascii=False, indent=1))
    print('CALLBACK SELFTEST: PASS %d / FAIL %d ⇒ %s'
          % (res['n_pass'], res['n_fail'], OUT))
    return 0 if res['n_fail'] == 0 else 1


if __name__ == '__main__':
    sys.exit(main())
