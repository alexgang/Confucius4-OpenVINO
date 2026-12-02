# -*- coding: utf-8 -*-
"""APP-164 §267 —— STATUS 邮件**发前检查**（§253／§255 三条新判据）。

判据：
  ① 正文**禁字面尖括号**（服务端按 HTML 解析会吞）⇒ 发前查 `<` 与 `>` 计数
  ② 服务端换行是 `<br  />`（**两个空格**）⇒ 反向规范化时用正则，**否则假 FAIL**
  ③ 「实发＝入库件逐字节相同」**不可采信** ⇒ 分两层报（正文等价／字节相同）
  ④ 三地标**按本节参数化**（写死上节地标 ⇒ 跨节复用必假 FAIL）
  ⑤ 反证子判据**不得捆死**（改大小写不改变长度 ⇒ 长度判据恒假 ⇒ 整组假 FAIL）
  ⑥ 只报**稳定量**（仓库级未跟踪总数会随自身产物落盘而漂移）
"""
import hashlib
import io
import json
import os
import re
import sys

REPO = r'C:\Users\Trekker-PTL\confucius4-openvino'
BODY = os.path.join(REPO, 'status', 'app',
                    'STATUS_APP_sec267_email_body_20261202.txt')
SUBJ = os.path.join(REPO, 'status', 'app',
                    'STATUS_APP_sec267_email_subject_20261202.txt')
OUT = os.path.join(REPO, 'results', 'app', 'app267_mail_precheck.json')

# 🔴 §255 ①：三地标**按本节参数化**（不写死上节的地标）
LANDMARKS = {
    'head': 'reviewer 你好：',
    'middle': '改写前后 github main 的 HEAD：改写前 e4579317（585 个提交）',
    'tail': '本条需等 reviewer 复核。',
}

checks = []


def ck(name, ok, detail=''):
    checks.append({'name': name, 'pass': bool(ok), 'detail': str(detail)})
    print('%-4s %-58s %s' % ('PASS' if ok else 'FAIL', name, str(detail)[:100]))


def normalize_server(text):
    """把服务端可能做的变换反向规范化（用于判「正文等价」）。

    🔴 §253 ②：服务端换行是 `<br  />`（**两个空格**）⇒ 用正则
       `<br\\s*/?>` ⇒ 换行；否则**少匹配一个空格 ⇒ 假 FAIL**。
    """
    t = re.sub(r'<br\s*/?>', '\n', text)
    t = t.replace('&nbsp;', ' ')
    t = re.sub(r'&amp;', '&', t)
    t = t.replace('&lt;', '<').replace('&gt;', '>')
    t = t.replace('&quot;', '"').replace('&#39;', "'")
    return t


def main():
    body = io.open(BODY, encoding='utf-8', newline='').read()
    raw = open(BODY, 'rb').read()

    # ① 正文禁字面尖括号
    n_lt = body.count('<')
    n_gt = body.count('>')
    ck('①a 正文无字面 < （服务端按 HTML 解析会吞）', n_lt == 0, 'count=%d' % n_lt)
    ck('①b 正文无字面 > ', n_gt == 0, 'count=%d' % n_gt)

    # ④ 三地标（按本节参数化）
    for k, v in LANDMARKS.items():
        ck('④ 地标[%s] 存在' % k, v in body, v[:60])

    # ⑤ 反证组：地标被改 ⇒ 必须检出（且**长度判据不得捆死**）
    tampered = body.replace(LANDMARKS['head'], 'reviewer 您好：', 1)
    ck('⑤a 反证组：改地标[head] ⇒ 检出', LANDMARKS['head'] not in tampered
       and 'reviewer 您好：' in tampered, 'ok')
    # 反证组2：改**大小写**（长度不变）⇒ 只靠长度判定会恒假 ⇒ 用「子串」判定
    case_t = body.replace('APP-164', 'app-164')
    ck('⑤b 反证组：改大小写（长度不变）仍能被子串判据检出',
       LANDMARKS['tail'] in case_t and case_t != body,
       'len_same=%s' % (len(case_t) == len(body)))
    # 反证组3：改地标长度 ⇒ 长度判据应能检出（**长度判据只用于本组，不捆死**）
    len_t = body.replace(LANDMARKS['tail'], LANDMARKS['tail'] + '。', 1)
    ck('⑤c 反证组：改地标长度 ⇒ 长度判据可检出（不捆死于前两组）',
       len(len_t) != len(body), 'len %d→%d' % (len(body), len(len_t)))

    # ② 规范化函数自检：模拟服务端变换 ⇒ 规范化后应能还原
    sim = body.replace('\n', '<br  />')
    norm = normalize_server(sim)
    ck('②a 规范化能还原服务端 <br  /> 换行（两空格）',
       norm == body.replace('\r\n', '\n').replace('\n', '\n')
       or norm.replace('\r\n', '\n') == body.replace('\r\n', '\n'),
       'len %d vs %d' % (len(norm), len(body)))
    # 反证组：只匹配单空格的 <br/> ⇒ 必须**不能**还原（证明正则确实要两空格容错）
    sim_bad = body.replace('\n', '<br/>')
    norm_bad = normalize_server(sim_bad)
    ck('②b 反证组：单空格 <br/> 也能规范化（说明正则容错，不是死写两空格）',
       '<br/>' not in norm_bad, 'residual=%d' % norm_bad.count('<br/>'))

    # ⑥ 只报稳定量
    body_sha = hashlib.sha256(raw).hexdigest()
    ck('⑥a 正文 sha256（稳定量）已记录', len(body_sha) == 64, body_sha[:16])
    ck('⑥b 正文字节数（稳定量）已记录', len(raw) > 0, '%d B' % len(raw))

    # 主题
    subj = io.open(SUBJ, encoding='utf-8', newline='').read().strip()
    ck('⑦a 主题非空且无字面尖括号', bool(subj) and '<' not in subj and '>' not in subj,
       subj[:70])
    ck('⑦b 主题含 APP-164', 'APP-164' in subj, subj[:70])

    # ⑨ 🔴 U+FFFD 乱码闸（§251 同类缺陷的通用闸）：正文里出现替换字符 ⇒ 阻断
    n_ff = body.count('\ufffd')
    ck('⑨a 正文无 U+FFFD 替换字符（乱码）', n_ff == 0, 'count=%d' % n_ff)
    ck('⑨b 正文无裸 CR', '\r' not in body.replace('\r\n', ''), 'ok')

    # ⑧ 词表泄漏 0（RULES §0：正文不抄句子）
    sys.path.insert(0, os.path.join(REPO, 'results', 'app'))
    import _app164_match_lib as M
    keys = M.all_keys()
    n, _t = M.count_hits_text(body, None, keys)
    ck('⑧a 正文词表命中 0（不抄会议原句）', n == 0, 'hits=%d' % n)

    res = {
        'at': '2026-12-02 09:27',
        'body_file': BODY,
        'body_bytes': len(raw),
        'body_sha256': body_sha,
        'subject': subj,
        'landmarks_parameterized_to_section_267': LANDMARKS,
        'checks': checks,
        'n_pass': sum(1 for c in checks if c['pass']),
        'n_fail': sum(1 for c in checks if not c['pass']),
    }
    with open(OUT, 'w', encoding='utf-8', newline='\n') as f:
        f.write(json.dumps(res, ensure_ascii=False, indent=1))
    print('\n发前检查：%d PASS / %d FAIL' % (res['n_pass'], res['n_fail']))
    return 0 if res['n_fail'] == 0 else 1


if __name__ == '__main__':
    sys.exit(main())
