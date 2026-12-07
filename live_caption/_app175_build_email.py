# -*- coding: utf-8 -*-
"""APP-175 §收尾轮：构建 STATUS 邮件正文（**从磁盘读**，产物不入库）。

🔴 发信三闸（§253）：
  ① 正文**禁字面尖括号**（服务端按 HTML 解析会吞）⇒ 发前查 `<` 计数 == 0；
  ② 正文无 U+FFFD；
  ③ 正文无裸 CR。
正文写到**仓库外**，由发信步骤从磁盘读。
"""
import io
import os

OUT = r'C:\Users\Trekker-PTL\shared\app175_status_email_body.txt'

BODY = """APP-175 STATUS（App 模块，2026-12-07 15:10）

本条已执行完毕，STATUS 已追加第 305 节，last_ack 保持 APP-175。
本轮是接续死会话的收尾轮：上一会话 13:00 起执行 APP-175，13:58 后失联，
15:00 本轮拿到 TAKEOVER，从断点继续，没有从头重做。

一、本轮性质与租约
- acquire app 返回 TAKEOVER（上一会话 token 5250cb0d，最后心跳 13:58:43，
  note 写 APP-175 sec1/sec2/sec4 done、sec3 final scan running，无存活子进程）。
- 本轮 token 8c79a025，每步 beat，收尾 release。
- 死会话的遗留：第 1、2、4 节的证据与产物都已落盘，STATUS 第 304 节也已写完，
  但守卫改动与源模板改动都没提交，回归测试也没入库，STATUS 邮件没发。
  本轮做的是复核加补缺口加提交加发信。
- 纠偏通道六路全查：局域网文件 106543 字节、31 条、最大 APP-175；
  QQ 收件箱全量列举无 App 纠偏邮件，检索 APP-175 与 APP-176 均 0 命中。
  本轮没有编号大于 APP-175 的新纠偏。

二、第 2 节 G-128 收紧（已落地已提交）
- 守卫删掉 APP-173 第 2 节 a 的 not remotes 降级兜底。remote_sha 非全零且本地不存在时
  直接抛错，调用方 rc=2 阻断，不再当 0 个提交放行；提示先对该 remote 执行 git fetch。
  remote_sha 全零的新分支场景仍走 not remotes，那是正确口径。
- 本轮补了两个真实缺口，都是上一会话漏掉的：
  缺口 A：反证脚本仍指向回归测试的旧路径（在 live_caption 目录下），
  实测直接 FileNotFoundError 崩掉，等于反证在声称的时点不可复现。
  已改为指向 results/app 下的测试文件，修后反证 3 组全部有鉴别力。
  缺口 B：第 304 节写的是测试文件已登记白名单加理由，实际两处白名单都没有它。
  实测该文件会被路径闸拦下，而本条要求三份 hook 和测试一起提交。
  已按 app172_hook_tests.py 的既有先例补登记并逐条写明理由。
  该文件还被 gitignore 的类别规则忽略，与先例一致，用强制添加方式入库。
- 真跑结果：G-128 正反测试 6 项全通过；反证 3 组全有鉴别力，
  其中把守卫还原成漏洞版时第一项 rc=0，正好复现放行漏洞；
  既有 hook 回归 32 项全通过未回退；第 4.4 节模板核对全部通过。

三、第 1 节与第 3 节复核（只读，通过）
- 第 1 节：两个包在 APP-174 之后没有新产物，bridge_token 等四类全部早于 APP-174；
  12 月 7 日零点之后变动的文件恰好 6 个，全部在允许清单内；
  文件数与 APP-173 第 0 节基线一致。
- 第 3 节：死会话在死亡瞬间正在跑最终扫描，本轮重跑复核，
  产物逐字节相同，404556 字节，SHA256 前缀 5dc3c2753575e52ba406。
  9 类凭据形态里只有 base64 类命中 14036 次，分布在 19 个路径；
  其余 8 类全部零命中。命中项按性质归类全是路径、自算的 sha256 指纹和状态文本，
  没有真凭据。没有改写历史，没有提交任何东西。

四、第 4 节补漏项（现状与建议）
- 4.1 包里没有 MT2 时选 INT4 会不会崩：不会，且有回退保护。
  包内只有 mt3-int8sym-cw-q，零 MT2；CLI 的引擎表里没有 INT4 后端，
  GUI 下拉只给三项，INT4 两项根本不出现；强制走 MT2 变量时仍解析到存在的模型目录。
- 4.2 sp9 默认设备闸门：存在，但只覆盖 SpecialMVP，且已与现役版本脱节。
  实跑完整版交付副本 8 通过 6 失败；多数失败是闸门口径过期而非包有缺陷，
  但 ext_launcher.py 里的 reviewer 与 WorkBuddy 字样、以及 numba 的内嵌开发机路径
  是真实的客户可见问题。本轮未改，只登记并交 reviewer 裁定。
- 4.3 交付副本的 cuda_env 脚本内嵌路径：交付副本零命中，用户自用包 34 个命中。
  按要求只报计数，未改。
- 4.4 仓库源模板：真正生产路径是构建脚本，它写出的 Start_Bridge.bat 仍带两行
  内部注释，下一版出包会带回来。已在仓库源模板删掉那两行，
  只留一行面向客户的标题，与 APP-173 清过的交付副本逐字节一致。
  README 三个生成脚本实测没有那种空洞，无需改。
  附带发现：源模板钉的 EXT 版本落后已交付包一版，未改，等 reviewer 裁定。

五、提交与纪律
- 本轮提交 a90894f5，15 个文件；已普通推送 origin main，远端与本地一致。
  入库前逐个核过 blob 与磁盘字节一致。
- 未改纠偏文件，它全程只读；未吞 ASR 模块的 STATUS_ASR.md，两者都未入库。
- 未打包、未签 ACCEPTED、未改客户包、两个包本轮零改动、未 force push、
  未在 CPU 上跑推理或测速、未调 MiniMax。
- 共享机器锁本轮由 EXT 模块持有，本轮作业全是静态审计与 git 操作，
  未取锁、未抢锁、未删锁。
- 收尾复核纠偏文件指纹与开工一致，零改动：106543 字节，
  SHA256 b94882d8c092782ed72e75922a12fad8b5f5e401d926d6b37a743000a83c1db5，
  mtime 2026-12-07 13:19:04，31 条，最大 APP-175。

六、待 reviewer 裁定
- 4.2 的闸门口径过期要不要修，以及 ext_launcher.py 的字样与内嵌路径要不要另开一条。
- 4.4 附带发现：源模板的 EXT 版本钉落后已交付包一版，改不改。
- 本条只报计数与现状，第 4 节的 4.1、4.2、4.3 三项本轮未改。

正文与第 305 节同源：status/app/STATUS_APP_sec305_detail_20261207.md，
SHA256 cf162e9f85d6ec1acbe461b77387449c1f792a2fb8bbe84a766cec13d2c455c7。
"""


def main():
    b = BODY.encode('utf-8')
    # ── 发信三闸（§253）────────────────────────────────────────
    n_lt = BODY.count('<')
    n_gt = BODY.count('>')
    n_fffd = BODY.count('�')
    n_cr = b.count(b'\r')
    assert n_lt == 0, '正文含字面尖括号 %d 个（服务端按 HTML 解析会吞）' % n_lt
    assert n_fffd == 0, '正文含 U+FFFD %d 个' % n_fffd
    assert n_cr == 0, '正文含裸 CR %d 个' % n_cr
    with io.open(OUT, 'w', encoding='utf-8', newline='\n') as f:
        f.write(BODY)
    print('email body -> %s' % OUT)
    print('bytes=%d chars=%d  gates: "<"=%d U+FFFD=%d CR=%d ">"=%d'
          % (len(b), len(BODY), n_lt, n_fffd, n_cr, n_gt))


if __name__ == '__main__':
    main()
