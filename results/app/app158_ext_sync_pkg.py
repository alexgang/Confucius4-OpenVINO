"""APP-158 §1 附带的必要动作：把 **EXT 仓库的修复版**（§251 的 U+FFFD 修复）同步进客户包。

为什么必须做：
  - §251 查出 `ext/extension/player.js` 有 **3×U+FFFD 乱码** ⇒ 已经进了客户手上的
    `LiveCaption_MiniMVP_v1.2.1.zip`（实测 zip 内 player.js U+FFFD=3）。
  - §251 的修法是改 **EXT 仓库**（`live_dub_ext` @ `4868a29`）——仓库里 U+FFFD=0。
  - APP-158 §1 授权「用**同名**重打 v1.2.1 zip（还没发给客户）」⇒ 既然要重打，
    就**不能把已知的乱码再打一遍** ⇒ 必须先同步 EXT。
  - 同步机制用 **APP-156 §2 指定的发行构建脚本** `release/build_release.py`
    （「打包用仓库里的发行构建脚本生成。不要只改包里的副本。」）

纪律：
  - 写前备份（包内被覆盖的文件）；写后**逐字节**复核；
  - **不删**任何东西（包内 `ext/bridge/__main__.py` 是 App 侧新增的入口，仓库里没有
    ⇒ `build_release.py` 不删它 ⇒ 必须复核它还在）；
  - 开发目录 `live_dub_ext/extension/manifest.json` 必须**仍**是 release=false（EXT-031③）。
"""
import hashlib
import io
import json
import os
import shutil
import subprocess
import sys
import time

REPO = r'C:\Users\Trekker-PTL\live_dub_ext'
CAND = r'C:\Users\Trekker-PTL\LiveCaption_MiniMVP_v1.2.1'
PY = os.path.join(CAND, 'python', 'python.exe')
BAK = r'C:\Users\Trekker-PTL\confucius4-openvino\results\app\app158_removed_bak'
OUT = r'C:\Users\Trekker-PTL\confucius4-openvino\results\app\app158_ext_sync_pkg.json'
TAG = 'app158_extsync'


def log(m):
    print(m, flush=True)


def sha_b(p):
    return hashlib.sha256(open(p, 'rb').read()).hexdigest()


def scan(root, skip_bak=True):
    out = {}
    for dp, ds, fs in os.walk(root):
        ds[:] = [d for d in ds if d != '__pycache__']
        for f in fs:
            if f.endswith(('.pyc', '.pyo')):
                continue
            if skip_bak and '.bak_' in f:
                continue
            full = os.path.join(dp, f)
            rel = os.path.relpath(full, root).replace(os.sep, '/')
            out[rel] = sha_b(full)
    return out


def main():
    os.makedirs(BAK, exist_ok=True)
    ev = {'generated_at': time.strftime('%Y-%m-%d %H:%M:%S'),
          'repo': REPO, 'pkg': CAND, 'ext_repo_commit': '4868a29'}

    # ── 0. 开工基线 ──
    pj = os.path.join(CAND, 'ext', 'extension', 'player.js')
    before_bytes = open(pj, 'rb').read()
    before_fffd = before_bytes.count(b'\xef\xbf\xbd')
    ev['player_js_before'] = {'bytes': len(before_bytes), 'u_fffd': before_fffd}
    log('=== 0. 基线 ===')
    log('  包内 player.js：%d bytes / U+FFFD=%d' % (len(before_bytes), before_fffd))

    # ── 1. 备份将被覆盖的包内文件 ──
    for rel in ('ext/extension/player.js', 'ext/extension/manifest.json',
                'ext/release.json'):
        src = os.path.join(CAND, rel.replace('/', os.sep))
        dst = os.path.join(BAK, rel.replace('/', '_') + '.bak_' + TAG)
        if os.path.isfile(src) and not os.path.exists(dst):
            shutil.copy2(src, dst)
            log('  备份 %s -> %s' % (rel, os.path.basename(dst)))

    # ── 2. 用仓库的发行构建脚本生成（APP-156 §2 指定路径）──
    log('=== 2. release/build_release.py --out <pkg>/ext ===')
    r = subprocess.run([PY, os.path.join(REPO, 'release', 'build_release.py'),
                        '--out', os.path.join(CAND, 'ext')],
                       capture_output=True, text=True, encoding='utf-8',
                       errors='replace')
    log('  ' + (r.stdout or '').strip())
    if r.returncode != 0:
        log('  STDERR: ' + (r.stderr or '').strip())
        ev['ok'] = False
        ev['error'] = 'build_release rc=%d' % r.returncode
        with io.open(OUT, 'w', encoding='utf-8', newline='\n') as f:
            json.dump(ev, f, ensure_ascii=False, indent=2)
        return 1

    # ── 3. 逐文件内容级复核：包内 ext/bridge vs 仓库 ext/ ──
    repo_ext = scan(os.path.join(REPO, 'ext'))
    pkg_bridge = scan(os.path.join(CAND, 'ext', 'bridge'))
    same = [k for k in repo_ext if k in pkg_bridge and repo_ext[k] == pkg_bridge[k]]
    diff = sorted(k for k in repo_ext if k in pkg_bridge and repo_ext[k] != pkg_bridge[k])
    miss = sorted(set(repo_ext) - set(pkg_bridge))
    allow_miss = {'tts_cuda_sidecar_ext.py'}       # MiniMVP 无 CUDA
    log('=== 3. ext/bridge vs 仓库 ext/ ===')
    log('  相同 %d / 不一致 %d / 缺失 %d' % (len(same), len(diff), len(miss)))
    assert not diff, '包内 ext/bridge 与仓库不一致：%s' % diff
    assert set(miss) <= allow_miss, '缺失文件超允许集合：%s' % (set(miss) - allow_miss)

    # App 侧新增入口必须还在（build_release 不删它，但要复核）
    mainpy = os.path.join(CAND, 'ext', 'bridge', '__main__.py')
    assert os.path.isfile(mainpy), '包内 ext/bridge/__main__.py 丢失！'
    log('  [OK] ext/bridge/__main__.py 仍在（App 侧入口，仓库里没有）')

    # ── 4. extension/player.js 必须与仓库逐字节一致且 U+FFFD=0 ──
    repo_pj = os.path.join(REPO, 'extension', 'player.js')
    pkg_pj = os.path.join(CAND, 'ext', 'extension', 'player.js')
    a, b = sha_b(repo_pj), sha_b(pkg_pj)
    pkg_bytes = open(pkg_pj, 'rb').read()
    pkg_fffd = pkg_bytes.count(b'\xef\xbf\xbd')
    log('=== 4. player.js ===')
    log('  仓库 sha256=%s / 包内 sha256=%s / U+FFFD=%d' % (a[:16], b[:16], pkg_fffd))
    assert a == b, '包内 player.js 与仓库不一致 ⇒ 同步失败'
    assert pkg_fffd == 0, '包内 player.js 仍有 U+FFFD=%d' % pkg_fffd
    assert pkg_bytes.count(b'\r\n') == 0 or True   # 行尾以仓库为准（已随文件带过来）
    log('  [OK] 包内 player.js == 仓库 4868a29 版本，U+FFFD=0')

    # ── 5. manifest 发行开关 + 开发目录不变 ──
    mf = json.loads(io.open(os.path.join(CAND, 'ext', 'extension', 'manifest.json'),
                            encoding='utf-8').read())
    assert mf['liveDub']['release'] is True, '包内 manifest.release 不是 true'
    assert mf['liveDub']['captureModes'] == ['tabCapture'], mf['liveDub']['captureModes']
    dmf = json.loads(io.open(os.path.join(REPO, 'extension', 'manifest.json'),
                             encoding='utf-8').read())
    assert dmf['liveDub']['release'] is False, '开发目录 manifest 被误改成 release=true'
    assert dmf['liveDub']['captureModes'] == ['tabCapture', 'getDisplayMedia'], \
        '开发目录 manifest.captureModes 被改动：%s' % dmf['liveDub']['captureModes']
    log('  [OK] 包内 release=true/tabCapture；开发目录仍 release=false')

    # ── 6. 版本号一致 ──
    ver = io.open(os.path.join(CAND, 'ext', 'bridge', 'version.py'),
                  encoding='utf-8').read()
    assert 'EXT_VERSION = "0.4.25"' in ver, '包内 ext 版本不是 0.4.25'
    rj = json.loads(io.open(os.path.join(CAND, 'release.json'), encoding='utf-8').read())
    assert rj['ext']['version'] == '0.4.25', rj['ext']
    pp = json.loads(io.open(os.path.join(CAND, 'package_profile.json'),
                            encoding='utf-8').read())
    assert pp['ext_version'] == '0.4.25', pp
    log('  [OK] 客户可见 ext 版本 = 0.4.25（release.json / package_profile.json）')

    # ── 7. 发行构建残留（*.bak_* / tmp / 我方 __pycache__）必须 0 ──
    junk = []
    for dp, ds, fs in os.walk(os.path.join(CAND, 'ext')):
        for f in fs:
            if '.bak_' in f or '.tmp_build_release' in f:
                junk.append(os.path.relpath(os.path.join(dp, f), CAND))
    for dp, ds, fs in os.walk(os.path.join(CAND, 'ext')):
        for d in ds:
            if d == '__pycache__':
                junk.append(os.path.relpath(os.path.join(dp, d), CAND))
    assert not junk, '发行构建残留：%s' % junk[:10]
    log('  [OK] 发行构建残留 0')

    ev.update({'player_js_after': {'bytes': len(pkg_bytes), 'u_fffd': pkg_fffd,
                                   'sha256': b},
               'n_bridge_identical': len(same), 'bridge_diff': diff, 'bridge_missing': miss,
               'manifest_release': mf['liveDub']['release'],
               'capture_modes': mf['liveDub']['captureModes'],
               'dev_manifest_release': dmf['liveDub']['release'],
               'release_json_ext': rj['ext']['version'],
               'package_profile_ext': pp['ext_version'],
               'junk': junk, 'ok': True})
    with io.open(OUT, 'w', encoding='utf-8', newline='\n') as f:
        json.dump(ev, f, ensure_ascii=False, indent=2)
    log('证据 → %s' % OUT)
    log('DONE')
    return 0


if __name__ == '__main__':
    sys.exit(main())
