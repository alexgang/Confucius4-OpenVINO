"""APP-159 / §256 —— STATUS_APP.md 定点字节层写入（混合行尾安全）。

纪律（MEMORY 第一节）：
  1. 备份
  2. 写前在内存跑真不变量 + 还原式复核
  3. 临时文件 -> os.replace
  4. 写后由另一个脚本独立复核（app256_status_verify.py）
"""
import os
import shutil
import hashlib
import datetime

ROOT = os.environ.get("APP_ROOT", r"C:\Users\Trekker-PTL\confucius4-openvino")
TARGET = os.path.join(ROOT, "status", "app", "STATUS_APP.md")
SECTION = os.path.join(ROOT, ".tmp_recover_app", "app256_section.txt")
BACKUP = os.path.join(ROOT, ".tmp_recover_app", "app256_STATUS_APP_backup.md.bak")

OLD_ACK = "last_ack: APP-158（＋LOCK-002）".encode("utf-8")
NEW_ACK = "last_ack: APP-159（＋LOCK-002）".encode("utf-8")
OLD_TIME = "更新时间: 2026-11-29 06:24".encode("utf-8")
NEW_TIME = "更新时间: 2026-11-29 07:28".encode("utf-8")

fail = []


def chk(cond, msg):
    print(("  PASS  " if cond else "  FAIL  ") + msg)
    if not cond:
        fail.append(msg)


raw = open(TARGET, "rb").read()
orig_len = len(raw)
orig_crlf = raw.count(b"\r\n")
orig_lines = raw.count(b"\n")
orig_sha = hashlib.sha256(raw).hexdigest()
print("BEFORE  bytes=%d  LF=%d  CRLF=%d  sha256=%s" % (orig_len, orig_lines, orig_crlf, orig_sha))

# 幂等守卫：本脚本若在已应用后重跑，绝不重复追加 §256（否则会写坏文件）
if raw.count(OLD_ACK) == 0 and raw.count(NEW_ACK) == 1:
    print("GUARD   已应用过 §256（last_ack=APP-159）=> no-op，不重复写入。")
    raise SystemExit(0)

# ---------- 1. 备份 ----------
shutil.copy2(TARGET, BACKUP)
bk = open(BACKUP, "rb").read()
chk(bk == raw, "backup byte-identical to target (%s)" % BACKUP)

# ---------- 2. 读入新节 ----------
sec = open(SECTION, "rb").read()
try:
    sec.decode("utf-8", errors="strict")
    dec_ok = True
except UnicodeDecodeError:
    dec_ok = False
chk(dec_ok, "section file strict-UTF-8 decodable")
chk(b"\r\n" not in sec, "section file has NO CRLF (LF-only, matches tail sections)")
chk("�" not in sec.decode("utf-8"), "section file has no U+FFFD")
chk(sec.endswith(b"\n"), "section file ends with newline")
chk(sec.startswith("## §256 ".encode("utf-8")), "section starts with the §256 heading")

# ---------- 3. 写前不变量 ----------
chk(raw.count(OLD_ACK) == 1, "old last_ack token occurs exactly once")
chk(raw.count(OLD_TIME) == 1, "old 更新时间 token occurs exactly once")
chk(raw.count(NEW_ACK) == 0, "new last_ack token absent before write")
chk(raw.count(NEW_TIME) == 0, "new 更新时间 token absent before write")

# 在内存里构造新内容
new = raw.replace(OLD_ACK, NEW_ACK, 1).replace(OLD_TIME, NEW_TIME, 1)
assert new != raw
new += sec

# 还原式复核：把新内容里的两处改回 + 剥掉追加节 => 必须逐字节等于原文件
restored = new.replace(NEW_ACK, OLD_ACK, 1).replace(NEW_TIME, OLD_TIME, 1)
restored = restored[: len(restored) - len(sec)]
chk(restored == raw, "restore-style check: strip section + revert header == original bytes")

# 旧正文逐字未变：header 两行分别比「token 之前的前缀」与「token 之后的后缀」，
#   再比第 5 行起的全部正文 —— 不能把「本就要改的 token」算进「逐字未变」的比较里。
#   （2026-11-29 §256 第一版的判据缺陷：直接比整行 ⇒ 把有意的 token 变更算成不一致 ⇒ 假 FAIL。）
i_new_ack = new.index(NEW_ACK)
i_old_ack = raw.index(OLD_ACK)
e_new_ack = new.index(b"\n", i_new_ack)
e_old_ack = raw.index(b"\n", i_old_ack)
chk(new[:i_new_ack] == raw[:i_old_ack], "header line 3 prefix (before token) byte-identical")
chk(new[i_new_ack + len(NEW_ACK):e_new_ack] == raw[i_old_ack + len(OLD_ACK):e_old_ack],
    "header line 3 suffix (after token) byte-identical")
i_new_time = new.index(NEW_TIME)
i_old_time = raw.index(OLD_TIME)
e_new_time = new.index(b"\n", i_new_time)
e_old_time = raw.index(b"\n", i_old_time)
chk(new[new.rindex(b"\n", 0, i_new_time) + 1:i_new_time] == raw[raw.rindex(b"\n", 0, i_old_time) + 1:i_old_time],
    "line 4 prefix (before token, within the line) byte-identical")
chk(new[i_new_time + len(NEW_TIME):e_new_time] == raw[i_old_time + len(OLD_TIME):e_old_time],
    "line 4 suffix (after token) byte-identical")
old_body = raw[e_old_time + 1:]
chk(new[e_new_time + 1:e_new_time + 1 + len(old_body)] == old_body,
    "old body (from line 5 on) byte-identical")

# 行尾计数不变（旧正文 CRLF 数不变）
chk(new.count(b"\r\n") == orig_crlf, "CRLF count unchanged (%d)" % orig_crlf)
chk(new.count(b"\n") == orig_lines + sec.count(b"\n"), "LF count = orig + section lines")
chk(new.endswith(b"\n"), "new file ends with newline")

# 章节编号唯一
chk(new.count(b"## \xc2\xa7256 ") == 1, "section heading §256 appears exactly once")

# ---------- 4. 原子落盘 ----------
tmp = TARGET + ".tmp_app256"
with open(tmp, "wb") as f:
    f.write(new)
    f.flush()
    os.fsync(f.fileno())
os.replace(tmp, TARGET)
after = open(TARGET, "rb").read()
chk(after == new, "on-disk bytes == intended bytes (os.replace atomic)")
print("AFTER   bytes=%d  LF=%d  CRLF=%d  sha256=%s"
      % (len(after), after.count(b"\n"), after.count(b"\r\n"), hashlib.sha256(after).hexdigest()))
print("MTIME   " + datetime.datetime.fromtimestamp(os.stat(TARGET).st_mtime).strftime("%Y-%m-%d %H:%M:%S"))

print()
print("RESULT  " + ("ALL PASS" if not fail else "FAIL x%d: %s" % (len(fail), fail)))
raise SystemExit(1 if fail else 0)
