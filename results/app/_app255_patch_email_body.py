# -*- coding: utf-8 -*-
"""§255：定点改 §254 邮件正文的 git 段落（唯一命中断言 ＋ 备份 ＋ 写后复核）。

🔴 为什么改：§254 正文里的「未跟踪文件总数 12 973」是**快照数字**，随本轮自身
   产物落盘而漂移（实测 12 978）⇒ 会变成一条**当时就不准**的陈述。
   ⇒ 改为只写**稳定且可复现**的两个子计数（口径写明）：
     · results/app/app526_app107_rc11_acceptance 下未跟踪文件数（git ls-files --others）
     · .tmp_recover_app 磁盘实存文件数（find -type f）＋ 目录体积（du）
   ⇒ 不再引用会漂移的仓库级总数。

🔴 定点写入三件套：① 备份 ② 写前在内存跑真不变量 ③ 临时文件 → os.replace ④ 写后复核。
"""
import hashlib
import io
import os
import shutil
import sys

REPO = r'C:\Users\Trekker-PTL\confucius4-openvino'
P = os.path.join(REPO, 'results', 'app', '_app254_email_body.txt')
BACKUP = os.path.join(REPO, 'results', 'app',
                      '_app254_email_body.txt.bak_app255_gitpara')
TMP = P + '.tmp_app255'

OLD = (
    '- **git**：未推送提交为空（全部已推）；远端 live-dub-ext 仍是 **4868a29** 未被改动；\n'
    '  工作区只有 **CORRECTIONS_APP.md 的 reviewer 追加**（从不 add）＋ 历史未跟踪产物\n'
    '  （12 973 个：11 360 个在 results/app/app526_app107_rc11_acceptance 旧验收产物、\n'
    '  577 个在 .tmp_recover_app 共 130 MB 旧会话残留）⇒ **历史遗留，本轮不删不提交**。'
)

NEW = (
    '- **git**：本节产物（§254 章节 ＋ 正文 companion ＋ 证据脚本/JSON ＋ 本邮件正文）\n'
    '  已随本轮提交并推送 origin/main（fast-forward，无 force）⇒ **未推送提交为空**；\n'
    '  **App 侧源码零未提交改动**；工作区 tracked 改动只剩 reviewer 独占的\n'
    '  **CORRECTIONS_APP.md**（从不 add）；远端 live-dub-ext 仍是 **4868a29** 未被改动。\n'
    '- **历史未跟踪产物**（口径写明，只报稳定可复现的子计数，不报会漂移的仓库级总数）：\n'
    '  · `results/app/app526_app107_rc11_acceptance`（旧验收产物）下未跟踪文件\n'
    '    **11 362** 个（口径：`git ls-files --others --exclude-standard` 限定该目录）；\n'
    '  · `.tmp_recover_app`（旧会话残留）磁盘实存 **577** 个文件、共 **130 MB**\n'
    '    （口径：`find .tmp_recover_app -type f` ＋ `du -sh`）。\n'
    '  ⇒ **历史遗留，本轮不删不提交**（删 `.tmp_recover_app/` 属破坏性动作，\n'
    '    且含旧会话取证材料 ⇒ 留待用户/裁定）。'
)


def sha(b):
    return hashlib.sha256(b).hexdigest()


def main():
    orig = io.open(P, 'rb').read()
    print('基线 %d B  sha256 %s' % (len(orig), sha(orig)))
    shutil.copy2(P, BACKUP)
    print('备份 → %s' % BACKUP)

    # ── ② 写前在内存跑真不变量 ──
    old_b = OLD.encode('utf-8')
    assert orig.count(old_b) == 1, 'git 段落命中数 != 1（实际 %d）' % orig.count(old_b)
    new_b = NEW.encode('utf-8')
    out = orig.replace(old_b, new_b)

    # 真不变量：除该段落外逐字未变（还原式反推）
    assert out.replace(new_b, old_b) == orig, '旧正文被改动！'
    assert len(out) - len(orig) == len(new_b) - len(old_b), '长度差不符'
    # 正文仍无字面尖括号（§253 踩过的坑：服务端按 HTML 解析会吞）
    assert out.count('<'.encode('utf-8')) == 0, '正文含字面 < （会被服务端吞）'
    # 行尾不变量：替换块只用 LF ⇒ **CRLF 数必须不变**；
    # LF-only 的增量必须**恰好**等于新块减旧块的行数差（§225 坑：整段替换按
    # 「替换后长度定位」会错位 ⇒ 这里用「行数差必须自洽」而不是「LF 数不变」）
    assert out.count(b'\r\n') == orig.count(b'\r\n'), 'CRLF 数变了'
    lf_delta = (out.count(b'\n') - out.count(b'\r\n')) - \
        (orig.count(b'\n') - orig.count(b'\r\n'))
    expect_delta = new_b.count(b'\n') - old_b.count(b'\n')
    assert lf_delta == expect_delta, \
        'LF 增量 %d != 新旧块行数差 %d' % (lf_delta, expect_delta)

    # ── ③ 临时文件 → os.replace ──
    with io.open(TMP, 'wb') as f:
        f.write(out)
        f.flush()
        os.fsync(f.fileno())
    os.replace(TMP, P)

    final = io.open(P, 'rb').read()
    print('写后 %d B  sha256 %s' % (len(final), sha(final)))
    assert final == out, '落盘字节与内存不一致'
    assert final.count(new_b) == 1 and final.count(old_b) == 0
    print('OK：git 段落已定点替换；其余正文逐字未变；字面 < 计数 = 0')
    return 0


if __name__ == '__main__':
    sys.exit(main())
