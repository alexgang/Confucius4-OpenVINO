# -*- coding: utf-8 -*-
"""APP-176 §1 收尾：清除候选包内 pip 升级残留的 `~*` 目录（2026.4.1 旧文件备份）。

判据：
- 目标目录 = <pkg>/python/Lib/site-packages/openvino/ 下所有以 `~` 开头的子目录。
- 双重确认才删：
  ① 这些目录名是 pip 截断式备份（真实目录去掉 `~` 首字母后存在，或名称是截断结果）；
  ② 目录内的 openvino*.dll 版本 **不是** 2026.5（用 PE 版本资源核对），
     或者目录内只有 .py/.cmake/.pyi 等非 DLL 文件。
- 真实加载路径（libs/）**不动**。
- 删前把清单落盘（证据），删后复核：包内 openvino*.dll 全部 2026.5 系列。
"""
import json
import os
import shutil
import stat
import subprocess
import sys

PKG = r'C:\Users\Trekker-PLT\PLACEHOLDER'
PKG = r'C:\Users\Trekker-PTL\LiveCaption_MiniMVP_v1.2.2.candidate'
OV = os.path.join(PKG, 'python', 'Lib', 'site-packages', 'openvino')
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                   'ov_tilde_cleanup_report.json')


def dll_versions():
    """返回 {dll路径: FileVersion}，用 PowerShell VersionInfo（Python 无法可靠读 PE 资源）。"""
    script = (
        "$f = Get-ChildItem -LiteralPath '%s' -Recurse -Filter 'openvino*.dll' -File -ErrorAction SilentlyContinue; "
        "$f | ForEach-Object { $_.FullName + '|' + $_.VersionInfo.FileVersion }" % PKG
    )
    r = subprocess.run(['powershell', '-NoProfile', '-Command', script],
                       capture_output=True, text=True, encoding='utf-8',
                       errors='replace', timeout=600)
    out = {}
    for line in (r.stdout or '').splitlines():
        if '|' in line:
            p, v = line.rsplit('|', 1)
            out[p.strip()] = v.strip()
    return out


def main():
    assert os.path.isdir(OV), OV
    vers = dll_versions()
    tilde = sorted(d for d in os.listdir(OV)
                   if d.startswith('~') and os.path.isdir(os.path.join(OV, d)))
    real = set(os.listdir(OV))

    report = {'pkg': PKG, 'openvino_dir': OV, 'tilde_dirs': len(tilde),
              'dll_count_before': len(vers), 'actions': [], 'dlls_removed': [],
              'dlls_kept': {}}

    for d in tilde:
        p = os.path.join(OV, d)
        files = []
        for dp, dn, fn in os.walk(p):
            for f in fn:
                files.append(os.path.join(dp, f))
        dlls = [f for f in files if f.lower().endswith('.dll')]
        dll_vers = sorted(set(vers.get(f, 'UNKNOWN') for f in dlls))
        has_20265 = any(v.startswith('2026.5') for v in dll_vers if v != 'UNKNOWN')
        # 🔴 §1 判据：只要备份目录里**含 2026.4 的 DLL** ⇒ 必须删（否则包里仍残留 2026.4）。
        #    （`~ibs` 里混有 2026.5.0.1 的 NPU compiler —— 那几个是 pip 升级时已换新的，
        #      但整个目录仍是 2026.4.1 的旧版备份 ⇒ 整目录删除。）
        has_20264 = any(v.startswith('2026.4') for v in dll_vers if v != 'UNKNOWN')
        # 判定：这是 pip 备份（名字形如 ~X 且真实目录 X 存在），且其 DLL 不是 2026.5
        cand_real = d[1:]
        # 精确判定：pip 备份 = 去掉 `~` 后与某个真实目录只差首字母
        # （pip 卸载时把首字母截成 `~`：`libs` → `~ibs`、`utils` → `~tils`）
        pip_backup = False
        for r in real:
            if r.startswith('~'):
                continue
            # pip 截断式备份：真实目录名去掉**首字母**后 == ~ 后面的串
            #   `libs`  → `~ibs`（截掉 l）；`utils` → `~tils`
            if len(r) == len(cand_real) + 1 and r[1:] == cand_real:
                pip_backup = True
                break
            # 少数情况是整名保留（`opset1` → `~pset1` 属前者；`p` → `~p` 属后者）
            if r == cand_real:
                pip_backup = True
                break
        rec = {'dir': d, 'files': len(files), 'dlls': len(dlls),
               'dll_versions': dll_vers, 'pip_backup': pip_backup,
               'has_20265_dll': has_20265, 'has_20264_dll': has_20264}
        if pip_backup and (has_20264 or not has_20265):
            n = 0
            for dp, dn, fn in os.walk(p):
                for f in fn:
                    fp = os.path.join(dp, f)
                    try:
                        os.chmod(fp, stat.S_IWRITE | stat.S_IREAD)
                        n += os.path.getsize(fp)
                    except Exception:
                        pass
            shutil.rmtree(p, ignore_errors=True)
            rec['action'] = 'REMOVED'
            rec['bytes'] = n
            report['dlls_removed'].extend(dlls)
            report['actions'].append(rec)
        else:
            rec['action'] = 'KEPT'
            report['actions'].append(rec)

    # 复核
    vers_after = dll_versions()
    report['dll_count_after'] = len(vers_after)
    report['dll_versions_after'] = sorted(set(vers_after.values()))
    report['residual_20264'] = sorted(
        p for p, v in vers_after.items() if v.startswith('2026.4'))
    report['tilde_dirs_after'] = sorted(
        d for d in os.listdir(OV)
        if d.startswith('~') and os.path.isdir(os.path.join(OV, d)))
    with open(OUT, 'w', encoding='utf-8') as f:
        f.write(json.dumps(report, ensure_ascii=False, indent=1))
    print(json.dumps({
        'tilde_dirs': len(tilde),
        'removed': sum(1 for a in report['actions'] if a['action'] == 'REMOVED'),
        'kept': [a['dir'] for a in report['actions'] if a['action'] == 'KEPT'],
        'dll_count_before': report['dll_count_before'],
        'dll_count_after': report['dll_count_after'],
        'dll_versions_after': report['dll_versions_after'],
        'residual_20264': report['residual_20264'],
        'tilde_dirs_after': report['tilde_dirs_after'],
    }, ensure_ascii=False, indent=1))


if __name__ == '__main__':
    main()
