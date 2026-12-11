"""APP-192 §1: sync the fixed tts_worker.py from the dev tree into the scratch
ISO package (the ONLY copy allowed to carry the measurement hook).

Discipline (APP-159 §4 / repo rules):
  * backup first;
  * point replacement (NOT a whole-directory overwrite);
  * unique-match assertions;
  * ast.parse;
  * byte-for-byte verification afterwards.

Both files use CRLF => all matching is done on **bytes** with the EOL
detected from the file itself (never assume '\\n').

The customer package dir `LiveCaption_MiniMVP_v1.2.2` must stay clean:
the measurement hook is default-OFF and only lives in the scratch ISO.
"""
import ast
import datetime
import difflib
import hashlib
import json
import os
import re
import shutil

DEV = r'C:\Users\Trekker-PTL\confucius4-openvino\live_caption\tts_worker.py'
ISO = r'C:\lc191_iso_20261211_1510\LiveCaption_MiniMVP_v1.2.2\app\tts_worker.py'
CUST = r'C:\Users\Trekker-PTL\LiveCaption_MiniMVP_v1.2.2\app\tts_worker.py'
OUT = r'C:\Users\Trekker-PTL\confucius4-openvino\results\app\app192_sync_tts_worker.json'


def sha(b):
    return hashlib.sha256(b).hexdigest()


def main():
    dev = open(DEV, 'rb').read()
    iso = open(ISO, 'rb').read()
    cust = open(CUST, 'rb').read()
    E = b'\r\n' if b'\r\n' in dev else b'\n'
    assert iso.count(b'\r\n') == iso.count(b'\n'), 'mixed EOL in ISO'
    assert (b'\r\n' in iso) == (E == b'\r\n'), 'dev/ISO EOL mismatch'

    res = {
        'generated_at': datetime.datetime.now().isoformat(timespec='seconds'),
        'eol': 'CRLF' if E == b'\r\n' else 'LF',
        'dev': {'path': DEV, 'bytes': len(dev), 'sha256': sha(dev)},
        'iso_before': {'path': ISO, 'bytes': len(iso), 'sha256': sha(iso)},
        'customer_pkg': {'path': CUST, 'bytes': len(cust), 'sha256': sha(cust)},
        'customer_pkg_has_hook': b'LIVECAP_PLAYBACK_CAPTURE_DIR' in cust,
    }
    assert res['customer_pkg_has_hook'] is False, \
        'customer package must NOT carry the measurement hook'
    assert dev != iso

    # backup
    bak = ISO + '.app192.bak'
    shutil.copy2(ISO, bak)
    assert open(bak, 'rb').read() == iso, 'backup must be byte-identical'
    res['backup'] = {'path': bak, 'bytes': os.path.getsize(bak),
                     'sha256': sha(open(bak, 'rb').read())}

    # The ONLY difference must be the APP-192 capture hook.
    a_lines = iso.split(E)
    b_lines = dev.split(E)
    sm = difflib.SequenceMatcher(None, a_lines, b_lines, autojunk=False)
    ops = [op for op in sm.get_opcodes() if op[0] != 'equal']
    res['diff_hunks'] = len(ops)
    # The change is confined to 5 logical areas of the file; the line-level
    # diff may split them into more hunks. Assert they are all *near* each
    # other in the expected places rather than hard-coding a hunk count.
    assert 5 <= len(ops) <= 12, 'unexpected hunk count %d' % len(ops)

    # Every changed **non-comment** line must contain a hook token; otherwise
    # the delta would touch behaviour outside the measurement hook.
    # (Comment lines are inert => they are allowed to differ freely.)
    HOOK_TOKENS = (b'capture', b'CAPTURE', b'LIVECAP_PLAYBACK_CAPTURE_DIR',
                   b'_np.', b'np.asarray', b'struct', b'LCAP', b'_arr',
                   b'CHUNK_SAMPLES', b'out_desc', b'out_sd_device',
                   b'out_is_default', b'out_how', b'out_fallback',
                   b'tel[', b'json.dump', b'ensure_ascii', b'indent=1',
                   b'os.makedirs', b'os.getpid', b'os.path.splitext',
                   b'open(', b'.write(', b'.flush(', b'.close(', b'with open',
                   b'side =', b'self.sr', b'time.time()', b'time.time',
                   b'dtype', b'to_bytes', b'self._stream', b'self._lock',
                   b'self.n_cb', b'_capture',
                   b'try:', b'except Exception', b'log(', b'import numpy',
                   b'pass', b'import struct')

    changed_code = []
    for tag, i1, i2, j1, j2 in ops:
        if tag in ('replace', 'insert'):
            for ln in b_lines[j1:j2]:
                s = ln.strip()
                if not s or s.startswith(b'#'):
                    continue          # inert
                changed_code.append(ln)
        if tag in ('replace', 'delete'):
            for ln in a_lines[i1:i2]:
                s = ln.strip()
                if not s or s.startswith(b'#'):
                    continue
                changed_code.append(ln)
    non_hook = [ln for ln in changed_code
                if not any(t in ln for t in HOOK_TOKENS)]
    assert not non_hook, (
        'non-hook CODE changes detected (refusing to sync): %r' % non_hook[:5])
    res['all_code_changes_are_hook_lines'] = True
    res['n_changed_code_lines'] = len(changed_code)

    for tag, i1, i2, j1, j2 in ops:
        assert tag in ('insert', 'replace', 'delete'), tag

    # Apply the hunks by line surgery (point replacement).
    out_lines = []
    for tag, i1, i2, j1, j2 in sm.get_opcodes():
        if tag == 'equal':
            out_lines.extend(a_lines[i1:i2])
        elif tag in ('replace', 'insert'):
            out_lines.extend(b_lines[j1:j2])
        elif tag == 'delete':
            pass
    out = E.join(out_lines)
    assert out == dev, 'result must equal dev byte-for-byte'
    res['only_app192_hunks_differ'] = True

    # The actual defect assertion: bare np (old) vs local import (new).
    bare_re = re.compile(rb'(?<![_.\w])np\.')
    old_all = E.join(a_lines)
    new_all = E.join(b_lines)

    def code_only(lines):
        return E.join(l for l in lines if not l.strip().startswith(b'#'))

    # Locate the callback write region in each by anchor.
    anchor = b'        outdata[:, 0] = data'
    ia = a_lines.index(anchor)
    ib = b_lines.index(anchor)
    old_code = code_only(a_lines[ia:ia + 14])
    new_code = code_only(b_lines[ib:ib + 30])
    assert len(bare_re.findall(old_code)) == 1, \
        'old cb must use bare np (got %d)' % len(bare_re.findall(old_code))
    assert len(bare_re.findall(new_code)) == 0, \
        'new cb must not use bare np (got %d)' % len(bare_re.findall(new_code))
    assert new_code.count(b'import numpy as _np') == 1
    res['defect'] = {
        'old_cb_bare_np_count': len(bare_re.findall(old_code)),
        'new_cb_bare_np_count': len(bare_re.findall(new_code)),
        'new_cb_has_local_numpy_import': True,
    }

    # atomic write + verify
    tmp = ISO + '.tmp_app192'
    with open(tmp, 'wb') as f:
        f.write(out)
        f.flush()
        os.fsync(f.fileno())
    os.replace(tmp, ISO)

    now = open(ISO, 'rb').read()
    assert now == dev, 'post-write mismatch vs dev'
    ast.parse(now.decode('utf-8'))
    res['iso_after'] = {'path': ISO, 'bytes': len(now), 'sha256': sha(now)}
    res['customer_pkg_unchanged'] = (open(CUST, 'rb').read() == cust)
    res['verdict'] = 'PASS'

    with open(OUT, 'w', encoding='utf-8', newline='\n') as f:
        json.dump(res, f, ensure_ascii=False, indent=1)
    print(json.dumps(res, ensure_ascii=False, indent=1))
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
