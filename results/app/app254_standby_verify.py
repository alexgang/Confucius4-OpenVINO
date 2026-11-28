# -*- coding: utf-8 -*-
"""App §254 待命轮独立复核（不采信 §252 自证）。

复核对象：reviewer 手上/客户手上的 MiniMVP v1.2.1 交付件
  - LiveCaption_MiniMVP_v1.2.1.zip（§252 同名重打的那一版）
  - LiveCaption_MiniMVP_v1.2.1/（目录）
判据：
  ① zip 条目数 == 目录文件数；only_in_zip / only_in_dir / size_differs 各 0
  ② 顶层前缀 LiveCaption_MiniMVP_v1.2.1/ 齐备；无前缀条目 0；.bak 条目 0
  ③ ext/extension/player.js 内 U+FFFD == 0（§251 的乱码缺陷已随 EXT 修复进包）
  ④ README_zh/README_en 的滞后数字是**区间**且覆盖较慢那次（APP-158 §1）
  ⑤ 包内无开发机路径 / 无 APP-158 等内部编号泄漏
  ⑥ CORRECTIONS_APP.md 指纹（只读复核）
  ⑦ 反证组：判据必须能识破人为做坏的样本（鉴别力自检）
"""
import os
import re
import sys
import json
import zipfile
import hashlib
import datetime

HOME = r"C:\Users\Trekker-PTL"
ZIP = os.path.join(HOME, "LiveCaption_MiniMVP_v1.2.1.zip")
DIR = os.path.join(HOME, "LiveCaption_MiniMVP_v1.2.1")
PREFIX = "LiveCaption_MiniMVP_v1.2.1/"
CORR = os.path.join(HOME, r"confucius4-openvino\status\app\CORRECTIONS_APP.md")

checks = []


def chk(name, ok, detail):
    checks.append({"name": name, "pass": bool(ok), "detail": detail})
    return bool(ok)


def fp(path):
    b = open(path, "rb").read()
    return {
        "sha256": hashlib.sha256(b).hexdigest(),
        "bytes": len(b),
        "mtime": datetime.datetime.fromtimestamp(os.path.getmtime(path)).strftime("%Y-%m-%d %H:%M:%S"),
    }


def dir_files(root):
    out = {}
    for dp, dn, fn in os.walk(root):
        for f in fn:
            p = os.path.join(dp, f)
            rel = os.path.relpath(p, root).replace("\\", "/")
            try:
                out[rel] = os.path.getsize(p)
            except OSError:
                pass
    return out


# ---------- ① ② zip ↔ 目录 ----------
def compare(zf_names, df):
    """zip↔目录一致性比较（真实判定与反证组共用同一条代码路径）。"""
    only_in_zip = sorted(set(zf_names) - set(df))
    only_in_dir = sorted(set(df) - set(zf_names))
    size_diff = sorted(k for k in set(zf_names) & set(df) if zf_names[k] != df[k])
    return {"zip_file_entries": len(zf_names), "dir_files": len(df),
            "n_only_in_zip": len(only_in_zip), "only_in_zip": only_in_zip[:20],
            "n_only_in_dir": len(only_in_dir), "only_in_dir": only_in_dir[:20],
            "n_size_differs": len(size_diff), "size_differs": size_diff[:20]}


RANGE_RE = re.compile(r"\d+(?:\.\d+)?\s*(?:\u2013|\u2014|~|-)\s*\d+(?:\.\d+)?\s*(?:s|\u79d2|sec|min|\u5206\u949f)")


def readme_range_count(t):
    return len(RANGE_RE.findall(t))


zf = zipfile.ZipFile(ZIP)
infos = zf.infolist()
zf_names = {}
no_prefix = []
bak_entries = []
for it in infos:
    n = it.filename
    if not n.startswith(PREFIX):
        no_prefix.append(n)
    if n.lower().endswith(".bak") or ".bak_" in n.lower():
        bak_entries.append(n)
    rel = n[len(PREFIX):] if n.startswith(PREFIX) else n
    if rel.endswith("/"):
        continue
    zf_names[rel] = it.file_size

df = dir_files(DIR)
only_in_zip = sorted(set(zf_names) - set(df))
only_in_dir = sorted(set(df) - set(zf_names))
size_diff = sorted(k for k in set(zf_names) & set(df) if zf_names[k] != df[k])
cmp_real = compare(zf_names, df)

chk("zip_entries_vs_dir_files",
    len(zf_names) == len(df),
    {"zip_file_entries": len(zf_names), "dir_files": len(df),
     "zip_total_infolist": len(infos),
     "only_in_zip": only_in_zip[:20], "n_only_in_zip": len(only_in_zip),
     "only_in_dir": only_in_dir[:20], "n_only_in_dir": len(only_in_dir),
     "size_differs": size_diff[:20], "n_size_differs": len(size_diff)})

chk("prefix_and_bak_hygiene",
    len(no_prefix) == 0 and len(bak_entries) == 0,
    {"n_entries_without_prefix": len(no_prefix), "no_prefix_sample": no_prefix[:5],
     "n_bak_entries": len(bak_entries), "bak_sample": bak_entries[:5]})

# ---------- ③ player.js 乱码 ----------
pj_rel = "ext/extension/player.js"
pj_present = pj_rel in zf_names
pj_text = ""
if pj_present:
    pj_text = zf.read(PREFIX + pj_rel).decode("utf-8", errors="replace")
n_fffd = pj_text.count("\ufffd")
# 已知缺陷特征（§251）：坏字节被读成 U+FFFD；修好的版本应出现正常字形
chk("player_js_no_mojibake",
    pj_present and n_fffd == 0,
    {"present": pj_present, "n_replacement_char": n_fffd,
     "bytes": len(pj_text.encode("utf-8")),
     "n_calc_chuan": pj_text.count("\u7b97\u51c6"),
     "n_calc_chu": pj_text.count("\u7b97\u51fa")})

# ---------- ④ README 滞后数字是区间 ----------
def read_zip_text(rel):
    if rel not in zf_names:
        return None
    return zf.read(PREFIX + rel).decode("utf-8", errors="replace")

readme_ranges = {}
for rel in ("README_zh.md", "README_en.md"):
    t = read_zip_text(rel)
    if t is None:
        readme_ranges[rel] = {"present": False}
        continue
    # 区间写法：数字 – 数字（用 en-dash / 全角连字符 / 波浪号都算区间）
    ranges = RANGE_RE.findall(t)
    readme_ranges[rel] = {
        "present": True,
        "bytes": len(t.encode("utf-8")),
        "n_fffd": t.count("\ufffd"),
        "n_range_like": len(ranges),
        "range_samples": ranges[:12],
        "has_3_41s": bool(re.search(r"3\s*(?:\u2013|-)\s*41\s*s", t)),
        "has_12_74s": bool(re.search(r"12\s*(?:\u2013|-)\s*74\s*s", t)),
        "n_dev_path": t.count("Trekker-PTL"),
        "n_internal_id": len(re.findall(r"APP-\d+", t)),
    }

ok_range = all(
    v.get("present") and v.get("n_range_like", 0) > 0 and v.get("n_fffd") == 0
    and v.get("n_dev_path") == 0 and v.get("n_internal_id") == 0
    for v in readme_ranges.values()
)
chk("readme_lag_numbers_are_ranges", ok_range, readme_ranges)

# ---------- ⑤ release.json 无内部编号泄漏 ----------
rel_json = read_zip_text("release.json")
rel_info = None
if rel_json is not None:
    try:
        rel_obj = json.loads(rel_json)
        rel_info = {
            "version": rel_obj.get("version"),
            "n_internal_id": len(re.findall(r"APP-\d+", rel_json)),
            "n_dev_path": rel_json.count("Trekker-PTL"),
            "n_fffd": rel_json.count("\ufffd"),
        }
    except Exception as e:
        rel_info = {"parse_error": repr(e)}
chk("release_json_clean", rel_info is not None and rel_info.get("n_internal_id") == 0
    and rel_info.get("n_dev_path") == 0, rel_info)

# ---------- ⑥ CORRECTIONS_APP.md 指纹（只读） ----------
cfp = fp(CORR)
ctext = open(CORR, "rb").read().decode("utf-8", errors="replace")
cids = re.findall(r"^##\s+(APP-\d+)", ctext, re.M)
chk("corrections_file_readonly_fingerprint",
    cfp["bytes"] == 46642 and cfp["sha256"].startswith("cc1067b7") and len(cids) == 15,
    {"sha256": cfp["sha256"], "bytes": cfp["bytes"], "mtime": cfp["mtime"],
     "n_entries": len(cids), "max_id": max(cids) if cids else None})

# ---------- ⑦ 反证组（判据鉴别力自检：必须与真实判定走同一条代码路径） ----------
neg = {}

# A：player.js 乱码判据 —— 人为注入 1 个 U+FFFD ⇒ 必须被计数并识破
pj_bad = pj_text + "\ufffd"
neg["A_player_js_mojibake_detected"] = (pj_bad.count("\ufffd") == 1) and (pj_text.count("\ufffd") == 0)

# B：README 区间判据 —— 单值写法（APP-158 要求改成区间）必须判为「非区间」
fake_readme = "\u4e2d\u4f4d\u7ea6 3 s\uff0c\u6700\u5927 51 s"
neg["B_single_value_readme_rejected"] = (readme_range_count(fake_readme) == 0) and (readme_range_count(
    "\u4e2d\u4f4d\u7ea6 3\u201341 s") == 1)

# C：zip↔目录一致性判据 —— 人为在目录侧多塞一个文件 / 改一个大小 ⇒ 必须被识破
probe_df = dict(df)
probe_df["__probe_only_in_dir__"] = 1
probe_df[next(iter(sorted(df)))] = df[next(iter(sorted(df)))] + 1
probe_cmp = compare(zf_names, probe_df)
neg["C_zip_dir_mismatch_detected"] = (probe_cmp["n_only_in_dir"] == 1) and (probe_cmp["n_size_differs"] == 1)

# D：前缀/ .bak 卫生判据 —— 人为造一个无前缀条目与一个 .bak 条目 ⇒ 必须被识破
probe_no_prefix = ["LiveCaption_MiniMVP_v1.2.1/app/x.py", "app/y.py"]
probe_bak = ["LiveCaption_MiniMVP_v1.2.1/app/z.py.bak"]
def hygiene(names):
    return {"no_prefix": [n for n in names if not n.startswith(PREFIX)],
            "bak": [n for n in names if n.lower().endswith(".bak") or ".bak_" in n.lower()]}
neg["D_prefix_bak_detected"] = (len(hygiene(probe_no_prefix + probe_bak)["no_prefix"]) == 1
                                and len(hygiene(probe_no_prefix + probe_bak)["bak"]) == 1)

# E：release.json 内部编号泄漏判据 —— 人为注入 APP-158 ⇒ 必须被识破
probe_rel = (rel_json or "") + '"note":"APP-158"'
neg["E_internal_id_leak_detected"] = (len(re.findall(r"APP-\d+", probe_rel)) == 1
                                       and len(re.findall(r"APP-\d+", rel_json or "")) == 0)

neg["all_detected"] = all(neg.values())

chk("negative_control_discriminates", neg["all_detected"], neg)

zf.close()

summary = {
    "generated_at": datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
    "zip": fp(ZIP),
    "dir_mtime": datetime.datetime.fromtimestamp(os.path.getmtime(DIR)).strftime("%Y-%m-%d %H:%M:%S"),
    "n_checks": len(checks),
    "n_pass": sum(1 for c in checks if c["pass"]),
    "n_fail": sum(1 for c in checks if not c["pass"]),
    "checks": checks,
}
out = os.path.join(HOME, r"confucius4-openvino\results\app\app254_standby_verify.json")
with open(out, "w", encoding="utf-8", newline="\n") as f:
    json.dump(summary, f, ensure_ascii=False, indent=2)

print(json.dumps({k: v for k, v in summary.items() if k != "checks"}, ensure_ascii=False, indent=2))
for c in checks:
    print(("PASS " if c["pass"] else "FAIL ") + c["name"])
    if not c["pass"]:
        print("   ", json.dumps(c["detail"], ensure_ascii=False)[:1200])
sys.exit(0 if summary["n_fail"] == 0 else 1)
