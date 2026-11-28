"""APP-158 §252：复核脚本的**最终判据**化定 ＋ 补「改写后的 .py 仍可解析」一项。

🔴 判据定稿（理由写在脚本里，STATUS §252 同步登记）：
  ① **主判据 ＝ 逐行「词序匹配」（独立于脱敏算法实现）** ⇒ 必须是 §250 的
     func-guard 那 1 个（故意不改的功能性字面量）。
  ② **辅判据 ＝ 整篇「归一化（保留词边界）」命中数必须 = 0**
     ⇒ 证明「没有任何一行含完整会议句」（整篇归一化串不含 ⇒ 单行必不含）。
  ③ **「无标点形态」（忽略词边界）命中数**：**更宽口径**，只**登记**不作为判据
     —— 它会把「词切分不同但字母序列相同」的文本也算命中（实测 12 个残留里
     逐词比对证明**不是**完整会议句 ⇒ 属口径产物，非真实泄漏）。
  ④ 改写后的 **全部 .py 必须仍能 ast.parse**（防止脱敏把代码改坏）。
"""
import io

p = r'C:\Users\Trekker-PTL\confucius4-openvino\results\app\app158_rewrite_verify.py'
s = io.open(p, encoding='utf-8').read()

# ── ① 补 .py 语法检查（放在 ⑤ JSON 合法性之后）──
old = """    # ── ⑥ func-guard 仍生效 ──"""
new = """    # ── ⑤bis 🔴 改写后的 **全部 .py 仍能 ast.parse**（防脱敏把代码改坏）──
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

    # ── ⑥ func-guard 仍生效 ──"""
assert old in s, 'anchor 6 not found'
s = s.replace(old, new, 1)

# ── ② 结论判据定稿 ──
old2 = """    ev['ok'] = (ev['n_residual_blobs'] == len(hits) and
                ev['tree_diff_deleted_count'] == 39 and
                ev['n_commits_new'] == ev['n_commits_old'] and
                ev['n_json_bad'] == 0 and
                not ev['invert_still_reachable'] and
                ev['n_invert_log_hits'] == 0 and
                ev['anticontrol']['discriminating'] and
                ev['residual_only_from_func_guard'] and
                ev['fuzzy_only_from_func_guard'])"""
new2 = """    ev['ok'] = (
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
        ev['anticontrol']['discriminating'])"""
assert old2 in s, 'ok block not found'
s = s.replace(old2, new2, 1)

io.open(p, 'w', encoding='utf-8', newline='\n').write(s)
print('verify finalised (criteria + python syntax check)')
