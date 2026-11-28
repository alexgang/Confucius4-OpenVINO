"""在自检脚本里补一条**中文嵌入**回归判据（中文没有词边界 ⇒ 边界检查不得误伤）。

🔴 RULES §0：测试串从编号表现取，脚本里不写任何会议原句。
"""
import io

p = r'C:\Users\Trekker-PTL\confucius4-openvino\results\app\_app252_desen_lib_selftest.py'
s = io.open(p, encoding='utf-8').read()

old = """    # ⑧ 提交信息通道"""
new = """    # ⑦bis 🔴 **中文嵌入**回归：中文句夹在中文里 ⇒ 必须被替换
    #      （词边界检查曾把中文句误判为越界 ⇒ 永远替换不掉 ⇒ 相对 §249/§250 的回归）
    cjk = [k for k in keys if any('\\u4e00' <= ch <= '\\u9fff' for ch in k)]
    print('⑦bis 含中文的句子数 = %d' % len(cjk))
    if not cjk:
        fails.append('⑦bis 找不到中文句子（判据失效）')
    else:
        k2 = cjk[0]
        line_cjk = '会议原文示例：前置中文' + k2 + '后置中文。'
        new4, n4 = L.scrub_text(line_cjk)
        ok4 = (n4 >= 1 and '[会议句 idx ' in new4 and k2 not in new4)
        print('   中文嵌入形态：替换次数=%d 占位符=%s 原句仍在=%s ⇒ %s'
              % (n4, '[会议句 idx ' in new4, k2 in new4, 'OK' if ok4 else 'FAIL'))
        if not ok4:
            fails.append('⑦bis 中文嵌入没被替换')

    # ⑧ 提交信息通道"""
assert old in s, 'anchor not found'
s = s.replace(old, new, 1)
s = s.replace("    print('自检 PASS（8 项全过，含反证组）')",
              "    print('自检 PASS（9 项全过，含反证组）')")
io.open(p, 'w', encoding='utf-8', newline='\n').write(s)
print('selftest patched with CJK-embedding case')
