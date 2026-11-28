"""§256 STATUS_APP.md 写后独立复核（12 项）—— 与写入脚本分离，重新从磁盘读，不采信写入脚本自证。

基准：.tmp_recover_app/app256_STATUS_APP_backup.md.bak ＝ 开工时（§256 写入前）的原件。
"""
import os
import json
import hashlib
import datetime

ROOT = r"C:\Users\Trekker-PTL\confucius4-openvino"
TARGET = os.path.join(ROOT, "status", "app", "STATUS_APP.md")
BACKUP = os.path.join(ROOT, ".tmp_recover_app", "app256_STATUS_APP_backup.md.bak")
OUT = os.path.join(ROOT, "results", "app", "app256_status_verify.json")

OLD_ACK = "last_ack: APP-158（＋LOCK-002）".encode("utf-8")
NEW_ACK = "last_ack: APP-159（＋LOCK-002）".encode("utf-8")
OLD_TIME = "更新时间: 2026-11-29 06:24".encode("utf-8")
NEW_TIME = "更新时间: 2026-11-29 07:28".encode("utf-8")

results = []


def chk(cond, msg):
    results.append({"check": msg, "pass": bool(cond)})
    print(("  PASS  " if cond else "  FAIL  ") + msg)
    return bool(cond)


new = open(TARGET, "rb").read()
old = open(BACKUP, "rb").read()
st = os.stat(TARGET)

# 1 严格 UTF-8 可解码
try:
    txt = new.decode("utf-8", errors="strict")
    ok1 = True
except UnicodeDecodeError:
    txt = ""
    ok1 = False
chk(ok1, "1 strict-UTF-8 decodable")

# 2 全文件无 U+FFFD
chk(chr(0xFFFD) not in txt, "2 no U+FFFD anywhere in file")

# 3 备份 == 开工原件（sha 与开工记录一致）
sha_old = hashlib.sha256(old).hexdigest()
chk(len(old) == 33377 and sha_old == "38552333cb6941f7727300f3cd02173dafe7fb7764e838d796174331e85a1161",
    "3 pre-§256 backup byte-identical to open-time original (33377 B / sha 38552333…)")

# 4 完整重建：新 == 原件 + 两处 header 替换 + 追加节
rebuild = old.replace(OLD_ACK, NEW_ACK, 1).replace(OLD_TIME, NEW_TIME, 1)
tail_txt = txt[txt.index("## §256 "):]
rebuilt_full = old.replace(OLD_ACK, NEW_ACK, 1).replace(OLD_TIME, NEW_TIME, 1) + tail_txt.encode("utf-8")
chk(rebuilt_full == new, "4 new == original + 2 header swaps + appended §256 block (exact rebuild)")

# 5 新 last_ack 恰好一次
chk(new.count(NEW_ACK) == 1, "5 'last_ack: APP-159（＋LOCK-002）' occurs exactly once")

# 6 旧 last_ack 已消失
chk(new.count(OLD_ACK) == 0, "6 old 'last_ack: APP-158…' gone")

# 7 更新时间已更新且唯一
chk(new.count(NEW_TIME) == 1 and new.count(OLD_TIME) == 0, "7 更新时间 = 2026-11-29 07:28 (unique, old gone)")

# 8 CRLF 数不变（旧正文行尾未被规整）
chk(new.count(b"\r\n") == old.count(b"\r\n") == 76, "8 CRLF count unchanged = 76 (mixed endings preserved)")

# 9 LF 总数 = 原件 + 新节行数
chk(new.count(b"\n") == 142 and new.count(b"\n") - old.count(b"\n") == 42, "9 LF count 142 = 100 + 42 new section lines")

# 10 §256 标题唯一且在 §255 之后
chk(txt.count("## §256 ") == 1 and txt.index("## §256 ") > txt.index("## §255 "),
    "10 '## §256 ' unique and positioned after §255")

# 11 旧正文逐字未变（头部两行之后的部分逐字节相等）
old_body_start = old.index(b"\n", old.index(OLD_TIME)) + 1
new_body_start = new.index(b"\n", new.index(NEW_TIME)) + 1
old_body = old[old_body_start:]
chk(new[new_body_start:new_body_start + len(old_body)] == old_body,
    "11 old body after header byte-identical (no old text touched)")

# 12 限额（APP-052④）
chk(len(new) <= 40000 and new.count(b"\n") <= 300,
    "12 within APP-052④ limits (bytes<=40000, lines<=300): %d B / %d lines" % (len(new), new.count(b"\n")))

n_pass = sum(1 for r in results if r["pass"])
n_fail = len(results) - n_pass

evidence = {
    "app": 256,
    "correction": "APP-159",
    "target": "status/app/STATUS_APP.md",
    "bytes": len(new),
    "lf": new.count(b"\n"),
    "crlf": new.count(b"\r\n"),
    "lines": new.count(b"\n"),
    "sha256": hashlib.sha256(new).hexdigest(),
    "mtime": datetime.datetime.fromtimestamp(st.st_mtime).strftime("%Y-%m-%d %H:%M:%S"),
    "backup_sha256": sha_old,
    "backup_bytes": len(old),
    "n_checks": len(results),
    "n_pass": n_pass,
    "n_fail": n_fail,
    "checks": results,
    "verdict": "PASS" if n_fail == 0 else "FAIL",
}
os.makedirs(os.path.dirname(OUT), exist_ok=True)
with open(OUT, "w", encoding="utf-8", newline="\n") as f:
    json.dump(evidence, f, ensure_ascii=False, indent=2)

print()
print("VERDICT %s  (%d/%d PASS)" % (evidence["verdict"], n_pass, n_pass + n_fail))
print("EVIDENCE " + OUT)
raise SystemExit(0 if n_fail == 0 else 1)
