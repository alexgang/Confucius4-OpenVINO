# -*- coding: utf-8 -*-
r"""把 §327 的长正文写成 **companion**，STATUS 里只留**紧凑章节 + 指针行**。

## 为什么（APP-052④ / APP-049：STATUS ≤40000 B / ≤300 行）
  §327 正文实测 **21 035 B** ⇒ 连同 §326 归档后的 27 189 B 会到 **48 221 B ⇒ 超限**。
  ⇒ 采用本项目**既有做法**（§306–§326 一路都是这么做的）：
     **正文整块逐字写进 companion**（`status/app/STATUS_APP_sec327_detail_20261211.md`），
     STATUS 里保留**标题行 + 摘要要点 + 指针行** ⇒ 正文一字不少、可逐字归档还原。

## 安全纪律
  ① **先备份**（`.bak_app327`）；
  ② **只追加**（旧节一字不改；header 两行**唯一命中**精确替换）；
  ③ **写后逐字节复核**：旧正文逐字未变 ＋ §327 指针行在 ＋ companion 能逐字还原 §327 正文
     ＋ 限额（≤40000 B / ≤300 行）⇒ 不满足 ⇒ **还原备份、零改动**；
  ④ **CORRECTIONS_APP.md 绝不修改**（只读取指纹）。
"""
import argparse
import hashlib
import io
import os
import re
import shutil
import sys
import time

REPO = r'C:\Users\Trekker-PTL\confucius4-openvino'
STATUS = os.path.join(REPO, 'status', 'app', 'STATUS_APP.md')
CORR = os.path.join(REPO, 'status', 'app', 'CORRECTIONS_APP.md')
COMP = os.path.join(REPO, 'status', 'app', 'STATUS_APP_sec327_detail_20261211.md')
LIMIT_B = 40000
LIMIT_L = 300

ap = argparse.ArgumentParser()
ap.add_argument('--body-file', required=True, help='§327 正文（含标题行）md')
ap.add_argument('--last-ack', required=True)
ap.add_argument('--ack-note', default='')
ap.add_argument('--time', required=True)
a = ap.parse_args()

cb = open(CORR, 'rb').read()
print('CORRECTIONS 指纹：%d B / %s / %d 条 / max APP-%s'
      % (len(cb), hashlib.sha256(cb).hexdigest(),
         len(re.findall(r'^## APP-(\d+)', cb.decode('utf-8'), re.M)),
         max(int(x) for x in re.findall(r'^## APP-(\d+)',
                                        cb.decode('utf-8'), re.M))))

body = io.open(a.body_file, encoding='utf-8').read().rstrip('\n')
lines = body.split('\n')
title = lines[0]
rest = '\n'.join(lines[1:]).lstrip('\n')
blk_b = len(body.encode('utf-8'))
blk_sha = hashlib.sha256(body.encode('utf-8')).hexdigest()

# ── companion：标题说明 + 逐字正文 ─────────────────────────────
hdr = ('# STATUS_APP §327 归档（2026-12-11）\n\n'
       '**本文件是 `status/app/STATUS_APP.md` §327 的整块逐字归档**'
       '（压缩腾位置，正文一字未改）。\n\n'
       '- 节标题：`%s`\n'
       '- 归档块字节数：**%d B**\n'
       '- 归档块 SHA256：**`%s`**\n'
       '- 归档时间：%s\n\n'
       '---\n\n'
       % (title, blk_b, blk_sha, a.time))
io.open(COMP, 'w', encoding='utf-8', newline='\n').write(hdr + body + '\n')
arch = open(COMP, 'rb').read()
print('companion ⇒', COMP, len(arch), 'B')

# ── STATUS 里放紧凑版（摘要要点 + 指针行） ──────────────────────
compact = (
    title + '\n\n'
    '> **正文已整块逐字归档** ⇒ `status/app/STATUS_APP_sec327_detail_20261211.md`'
    '（**%d B**／正文块 SHA256 `%s`）\n'
    '> —— 本节要点（完整口径、逐条证据、原始字段见 companion）：\n'
    '>\n'
    '> **§0 开工指纹**：CORRECTIONS_APP.md **115 386 B／SHA256 `6bc9a8e2…22d26`／'
    'mtime 2026-12-11 02:16:22／36 条／max APP-183**；QQ 邮箱三封 APP-181/182/183 '
    '与局域网文件**逐条一致**；**APP-184 是本轮执行中途追加的**'
    '（→ 37 条／116 918 B／SHA256 `11a12de0…49593`）⇒ §5 已按它重写。\n'
    '>\n'
    '> **§1 APP-181（已查清，非产品缺陷）**：v2 暖臂 `tail` 只有 3 行 ⇒ **卡在开默认音频设备**'
    '（连「播放流已启动」都没打出来），**不是编译慢、不是产品热启动慢**；'
    '另查出 v2 冷臂 `rc=None` 假 FAIL。**v5 走产品 CLI 门禁 8/8 过**：'
    '冷 **就绪 +270.5 s／加载 268.6 s／20 句／rc 0**；'
    '热 **就绪 +14.8 s／加载 12.8 s／命中 tts_npu_cache（11 个 blob）／20 句／rc 0／82.06 s**。'
    '⇒ **产品事实**：产品 CLI **从不传 `--tts-cache-dir`** ⇒ 真实缓存在 '
    '`LOCALAPPDATA\\Confucius4LiveCaption\\tts_npu_cache`（该参数是空转）。\n'
    '>\n'
    '> **§2 APP-182 §一（判据已按裁定改正）**：`pyvenv_relative_home` ⇒「**有 pyvenv.cfg 才检查**」；'
    '`no_cuda_artifacts` ⇒「**只查 CUDA 运行库与 cuda_env 目录**」；'
    '改动落 `app179_extract.py` ＋ `app179_smoke_fixed.py`。\n'
    '>\n'
    '> **§3 APP-183 §一（zip）**：旧 zip ⇒ **`…_v1.2.2_HOLD.zip`**（不删）；'
    '🔴 **旧 zip 的 64 个 websockets 全在 `.runtime_deps/`，site-packages 下 0 个** ⇒ '
    'EXT 必然报缺依赖；`C:\\lc122_iso` 里有 websockets 是因为**上一会话打完 zip 才装进源包**'
    '⇒ **打包时序缺陷，非产品缺陷**。import 全量检查 **22 目标／14 OK／8 个「缺」逐一定性均无需补装**。'
    '**r2 = 5 312 555 309 B／10 992 条目／testzip 干净／.pyc 0**；'
    '首个 r2（混 52 个 .pyc）⇒ 改名 **`…_r2_HOLD.zip`** 保留，89 个 .pyc **改名挪到包外隔离（可还原）**。\n'
    '>\n'
    '> **§4 APP-183 §二（试听 4 段全 PASS）**：**25/25/25/20 s**'
    '（开头/中段/结尾 ＋ **G-048 前后各 10 s**），**原声+配音混音**，'
    '非零占比 **0.963/0.985/0.970/0.992**；落 `LiveCaption_MiniMVP_v1.2.2_r2_listen\\`。'
    '修掉两个脚本口径缺陷：① **混音路径无扩展名** ⇒ soundfile 落盘失败（**顺带更正 §326 的「本形态不生成」说法**）；'
    '② **缓冲区开成 898 s** ⇒ seg3 全零 ⇒ 改「只按原声长度」＋ **新增「非零占比 ≥ 0.5」判据**。\n'
    '>\n'
    '> **§5 APP-184 §1（历史 zip 结论已更正）**：上一稿「从来没在本机存在过」**是错的**。'
    '按证据：**v1.1.1.zip**（5 212 403 155 B／11-23 10:31:48／**11-25 磁盘实测**／**§233 记「发客户发它」**）、'
    '**v1.1.zip**、**v1.2.zip**、**v1.2.1.zip**（12-01 后被 reviewer 改名 `*_RETIRED_BAD_20261202`）、'
    '**v2.0/v2.1/v2.2.zip**（v2.1 路径仍记在 `results/app/DELIVERY_2.1.json`）——'
    '**逐条见 companion 表**；**现在全盘 0 命中** ⇒ **很可能在 §326 清空的 435 GB 里、已不可恢复**。'
    '🔴 **顺带更正本模块旧口径**：「**v2.x 历来无 zip**」**不对**（v2.0/v2.1/v2.2 都打过）。'
    '**§326 说的「全部保留」指【目录】，目录确实都在**。'
    '**回收站现状 6.82 GiB／155 条**（含 `$I` 元数据可还原原路径），**点名 10 个 zip 全部 0 命中** ⇒ '
    '**本轮未清空、未恢复、未删任何东西**。'
    '**shim 溯源**：`…\\WorkBuddy\\versions\\5.12.3\\…\\sandbox-center-runtime-kit\\shim\\`'
    '（`sitecustomize.py` 拦 python 删除 API ⇒ 改送回收站；`safe-delete-bulk-guard.*` 批量守卫，'
    '阈值 `CODEBUDDY_SAFE_DELETE_BULK_THRESHOLD`，本轮实测 50）⇒ **对 App/ASR/TTS/MT/EXT/LFM 全部会话生效**，'
    '**不随包分发**。\n'
    '>\n'
    '> **§6 r2 隔离实跑 14/14**：冒烟 9 项全过（含 **websockets 包内真 import ⇒ 17.4**）；'
    '**EXT 服务就绪=True／WS 握手成功（下行 37 条）／TTS 段数 35**；'
    '**App 本体 rc=0／rows 34／eos 34／丢弃 0／失败 0**。'
    '修掉第四个脚本缺陷：**EXT 配对 HTTP 端口 = BRIDGE_PORT+1** ⇒ 我传的 8766 被抢占 ⇒ WS 握手 404 ⇒ 改 8770。\n'
    '>\n'
    '> **§8 边界**：**不签 ACCEPTED、不外发、不做 SHA**；**未删任何 zip/目录/模型/结果数据**、'
    '**未清空回收站、未恢复**；**未改客户包内容**（只把 .pyc 改名挪到包外）；'
    '**未修改 CORRECTIONS_APP.md**（只读）。'
    '🟡 **本条需等 reviewer 复核**：「很可能在 §326 清空的 435 GB 里」是**推断非直接证据**；'
    '并请裁定**是否授权发邮件问用户**是否需要找回这些 zip。\n'
    % (blk_b, blk_sha))

b = open(STATUS, 'rb').read()
old = b.decode('utf-8')
bak = STATUS + '.bak_app327'
shutil.copy2(STATUS, bak)
print('备份 ⇒', bak, len(b), 'B')

ack_re = re.compile(r'^last_ack: .*$', re.M)
am = ack_re.search(old); assert am
old_ack_line = am.group(0)
new_ack_line = 'last_ack: %s%s' % (a.last_ack, a.ack_note)
assert old.count(old_ack_line) == 1

tm_re = re.compile(r'^更新时间: .*$', re.M)
tmm = tm_re.search(old); assert tmm
old_time_line = tmm.group(0)
new_time_line = '更新时间: %s' % a.time
assert old.count(old_time_line) == 1

new = old.replace(old_ack_line, new_ack_line, 1)
new = new.replace(old_time_line, new_time_line, 1)
assert '## §327' not in new, '§327 已存在'
new = new.rstrip('\n') + '\n\n' + compact

nb = new.encode('utf-8'); nt = nb.decode('utf-8')
ok = True
rebuilt = nt.replace(new_ack_line, old_ack_line, 1).replace(new_time_line, old_time_line, 1)
idx = rebuilt.find('\n## §327')
if idx < 0:
    print('FAIL：找不到 §327'); ok = False
else:
    if rebuilt[:idx].rstrip('\n') != old.rstrip('\n'):
        print('FAIL：旧正文被改动'); ok = False
    else:
        print('旧正文逐字未变 OK')
# 反向还原：companion 去掉头部后应能逐字还原 §327 正文块
if arch.decode('utf-8').split('---\n\n', 1)[1].rstrip('\n') != body:
    print('FAIL：companion 不能逐字还原 §327 正文'); ok = False
else:
    print('反向还原证明 OK（companion 逐字 == §327 正文块）')
if len(nb) > LIMIT_B:
    print('FAIL：超字节限额 %d > %d' % (len(nb), LIMIT_B)); ok = False
if nt.count('\n') + 1 > LIMIT_L:
    print('FAIL：超行数限额 %d > %d' % (nt.count('\n') + 1, LIMIT_L)); ok = False

if not ok:
    shutil.copy2(bak, STATUS)
    print('已还原备份 ⇒ 零改动')
    sys.exit(1)

io.open(STATUS, 'w', encoding='utf-8', newline='\n').write(nt)
print('新 STATUS = %d B / %d 行（限额 %d B / %d 行）'
      % (len(nb), nt.count('\n') + 1, LIMIT_B, LIMIT_L))
print('last_ack:', new_ack_line)
print('更新时间:', new_time_line)
print('OK')
