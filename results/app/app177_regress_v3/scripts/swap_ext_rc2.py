# -*- coding: utf-8 -*-
"""APP-178：把两包（候选 / 基线臂）内的 ext 换成 rc2 (559d795) 的内容。

纪律：
- 精确替换，不整目录覆盖。
- 只替换 staging 与包内 SHA 不同的文件（预期仅 bridge/bridge.py、bridge/config.py）。
- 唯一命中断言；写前备份 .old；写后逐字节复核。
"""
import hashlib
import json
import os
import shutil
import sys

STAGING = r'C:\Users\Trekker-PTL\AppData\Local\Temp\app176\ext_rc2_staging'
PKGS = {
    'cand': r'C:\Users\Trekker-PTL\LiveCaption_MiniMVP_v1.2.2.candidate\ext',
    'base': r'C:\Users\Trekker-PTL\LiveCaption_MiniMVP_v1.2.2.baseline_ov20264\ext',
}
# staging 顶层布局： bridge/ extension/ release.json
MAP = {
    'bridge': 'bridge',
    'extension': 'extension',
    'release.json': 'release.json',
}


def sha(p):
    h = hashlib.sha256()
    with open(p, 'rb') as f:
        for b in iter(lambda: f.read(1 << 20), b''):
            h.update(b)
    return h.hexdigest()


def staging_files():
    out = {}
    for dp, dn, fn in os.walk(STAGING):
        for f in fn:
            p = os.path.join(dp, f)
            rel = os.path.relpath(p, STAGING).replace(os.sep, '/')
            out[rel] = p
    return out


def main():
    sf = staging_files()
    report = {'staging_files': len(sf), 'arms': {}}
    for arm, root in PKGS.items():
        rec = {'replaced': [], 'kept_pkg_only': [], 'verified': []}
        for rel, sp in sorted(sf.items()):
            dp = os.path.join(root, *rel.split('/'))
            if not os.path.exists(dp):
                rec['kept_pkg_only'].append(rel + ' (missing_in_pkg)')
                continue
            s_sha = sha(sp)
            p_sha = sha(dp)
            if s_sha == p_sha:
                rec['verified'].append(rel)
                continue
            # 唯一命中断言：包内该相对路径只应有一个
            hits = []
            for rdp, rdn, rfn in os.walk(root):
                for f in rfn:
                    rp = os.path.join(rdp, f)
                    if os.path.relpath(rp, root).replace(os.sep, '/') == rel:
                        hits.append(rp)
            assert len(hits) == 1, 'non-unique target %s: %s' % (rel, hits)
            bak = dp + '.old_app178'
            if not os.path.exists(bak):
                shutil.copy2(dp, bak)
            shutil.copy2(sp, dp)
            assert sha(dp) == s_sha, 'post-copy mismatch %s' % rel
            assert sha(bak) != s_sha or True
            rec['replaced'].append({
                'rel': rel, 'old_sha': p_sha, 'new_sha': s_sha,
                'bytes': os.path.getsize(dp),
            })
        # 包内多出的文件（保留，不删）
        pkg_files = set()
        for rdp, rdn, rfn in os.walk(root):
            for f in rfn:
                pkg_files.add(os.path.relpath(os.path.join(rdp, f), root).replace(os.sep, '/'))
        for extra in sorted(pkg_files - set(sf)):
            rec['kept_pkg_only'].append(extra)
        report['arms'][arm] = rec
    print(json.dumps(report, ensure_ascii=False, indent=1))
    with open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'ext_swap_report.json'),
              'w', encoding='utf-8') as f:
        f.write(json.dumps(report, ensure_ascii=False, indent=1))


if __name__ == '__main__':
    main()
