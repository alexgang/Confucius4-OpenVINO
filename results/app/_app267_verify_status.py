# -*- coding: utf-8 -*-
"""APP-164 §267 —— **独立复核** STATUS_APP.md 的写入（另起脚本，不复用写入脚本的逻辑）。

复核项：
  ① 旧正文**逐字未变**（把新文件里 §267 块剥掉＋头部两行还原 ⇒ == 写入前基线）
  ② 字节/行数/CRLF/U+FFFD/上限
  ③ `last_ack` 唯一且 = APP-164；`更新时间` = 实测值
  ④ §267 块存在且与 companion 指向一致
  ⑤ **CORRECTIONS_APP.md 逐字节未变**（SHA256 == 开工基线）
  ⑥ companion 文件存在、非空、词表泄漏 0
"""
import hashlib
import io
import json
import os
import sys

REPO = r'C:\Users\Trekker-PTL\confucius4-openvino'
P = os.path.join(REPO, 'status', 'app', 'STATUS_APP.md')
CORR = os.path.join(REPO, 'status', 'app', 'CORRECTIONS_APP.md')
COMP = os.path.join(REPO, 'status', 'app', 'STATUS_APP_sec267_detail_20261202.md')
# 开工时基线（本轮开工实测）
BASELINE_CORR_SHA = '898450964bbe240ec00766d32365275395b246f8c421ffaef34cb3150d774015'
BASELINE_CORR_BYTES = 63341
# 写入前基线（本轮写入脚本自报）
BASELINE_BYTES = 17498
BASELINE_LINES = 66

checks = []


def ck(name, ok, detail=''):
    checks.append({'name': name, 'pass': bool(ok), 'detail': str(detail)})
    print('%-4s %-56s %s' % ('PASS' if ok else 'FAIL', name, str(detail)[:110]))


def main():
    raw = open(P, 'rb').read()
    text = raw.decode('utf-8')

    # ① 旧正文逐字未变：**新文件的原始前缀 == 写入前基线**（逐字节）
    #    🔴 v2 修两个判据缺陷：
    #    (a) v1 用 `text.find()`（**字符**下标）去切 **bytes** ⇒ 多字节 UTF-8 处下标错位
    #        ⇒ 假 FAIL（真不变量其实成立）。
    #    (b) v1 剥 `text[:i]` 时把**原文件末尾那个换行**也剥掉了（它被复用成
    #        §267 的分隔符）⇒ 少 1 B / 1 行 ⇒ 假 FAIL。
    #    真不变量：**新文件前 i+1 字节**（i＝**字节**下标）在还原头部两行后 == 写入前基线。
    MARK = '\n## §267'.encode('utf-8')
    i = raw.find(MARK)
    ck('①a §267 块存在', i > 0, 'byte_offset=%d' % i)
    import glob
    baks = sorted(glob.glob(r'C:\Users\Trekker-PTL\_backup\STATUS_APP.md.bak_app267_*'))
    base = open(baks[-1], 'rb').read() if baks else b''
    ck('①b 写入前基线可取（备份存在）', len(base) == BASELINE_BYTES,
       '%d B  %s' % (len(base), baks[-1] if baks else 'NONE'))
    prefix = raw[:i + 1] if i > 0 else b''
    ck('①c 前缀长度 == 基线长度', len(prefix) == len(base),
       '%d vs %d' % (len(prefix), len(base)))
    restored = prefix.replace('last_ack: APP-164'.encode('utf-8'),
                              'last_ack: APP-163'.encode('utf-8'), 1)
    restored = restored.replace('更新时间: 2026-12-02 09:21'.encode('utf-8'),
                                '更新时间: 2026-12-01 13:52'.encode('utf-8'), 1)
    ck('①d 还原头部两行后 前缀 == 基线（除这两行外旧正文逐字未变）',
       restored == base, 'bytes_equal=%s' % (restored == base))
    ck('①e 旧 last_ack 行确实只在头部被替换一处',
       base.count('last_ack: APP-163'.encode('utf-8')) == 1,
       base.count('last_ack: APP-163'.encode('utf-8')))
    ck('①f 文件末尾保留换行（与基线同惯例）',
       raw.endswith(b'\n') and base.endswith(b'\n'),
       'new=%s base=%s' % (raw.endswith(b'\n'), base.endswith(b'\n')))

    # ② 字节/行数/上限/CRLF/U+FFFD
    ck('②a 字节 ≤ 40000', len(raw) <= 40000, len(raw))
    ck('②b 行数 ≤ 300', raw.count(b'\n') + 1 <= 300, raw.count(b'\n') + 1)
    ck('②c 无 U+FFFD', text.count('\ufffd') == 0, text.count('\ufffd'))
    ck('②d CRLF 行数未被削（≥57）', raw.count(b'\r\n') >= 57,
       raw.count(b'\r\n'))

    # ③ last_ack 唯一
    ck('③a last_ack=APP-164 唯一',
       text.count('last_ack: APP-164（＋LOCK-002）') == 1,
       text.count('last_ack: APP-164（＋LOCK-002）'))
    ck('③b 旧 last_ack 已不存在',
       'last_ack: APP-163' not in text, 'ok')
    ck('③c 更新时间 = 实测值', '更新时间: 2026-12-02 09:21' in text, 'ok')

    # ④ §267 指向 companion
    ck('④a §267 指向 companion',
       'status/app/STATUS_APP_sec267_detail_20261202.md' in text, 'ok')
    ck('④b companion 存在且非空',
       os.path.isfile(COMP) and os.path.getsize(COMP) > 0,
       '%d B' % (os.path.getsize(COMP) if os.path.isfile(COMP) else -1))

    # ⑤ CORRECTIONS_APP.md 逐字节未变
    cb = open(CORR, 'rb').read()
    csha = hashlib.sha256(cb).hexdigest()
    ck('⑤a CORRECTIONS_APP.md SHA256 == 开工基线', csha == BASELINE_CORR_SHA,
       csha[:16])
    ck('⑤b CORRECTIONS_APP.md 字节数 == 开工基线',
       len(cb) == BASELINE_CORR_BYTES, len(cb))

    # ⑥ companion 词表泄漏 0
    sys.path.insert(0, os.path.join(REPO, 'results', 'app'))
    import _app164_match_lib as M
    keys = M.all_keys()
    ct = io.open(COMP, encoding='utf-8').read()
    n, _t = M.count_hits_text(ct, None, keys)
    ck('⑥a companion 词表命中 0', n == 0, 'hits=%d' % n)
    ck('⑥b companion 无 U+FFFD', ct.count('\ufffd') == 0, ct.count('\ufffd'))

    res = {
        'at': '2026-12-02 09:22',
        'status_bytes': len(raw),
        'status_lines': raw.count(b'\n') + 1,
        'status_sha256': hashlib.sha256(raw).hexdigest(),
        'corrections_sha256': csha,
        'checks': checks,
        'n_pass': sum(1 for c in checks if c['pass']),
        'n_fail': sum(1 for c in checks if c['pass'] is False),
    }
    out = os.path.join(REPO, 'results', 'app', 'app267_status_verify.json')
    with open(out, 'w', encoding='utf-8', newline='\n') as f:
        f.write(json.dumps(res, ensure_ascii=False, indent=1))
    print('\n复核：%d PASS / %d FAIL' % (res['n_pass'], res['n_fail']))
    return 0 if res['n_fail'] == 0 else 1


if __name__ == '__main__':
    sys.exit(main())
