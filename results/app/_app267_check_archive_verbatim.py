# -*- coding: utf-8 -*-
"""APP-164 §267 —— **反向还原证明**：§228–§266 被归档到 companion 后，旧正文**逐字未变**。

🔴 背景：死会话把 §228–§266 的正文从 `status/app/STATUS_APP.md` **压缩**到
   `status/app/STATUS_APP_sec228_266_detail_20261201.md`（按 APP-052④ 的限额要求）。
   本轮提交把压缩后的 STATUS_APP.md 入库 ⇒ **必须同时确认**：
     ① 被删掉的 §228–§266 正文**逐字**都在 companion 里（不是摘要、不是改写）；
     ② companion 里的内容 == 压缩前旧 HEAD 里的对应正文（**逐字节**）；
     ③ 否则 ⇒ 仓库里**丢正文** ⇒ 阻断。

🔴 判据用「从旧 HEAD（56d71d0b）取原文」作基线 ⇒ 不依赖工作树。
🔴 RULES §0：只报路径与判定，不抄句子。
"""
import hashlib
import io
import json
import os
import re
import subprocess
import sys

REPO = r'C:\Users\Trekker-PTL\confucius4-openvino'
OLD_HEAD = '56d71d0b6b16b17c81611bc375e58be0b9c5ca94'
COMP_REL = 'status/app/STATUS_APP_sec228_266_detail_20261201.md'
COMP = os.path.join(REPO, COMP_REL.replace('/', os.sep))
OUT = os.path.join(REPO, 'results', 'app', 'app267_archive_verbatim.json')

checks = []


def ck(name, ok, detail=''):
    checks.append({'name': name, 'pass': bool(ok), 'detail': str(detail)})
    print('%-4s %-56s %s' % ('PASS' if ok else 'FAIL', name, str(detail)[:110]))


def git_show(rev, path):
    p = subprocess.run(['git', 'show', '%s:%s' % (rev, path)], cwd=REPO,
                       capture_output=True, check=False)
    return p.stdout.decode('utf-8', 'replace')


def sections(text):
    """{节号: 正文块}（以 `## §N ` 标题行开头，到下一个 `## §` 或 EOF）。"""
    out = {}
    idx = [(m.start(), m.group(1)) for m in
           re.finditer(r'^## §(\d+)', text, re.M)]
    for k, (pos, num) in enumerate(idx):
        end = idx[k + 1][0] if k + 1 < len(idx) else len(text)
        out[num] = text[pos:end]
    return out


def main():
    old = git_show(OLD_HEAD, 'status/app/STATUS_APP.md')
    # 🔴 v2 修判据缺陷：v1 用 `io.open(...).read()`（**默认 universal newlines**
    #    ⇒ 把 CRLF 读成 LF）读 companion，而 old 是从 `git show` 拿的**原始字节**
    #    ⇒ 两边口径不一致 ⇒ CRLF 多的节被误判成「正文被改写」（假 FAIL）。
    #    v2 用 `newline=''`（**不做换行翻译**）⇒ 两边都是原始字节 ⇒ 口径一致。
    comp = io.open(COMP, encoding='utf-8', newline='').read()
    old_secs = sections(old)
    comp_secs = sections(comp)

    # 旧 HEAD 里 §228–§266 的节号
    nums = [n for n in old_secs if 228 <= int(n) <= 266]
    ck('①a 旧 HEAD 里有 §228–§266 的节', len(nums) >= 15, 'n=%d' % len(nums))
    ck('①b companion 里有对应节', len([n for n in comp_secs
                                     if 228 <= int(n) <= 266]) >= 15,
       'n=%d' % len([n for n in comp_secs if 228 <= int(n) <= 266]))

    # ② 逐节逐字节相等
    diff = []
    missing = []
    for n in sorted(nums, key=int):
        a = old_secs.get(n)
        b = comp_secs.get(n)
        if a is None:
            missing.append(n)
        elif b is None:
            missing.append(n)
        elif a != b:
            diff.append(n)
    ck('②a 每节在 companion 里都找得到', not missing,
       'missing=%s' % missing[:5])
    ck('②b 每节正文**逐字节**相同（不是摘要/改写）', not diff,
       'differing=%s' % diff[:5])

    # ③ companion 里没有**额外**的、来源不明的 §228–§266 节
    extra = [n for n in comp_secs
             if 228 <= int(n) <= 266 and n not in old_secs]
    ck('③a companion 无来源不明的额外节', not extra, 'extra=%s' % extra[:5])

    # ④ 反证组：把 companion 里任一节的**正文内容**改掉 ⇒ ②b 必须 FAIL（判据有鉴别力）
    #    🔴 v2 修：v1 篡改的是 `§228` 这个**标题编号**（不在节的正文范围内
    #    ⇒ 该节内容没变 ⇒ ②b 不报 ⇒ 反证组「没检出」）。
    #    v2 改成篡改**正文里的一个字符**（取最长节的中段）⇒ 内容真变 ⇒ 必被检出。
    victim = max((n for n in nums if n in comp_secs), key=lambda n: len(comp_secs[n]))
    vb = comp_secs[victim]
    mid = len(vb) // 2
    vb2 = vb[:mid] + ('X' if vb[mid] != 'X' else 'Y') + vb[mid + 1:]
    tampered = comp.replace(vb, vb2, 1)
    t_secs = sections(tampered)
    t_diff = [n for n in sorted(nums, key=int)
              if n in t_secs and old_secs.get(n) != t_secs[n]]
    ck('④a 反证组：篡改 companion 一节正文 ⇒ ②b 会 FAIL（有鉴别力）',
       victim in t_diff, 'victim=§%s detected=%s' % (victim, t_diff[:3]))

    # ⑤ 压缩后的 STATUS_APP.md 里 §228–§266 正文确实**不在**（只留指针行）
    cur = io.open(os.path.join(REPO, 'status', 'app', 'STATUS_APP.md'),
                  encoding='utf-8', newline='').read()
    cur_secs = sections(cur)
    still = [n for n in cur_secs if 228 <= int(n) <= 266]
    ck('⑤a 活文档里已无 §228–§266 的完整节（只留指针行）', not still,
       'still=%s' % still[:5])

    # ⑥ companion 的词表泄漏 0（RULES §0）
    sys.path.insert(0, os.path.join(REPO, 'results', 'app'))
    import _app164_match_lib as M
    keys = M.all_keys()
    n, _t = M.count_hits_text(comp, None, keys)
    ck('⑥a companion 词表命中 0', n == 0, 'hits=%d' % n)

    res = {
        'at': '2026-12-02 09:24',
        'old_head': OLD_HEAD,
        'companion': COMP_REL,
        'companion_bytes': os.path.getsize(COMP),
        'companion_sha256': hashlib.sha256(
            io.open(COMP, 'rb').read()).hexdigest(),
        'n_sections_old': len(nums),
        'sections_missing': missing,
        'sections_differing': diff,
        'checks': checks,
        'n_pass': sum(1 for c in checks if c['pass']),
        'n_fail': sum(1 for c in checks if not c['pass']),
    }
    with open(OUT, 'w', encoding='utf-8', newline='\n') as f:
        f.write(json.dumps(res, ensure_ascii=False, indent=1))
    print('\n反向还原：%d PASS / %d FAIL' % (res['n_pass'], res['n_fail']))
    return 0 if res['n_fail'] == 0 else 1


if __name__ == '__main__':
    sys.exit(main())
