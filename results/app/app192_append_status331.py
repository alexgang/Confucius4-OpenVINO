"""APP-192: append §331 to STATUS_APP.md (archive-first, byte-precise).

STATUS_APP.md is at the 40 000 B limit, so live sections are archived
verbatim into companions and replaced by one-line pointers.

Archived this round:
  §329 -> `status/app/STATUS_APP_sec329_summary_20261211.md`
  §330 -> `status/app/STATUS_APP_sec330_summary_20261211.md`
(the ORIGINAL companions `..._sec329_detail_20261211.md` /
`..._sec330_detail_20261211.md` are NOT touched.)

§331 follows the repo pattern: heading + compact summary in the live doc,
FULL text in `status/app/STATUS_APP_sec331_detail_20261211.md`.
The compact summary is read from
`results/app/_app192_sec331_summary.txt` (kept as plain UTF-8 text so the
CJK content is never mangled by escapes).

The file has MIXED line endings (56 CRLF + 114 LF) => every offset is
computed on BYTES.

Verification (before writing):
  * each archived body recoverable byte-for-byte from its companion;
  * every other section byte-identical to the original;
  * <= 40 000 B and <= 300 lines.
"""
import datetime
import hashlib
import os
import re
import shutil

REPO = r'C:\Users\Trekker-PTL\confucius4-openvino'
STATUS = os.path.join(REPO, 'status', 'app', 'STATUS_APP.md')
COMP331 = os.path.join(REPO, 'status', 'app', 'STATUS_APP_sec331_detail_20261211.md')
SUMMARY = os.path.join(REPO, 'results', 'app', '_app192_sec331_summary.txt')
LIMIT_B = 40000
LIMIT_L = 300

SEC329 = os.path.join(REPO, 'status', 'app',
                      'STATUS_APP_sec329_summary_20261211.md')
SEC330 = os.path.join(REPO, 'status', 'app',
                      'STATUS_APP_sec330_summary_20261211.md')


def sha(b):
    return hashlib.sha256(b).hexdigest()


def sections(b):
    pat = ('## (§\\d+)'.encode('utf-8'))
    hits = [(m.start(), m.group(1).decode('utf-8').lstrip('\u00a7'))
            for m in re.finditer(pat, b)]
    out = []
    for i, (s, k) in enumerate(hits):
        e = hits[i + 1][0] if i + 1 < len(hits) else len(b)
        out.append((k, s, e))
    return out


def main():
    orig = open(STATUS, 'rb').read()
    now = datetime.datetime.now()
    ts = now.strftime('%Y-%m-%d %H:%M:%S')

    secs = sections(orig)
    idx = {k: (s, e) for k, s, e in secs}
    assert '329' in idx and '330' in idx

    # ── archive §329 and §330 ────────────────────────────────────────
    bodies = {}
    for key, comp_path in (('329', SEC329), ('330', SEC330)):
        s, e = idx[key]
        blk = orig[s:e]
        nl = blk.find(b'\n')
        title = blk[:nl] if nl > 0 else blk
        body = blk[nl + 1:] if nl > 0 else b''
        bodies[key] = (title, body)
        assert not os.path.exists(comp_path), \
            'companion exists => refuse to overwrite: %s' % comp_path
        label = ('\u00a7' + key)
        arch = (
            '# STATUS_APP %s \u5f52\u6863\uff082026-12-11\uff09\n\n'
            '**\u672c\u6587\u4ef6\u662f `status/app/STATUS_APP.md` %s '
            '\u7684**\u5f53\u524d\u6b63\u6587\u5757**\u7684\u6574\u5757'
            '\u9010\u5b57\u5f52\u6863**\uff08\u4e3a\u7ed9 \u00a7331 '
            '\u6446\u4f4d\u7f6e\uff0c\u6b63\u6587\u4e00\u5b57\u672a\u6539\uff09\u3002\n\n'
            '- \u8282\u6807\u9898\uff1a`%s`\n'
            '- \u5f52\u6863\u5757\u5b57\u8282\u6570\uff1a**%d B**\n'
            '- \u5f52\u6863\u5757 SHA256\uff1a**`%s`**\n'
            '- \u5f52\u6863\u65f6\u95f4\uff1a%s\n\n---\n'
            % (label, label, title.decode('utf-8').strip(),
               len(body), sha(body), ts)).encode('utf-8') + body
        with open(comp_path, 'wb') as f:
            f.write(arch)
        assert body in open(comp_path, 'rb').read(), \
            'body NOT recoverable byte-for-byte: %s' % key
        print('archived %s -> %s' % (label, os.path.basename(comp_path)))

    def pointer(key):
        title, body = bodies[key]
        comp = os.path.basename(SEC329 if key == '329' else SEC330)
        s = (title.rstrip().decode('utf-8')
             + '\uff5c**\u6b63\u6587\u5757\u5df2\u6574\u5757\u9010\u5b57'
               '\u5f52\u6863** \u21d2 `status/app/%s`\uff08**%d B**\uff0f'
               'SHA256 `%s`\uff09' % (comp, len(body), sha(body)))
        return s.encode('utf-8') + b'\r\n'

    # ── §331 entry ────────────────────────────────────────────────────
    comp331 = open(COMP331, 'rb').read()
    assert comp331.startswith('## \u00a7331'.encode('utf-8'))
    c331_head = comp331.split(b'\n', 1)[0].decode('utf-8')
    summary = open(SUMMARY, encoding='utf-8').read().rstrip('\n')
    assert summary.strip(), 'summary must not be empty'

    entry = (c331_head + '\uff5c**\u6b63\u6587\u6574\u5757\u9010\u5b57\u5f52\u6863**'
             ' \u21d2 `status/app/STATUS_APP_sec331_detail_20261211.md`'
             '\uff08**%d B**\uff0fSHA256 `%s`\uff09'
             % (len(comp331), sha(comp331)))
    entry_b = entry.encode('utf-8') + b'\r\n\r\n' + summary.encode('utf-8') + b'\r\n'

    # ── rebuild ───────────────────────────────────────────────────────
    s329, _e329 = idx['329']
    out = orig[:s329] + pointer('329') + pointer('330') + b'\r\n' + entry_b

    m = re.search(rb'last_ack: [^\r\n]*', out)
    assert m
    out = out[:m.start()] + b'last_ack: APP-192' + out[m.end():]
    m2 = re.search(rb'\xe6\x9b\xb4\xe6\x96\xb0\xe6\x97\xb6\xe9\x97\xb4: [^\r\n]*', out)
    assert m2
    out = out[:m2.start()] + '\u66f4\u65b0\u65f6\u95f4: '.encode('utf-8') + \
        ts.encode('utf-8') + out[m2.end():]

    nbytes = len(out)
    nlines = out.count(b'\n')
    print('new bytes:', nbytes, '(limit', LIMIT_B, ')')
    print('new lines:', nlines, '(limit', LIMIT_L, ')')

    # ── verification ──────────────────────────────────────────────────
    assert out.count('## \u00a7331'.encode('utf-8')) == 1, '\u00a7331 must appear once'
    new_idx = {k: (s, e) for k, s, e in sections(out)}
    for k in idx:
        if k in ('329', '330'):
            continue
        a = orig[idx[k][0]:idx[k][1]]
        b = out[new_idx[k][0]:new_idx[k][1]]
        assert a == b, 'section %s changed unexpectedly' % k
    print('all other sections byte-identical: OK')
    assert bodies['329'][1] in open(SEC329, 'rb').read()
    assert bodies['330'][1] in open(SEC330, 'rb').read()
    print('both archived bodies recoverable: OK')

    if nbytes > LIMIT_B or nlines > LIMIT_L:
        print('LIMIT EXCEEDED => refuse to write')
        return 1

    bak = STATUS + '.app192.bak'
    shutil.copy2(STATUS, bak)
    tmp = STATUS + '.tmp_app192'
    with open(tmp, 'wb') as f:
        f.write(out)
        f.flush()
        os.fsync(f.fileno())
    os.replace(tmp, STATUS)

    assert open(STATUS, 'rb').read() == out, 'post-write mismatch'
    print('WROTE OK: %d B / %d lines; backup -> %s' % (nbytes, nlines, bak))
    print('last_ack -> APP-192; updated ->', ts)
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
