"""APP-158 §252：**核对实发邮件正文 ＝ 入库件**（服务端把正文转成了 HTML ⇒ 先反向规范化）。

判据：
  ① 反向规范化后与磁盘件**逐字节相同**；
  ② **首/中/尾三个地标**全部命中（证明没有中段截断，§224 的教训）；
  ③ 长度一致。
"""
import hashlib
import io
import re
import sys

LOCAL = r'C:\Users\Trekker-PTL\confucius4-openvino\results\app\app252_status_email_body.txt'
# 实发正文（服务端 HTML 化后的原样，从已发箱取回；§253 已把它**入库**到仓库）
SENT_HTML_PATH = r'C:\Users\Trekker-PTL\confucius4-openvino\results\app\app252_status_email_sent.html'


def unhtml(h):
    # 🔴 §253 修正：服务端实际发的是 `<br  />`（br 与 / 之间**两个空格**），
    #    本函数原来只处理 `<br />` / `<br/>` / `<br>` ⇒ 换行标签没被替换，
    #    紧接着的 `<[^>]+>` 把标签连同换行一起抹掉 ⇒ 实发件少 133 B
    #    ⇒ **判据自身缺陷导致假 FAIL**。改用正则容忍空格数差异。
    s = re.sub(r'<br\s*/?>', '\n', h, flags=re.I)
    s = s.replace('&nbsp;', ' ').replace('&gt;', '>').replace('&lt;', '<')
    s = s.replace('&quot;', '"').replace('&amp;', '&')
    s = re.sub(r'<[^>]+>', '', s)
    return s


def main():
    disk = io.open(LOCAL, encoding='utf-8', newline='').read()
    sent = unhtml(io.open(SENT_HTML_PATH, encoding='utf-8', newline='').read())
    same = (disk == sent)
    print('磁盘件 %d B  sha256 %s' % (len(disk.encode('utf-8')),
                                    hashlib.sha256(disk.encode('utf-8')).hexdigest()[:16]))
    print('实发件 %d B（反向规范化后）' % len(sent.encode('utf-8')))
    print('逐字节相同 = %s' % same)
    if not same:
        for i, (a, b) in enumerate(zip(disk, sent)):
            if a != b:
                print('  首个差异位 %d：磁盘 %r vs 实发 %r' % (i, a, b))
                print('  磁盘上下文：%r' % disk[max(0, i - 40):i + 40])
                print('  实发上下文：%r' % sent[max(0, i - 40):i + 40])
                break
        else:
            print('  前缀相同，长度不同（磁盘 %d vs 实发 %d）' % (len(disk), len(sent)))
            print('  磁盘尾部：%r' % disk[len(sent) - 40:][:120])
            print('  实发尾部：%r' % sent[len(disk) - 40:][:120])

    # 首/中/尾三个地标
    marks = [('首', 'App §252 完成'), ('中', '本轮查出并修掉 5 个真缺陷'),
             ('尾', '复核证据：results/app/app158_rewrite_verify.json')]
    ok_all = True
    for tag, m in marks:
        hit = (m in disk) and (m in sent)
        ok_all = ok_all and hit
        print('  [%s] %s 地标「%s」：磁盘=%s 实发=%s'
              % ('PASS' if hit else 'FAIL', tag, m[:24], m in disk, m in sent))
    print('结论：%s' % ('PASS' if (same and ok_all) else 'FAIL'))
    return 0 if (same and ok_all) else 1


if __name__ == '__main__':
    sys.exit(main())
