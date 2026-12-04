# -*- coding: utf-8 -*-
"""Independent verifier for App sec291 (must NOT import the writer).

Checks on the WRITTEN bytes:
  1. reverse restore == pre-write baseline byte for byte
  2. the archived block is read back from the companion ON DISK and re-restored
  3. counter-evidence group: really corrupting the on-disk companion block DOES break
     the restore proof (=> the check has discriminating power)
  4. sec291 evidence tokens present (so a vacuous check would be caught)
  5. corrections file untouched (four fingerprints) - reviewer did not append
"""
import hashlib
import os
import re
import sys

ROOT = r"C:\Users\Trekker-PTL\confucius4-openvino"
STATUS = os.path.join(ROOT, "status", "app", "STATUS_APP.md")
BACKUP = os.path.join(ROOT, "status", "app", ".bak_app291_STATUS.md")
COMPANION = os.path.join(ROOT, "status", "app", "STATUS_APP_sec289_290_detail_20261204.md")
CORR = os.path.join(ROOT, "status", "app", "CORRECTIONS_APP.md")

CAP = 40000
OLD_TS = "2026-12-04 07:30:03"
NEW_TS = "2026-12-04 08:51:29"
# CORRECTIONS_APP.md fingerprints recorded at OPEN time
CORR_SHA = "0cd7afbb95d9c74de56e8f7570d948f597df2136e8827008822535f52874d328"
CORR_BYTES = 76985
CORR_MTIME = 1796261613.9572935
CORR_ENTRIES = 25

res = []


def chk(name, cond, detail=""):
    res.append((name, bool(cond), detail))


after = open(STATUS, "rb").read()
base = open(BACKUP, "rb").read()
comp = open(COMPANION, "rb").read()
chk("files-exist", len(after) > 0 and len(base) > 0 and len(comp) > 0)

# ---------------------------------------------------------------- 0. basic shape
chk("cap-40k", len(after) <= CAP, "bytes=%d headroom=%d" % (len(after), CAP - len(after)))
chk("cap-300-lines", after.count(b"\n") <= 300, "lines=%d" % after.count(b"\n"))
chk("no-bare-cr", after.count(b"\r") - after.count(b"\r\n") == 0)
chk("no-ufffd", b"\xef\xbf\xbd" not in after)
chk("comp-lf-only", comp.count(b"\r") == 0)
chk("comp-no-ufffd", b"\xef\xbf\xbd" not in comp)
chk("title-present", after.startswith(b"# STATUS_APP"))
chk("last_ack-once", after.count(b"last_ack: APP-169") == 1)
chk("new-ts-once", after.count(("更新时间: " + NEW_TS).encode("utf-8")) == 1)
chk("old-ts-gone", after.count(("更新时间: " + OLD_TS).encode("utf-8")) == 0)
chk("sec291-once", after.count(b"## \xc2\xa7291") == 1)

# ---------------------------------------------------------------- 1. locate pieces
i289 = base.find("## \u00a7289".encode("utf-8"))
chk("base-sec289-found", i289 > 0, "offset=%d" % i289)
block = base[i289:]
chk("block-is-tail-of-base", base.endswith(block))

# pointer line in the live doc
ptr_re = re.compile(
    rb"## \xc2\xa7289\xe2\x80\x93\xc2\xa7290\xef\xbc\x88.*?\xef\xbd\x9c\xe6\xb4\xbb\xe6\x96\x87\xe6\xa1\xa3\xe7\x95\x99\xe6\xad\xa4\xe6\x8c\x87\xe9\x92\x88\xe8\xa1\x8c\n",
    re.S)
m = ptr_re.search(after)
chk("pointer-found", m is not None)
ptr = m.group(0) if m else b""
i_ptr = m.start() if m else -1
chk("pointer-after-prefix", i_ptr >= i289 - 4, "i_ptr=%d i289=%d" % (i_ptr, i289))

# the archived block must be gone from the live doc
chk("block-not-in-live", block not in after)
chk("title289-gone", b"## \xc2\xa7289 \xe5\xbe\x85\xe5\x91\xbd\xe8\xbd\xae\xe5\xb7\xa1\xe6\xa3\x80" not in after)
chk("title290-gone", b"## \xc2\xa7290 \xe5\xbe\x85\xe5\x91\xbd\xe8\xbd\xae\xe5\xb7\xa1\xe6\xa3\x80" not in after)

# sec291 block (appended region, NOT on the restore path)
i291 = after.find(b"## \xc2\xa7291")
chk("sec291-located", i291 > i_ptr, "i291=%d i_ptr=%d" % (i291, i_ptr))
tail_from_291 = after[i291:] if i291 > 0 else b""

# ---------------------------------------------------------------- 2. read block back from companion ON DISK
sepmark = "块 SHA256（正文块，含末尾换行）= ".encode("utf-8")
k = comp.find(sepmark)
chk("companion-has-blksha-line", k > 0)
line_end = comp.find(b"\n", k)
blk_sha_decl = comp[k + len(sepmark):line_end].decode("utf-8")
chk("declared-blksha-matches-base-block",
    blk_sha_decl == hashlib.sha256(block).hexdigest(),
    "declared=%s actual=%s" % (blk_sha_decl[:16], hashlib.sha256(block).hexdigest()[:16]))

# the archived block sits after the "---\n\n" separator
sep = comp.find(b"\n---\n\n")
chk("companion-has-separator", sep > 0)
comp_block = comp[sep + len(b"\n---\n\n"):]
chk("comp-block-equals-base-block", comp_block == block,
    "comp=%d base=%d" % (len(comp_block), len(block)))

# ---------------------------------------------------------------- 3. reverse restore
# restore = live[:i_ptr] with new ts -> old ts  +  base block (from on-disk companion)
head_live = after[:i_ptr].replace(("更新时间: " + NEW_TS).encode("utf-8"),
                                  ("更新时间: " + OLD_TS).encode("utf-8"), 1)
restored = head_live + comp_block
chk("restore-equals-baseline", restored == base,
    "restored=%d base=%d" % (len(restored), len(base)))
chk("restore-same-sha", hashlib.sha256(restored).hexdigest() == hashlib.sha256(base).hexdigest())
# The ONLY intended change before i289 is the header timestamp swap (same length),
# so neutralize it and require the whole prefix to be byte-identical.
chk("prefix-identical-after-ts-neutralize",
    head_live == base[:i289],
    "len head_live=%d base_prefix=%d" % (len(head_live), i289))
# And the appended region must be exactly pointer + sec291.
chk("appended-region-is-pointer-plus-sec291",
    after[i_ptr:] == ptr + tail_from_291 if i291 > i_ptr else False,
    "i_ptr=%d i291=%d" % (i_ptr, i291))

# ---------------------------------------------------------------- 4. counter-evidence group
# Really corrupt the on-disk companion block and confirm the restore proof breaks.
mut = bytearray(comp_block)
# mutate a byte that is definitely inside the archived body (not in the header)
target = 200
mut[target] = (mut[target] + 1) % 256
chk("counter-mutation-applied", bytes(mut) != comp_block)
restored_mut = head_live + bytes(mut)
chk("counter-restore-BREAKS", restored_mut != base,
    "mutated restore still matched baseline => check is vacuous")

# second counter-evidence: the pointer line is NOT on the restore path (restore uses
# after[:i_ptr] + block), so mutating it cannot break the restore proof. Verify the
# pointer's DECLARED fingerprints against the real files instead, then prove that check
# has discriminating power by mutating a declared value.
def pointer_consistent(p):
    t = p.decode("utf-8")
    return (("**%d B**" % len(comp)) in t
            and hashlib.sha256(comp).hexdigest()[:16] in t
            and hashlib.sha256(block).hexdigest()[:16] in t)


chk("pointer-declares-real-fingerprints", pointer_consistent(ptr))
chk("pointer-names-companion",
    b"status/app/STATUS_APP_sec289_290_detail_20261204.md" in ptr)
# counter-evidence: corrupt a declared value -> the consistency check must fail
bad_ptr = ptr.replace(hashlib.sha256(comp).hexdigest()[:16].encode("utf-8"), b"0000000000000000")
chk("counter-pointer-mutation-BREAKS",
    bad_ptr != ptr and not pointer_consistent(bad_ptr),
    "mutated pointer still passed => check is vacuous")

# third counter-evidence: corrupt the header timestamp line in the live doc
# (this one IS on the restore path) => restore must break.
mut3 = bytearray(after)
i_ts = bytes(after).find(("更新时间: " + NEW_TS).encode("utf-8"))
mut3[i_ts + 6] = (mut3[i_ts + 6] + 1) % 256
head3 = bytes(mut3)[:i_ptr].replace(("更新时间: " + NEW_TS).encode("utf-8"),
                                    ("更新时间: " + OLD_TS).encode("utf-8"), 1)
restored3 = head3 + comp_block
chk("counter-live-ts-mutation-BREAKS", restored3 != base)

# ---------------------------------------------------------------- 5. sec291 evidence tokens
sec291_txt = tail_from_291.decode("utf-8")
tokens = [
    "APP-169",
    "0cd7afbb95d9c74d",
    "76985",
    "25 条",
    "APP-159",
    "not_bound",
    "C-131",
    "ASR-071",
    "LFM-011",
    "EXT-045",
    "3fcb3e76",
    "6f40484",
    "_bootstrap_bridge_layout",
    "1046d306c54e8cee",
    "app-review",
    "err=**87**",
    "CORRECTIONS_APP.md",
    "未发信",
    "不提交",
    "未打包",
    "Get-Date",
    "STATUS_APP_sec289_290_detail_20261204.md",
]
missing = [t for t in tokens if t not in sec291_txt]
chk("sec291-evidence-tokens", not missing, "missing=%r" % missing)

# ---------------------------------------------------------------- 6. corrections file untouched
cb = open(CORR, "rb").read()
chk("corr-sha-unchanged", hashlib.sha256(cb).hexdigest() == CORR_SHA)
chk("corr-bytes-unchanged", len(cb) == CORR_BYTES, "bytes=%d" % len(cb))
chk("corr-mtime-unchanged", abs(os.path.getmtime(CORR) - CORR_MTIME) < 1.0,
    "mtime=%r" % os.path.getmtime(CORR))
ids = re.findall(r"^##\s+(APP-\d+)", cb.decode("utf-8"), re.M)
chk("corr-entry-count", len(ids) == CORR_ENTRIES, "count=%d" % len(ids))
chk("corr-max-is-169", max(int(i.split("-")[1]) for i in ids) == 169)

# ---------------------------------------------------------------- report
npass = sum(1 for _, ok, _ in res if ok)
print("VERIFY %d/%d" % (npass, len(res)))
for name, ok, detail in res:
    if not ok:
        print("  FAIL", name, "::", detail)
if npass == len(res):
    print("ALL PASS")
    print("AFTER_BYTES", len(after))
    print("AFTER_SHA", hashlib.sha256(after).hexdigest())
    print("COMP_SHA", hashlib.sha256(comp).hexdigest())
    print("BLOCK_SHA", hashlib.sha256(block).hexdigest())
sys.exit(0 if npass == len(res) else 1)
