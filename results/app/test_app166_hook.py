# -*- coding: utf-8 -*-
"""APP-166 §1 hook 修补单测（纯静态 + 真实 guard 调用，不实际改仓库状态）。

用法：python results/app/test_app166_hook.py
"""
import io, json, os, re, subprocess, sys
sys.path.insert(0, os.path.dirname(__file__))
import app163_commit_guard as g

R = []
def ck(name, cond, detail=''):
    R.append((name, bool(cond), detail))

# ── 正 1：.tmp* 路径段被拦（旧实现只看文件名，漏了目录）
ck('P1_tmp_dir_segment',
   g.path_violation('.tmp_recover_app/x.py') is not None,
   str(g.path_violation('.tmp_recover_app/x.py')))
ck('P1b_tmp_nested_segment',
   g.path_violation('a/b/.tmp_stage/z.json') is not None)
# ── 正 2：词表只来自参考源（不含 App 输出路径）
src = io.open('C:/Users/Trekker-PTL/confucius4-openvino/results/app/_app166_make_reference_phrases.py',
              encoding='utf-8').read()
ck('P2_no_app_output_source', 'results/app/' not in src.split('SRC =')[1].split(']')[0])
doc = json.load(io.open('results/app/app166_reference_phrases.json', encoding='utf-8'))
ck('P2b_three_ref_sources', all(v['exists'] for v in doc['sources'].values()),
   str({k: v['exists'] for k, v in doc['sources'].items()}))
ck('P2c_n_phrases', doc['n_phrases'] > 1000, str(doc['n_phrases']))
# ── 正 3：词表内容闸能命中参考片段（取词表首条，去空格后必命中）
keys, used = g.load_corpus()
ck('P3_corpus_nonempty', len(keys) >= 8, str(len(keys)))
probe = keys[0]   # 用完整归一键（截断会破坏子串匹配）
ck('P3b_content_hit', g.residual_of(probe, keys) > 0, probe[:16])
# ── 正 4：提交说明纳入扫描（commit_messages / stdin_push_refs 函数存在）
ck('P4_commit_msg_fn', callable(getattr(g, 'commit_messages', None)))
ck('P4b_stdin_refs_fn', callable(getattr(g, 'stdin_push_refs', None)))
# ── 正 5：解释器 fail-closed 写进四个 hook
for d in ['git_hooks/', '.git/hooks/']:
    for n in ['pre-commit', 'pre-push']:
        t = io.open(d + n, encoding='utf-8').read()
        ck('P5_%s%s' % (d.strip('/'), n), 'exit 2' in t and 'APP-166' in t)
# ── 正 6：§267 更正写入 STATUS（稍后写，先允许缺席，写入后复跑）

# ── 反证 1：去掉路径段逻辑 ⇒ 旧实现放行 .tmp_recover_app/
def old_path_violation(path):
    p = path.replace('\\', '/')
    base = p.rsplit('/', 1)[-1]
    if base.startswith('.tmp'):
        return 'tmp'
    return None
ck('N1_old_misses_tmp_dir', old_path_violation('.tmp_recover_app/x.py') is None)
# ── 反证 2：篡改词表路径 ⇒ fail-closed
old_pf = g.PHRASE_FILE
g.PHRASE_FILE = 'C:/nonexistent/nope.txt'
try:
    g.load_corpus()
    ck('N2_missing_corpus_raises', False)
except Exception:
    ck('N2_missing_corpus_raises', True)
finally:
    g.PHRASE_FILE = old_pf
# ── 反证 3：内容不含任何词表键 ⇒ 不命中
ck('N3_no_hit_plain', g.residual_of('hello world 12345', keys) == 0)
# ── 反证 4：正常 STATUS 修改（路径不违规）
ck('N4_status_allowed', g.path_violation('status/app/STATUS_APP.md') is None)

npass = sum(1 for _, ok, _ in R if ok)
out = {'suite': 'APP-166 §1', 'total': len(R), 'pass': npass,
       'fail': len(R) - npass,
       'results': [{'name': n, 'ok': ok, 'detail': d} for n, ok, d in R]}
print(json.dumps(out, ensure_ascii=False, indent=2))
sys.exit(0 if npass == len(R) else 1)
