# -*- coding: utf-8 -*-
"""APP-175 §4 4: verify the repo Start_Bridge.bat template no longer emits internal
comments, and that the emitted bytes match the delivery copy's current content.

We do NOT run the whole build (it would rebuild a whole customer package). We only
extract the `bat = (...)` template literal from the build script, evaluate just that
expression in isolation, and compare with the delivery copy's Start_Bridge.bat.
"""
import ast
import io
import os
import re
import sys

REPO = r"C:\Users\Trekker-PTL\confucius4-openvino"
PKG = r"C:\Users\Trekker-PTL\Confucius4_LiveCaption_v2.7_delivery"
SCRIPT = os.path.join(REPO, "live_caption", "_app270_build_v27.py")
OUT = os.path.join(REPO, "status", "app", "app175_sec4_4_startbridge_verify.json")

fail = []


def check(c, m):
    if not c:
        fail.append(m)
    print(("PASS  " if c else "FAIL  ") + m)


src = io.open(SCRIPT, encoding="utf-8").read()
tree = ast.parse(src)

# find the assignment to `bat` inside the function
bat_expr = None
ext_version = None
for node in ast.walk(tree):
    if isinstance(node, ast.Assign):
        for t in node.targets:
            if isinstance(t, ast.Name):
                if t.id == "bat" and bat_expr is None:
                    bat_expr = node.value
                if t.id == "EXT_VERSION" and isinstance(node.value, ast.Constant):
                    ext_version = node.value.value
check(bat_expr is not None, "found the `bat` template assignment")
check(ext_version is not None, "found EXT_VERSION constant (%s)" % ext_version)

# evaluate the expression with only EXT_VERSION bound
env = {"EXT_VERSION": ext_version}
code = compile(ast.Expression(bat_expr), "<bat-template>", "eval")
value = eval(code, {"__builtins__": {}}, env)
check(isinstance(value, bytes), "template evaluates to bytes (%d B)" % len(value))
text = value.decode("ascii", "replace")

print("---- emitted template ----")
print(text)
print("---------------------------")

check("APP-" not in text, "emitted template has no APP- reference")
check("reviewer" not in text.lower(), "emitted template has no 'reviewer'")
check("APP-104" not in text and "APP-105" not in text,
      "emitted template has no APP-104/APP-105 internal comments")
check(text.count("REM") == 1, "exactly one REM line (the title), got %d" % text.count("REM"))
check(text.startswith("@echo off\n"), "starts with @echo off")

# compare with the delivery copy (CRLF normalised) -- the delivery copy is NOT touched
dlg = os.path.join(PKG, "Start_Bridge.bat")
dl = open(dlg, "rb").read()
dl_norm = dl.replace(b"\r\n", b"\n")
# Compare ignoring the EXT version token: §4 4 is about internal comments and holes.
# The EXT version pin is a SEPARATE finding (the repo script still pins 0.4.29 while
# the shipped packages are 0.4.30) => reported, not silently "fixed" here.
strip_ver = lambda s: re.sub(rb"EXT v[0-9.]+", b"EXT vX", s)
check(strip_ver(dl_norm) == strip_ver(value),
      "emitted template == delivery copy Start_Bridge.bat (ignoring EXT version token)")
if strip_ver(dl_norm) != strip_ver(value):
    import difflib
    for line in list(difflib.unified_diff(strip_ver(dl_norm).decode().splitlines(),
                                          strip_ver(value).decode().splitlines(),
                                          "delivery", "template", lineterm=""))[:30]:
        print("   " + line)

# --- the separate version-pin finding ---
dl_ver = re.search(rb"EXT v([0-9.]+)", dl_norm)
tpl_ver = re.search(rb"EXT v([0-9.]+)", value)
version_pin_matches = bool(dl_ver and tpl_ver and dl_ver.group(1) == tpl_ver.group(1))
print()
print("FINDING: repo template EXT version = %s ; delivery EXT version = %s => %s"
      % (tpl_ver.group(1).decode() if tpl_ver else "?",
         dl_ver.group(1).decode() if dl_ver else "?",
         "same" if version_pin_matches else "MISMATCH (repo pin is behind the shipped package)"))

import json
rep = {
    "script": os.path.relpath(SCRIPT, REPO),
    "ext_version_in_script": ext_version,
    "template_bytes": len(value),
    "template_lines": value.count(b"\n"),
    "delivery_bytes": len(dl),
    "delivery_matches_template": strip_ver(dl_norm) == strip_ver(value),
    "ext_version_template": tpl_ver.group(1).decode() if tpl_ver else None,
    "ext_version_delivery": dl_ver.group(1).decode() if dl_ver else None,
    "ext_version_pin_matches": version_pin_matches,
    "n_fail": len(fail),
    "failures": fail,
}
with io.open(OUT, "w", encoding="utf-8", newline="\n") as f:
    f.write(json.dumps(rep, ensure_ascii=False, indent=2))

print()
if fail:
    print("*** %d FAILED ***" % len(fail))
    for m in fail:
        print("  -", m)
    sys.exit(1)
print("ALL CHECKS PASS -> %s" % OUT)
