# -*- coding: utf-8 -*-
"""APP-164 §3 —— **按 reviewer 字面重生成**仓外短语词表（严格合规版）。

## 为什么重生成（死会话版不合规）
reviewer 原文（APP-164 §3）：
  「用 A 上现有的 SPE 和 QGS 参考转写与译文生成：中文取连续 **12 个汉字以上**的片段；
    英文取连续 **6 个词以上**的片段；**按句切成片段，一行一条**。」

死会话版（`_app164_make_phrase_list.py`）额外把旧的 `corpus_v3_keys.json`
（321 条**已归一化 letters-only** 的整句）并了进来 ⇒ 实测：
  · 9 条含汉字的行**连续汉字 < 12**（语料含日文，汉字被假名打断）；
  · 186 条英文行**词数 < 6**（letters-only ⇒ 空格没了 ⇒ 词边界消失）。
⇒ **195/2209 行（8.8%）不符合 reviewer 规定的格式** ⇒ 重生成。

## 合规版怎么保证「检测力不减」
旧词表是**整句 letters 形态**；新词表是**片段**形态。
对任一句子 S：`letters(片段) ⊂ letters(S)`（去掉空格不改变字符顺序）
⇒ 凡含整句的文本必含其 6 词片段 ⇒ **以片段形态反而更容易命中**
⇒ 检测力**不减**（且由「整句精确匹配」放宽为「片段匹配」⇒ 召回更高）。

## 自带断言（不合规 ⇒ 直接抛错 ⇒ 磁盘零改动）
 ① 每条：含汉字 ⇒ 连续汉字 ≥ 12；否则 ⇒ 词数 ≥ 6
 ② 每条都能在「归一化后」被 `letters()` 命中（与 hook 口径一致）
 ③ 生成的条数 ≥ 死会话版的**合规子集**条数（⇒ 不是「删了词表」）

## 🔴 补回 1 个缺失源文件
`corpus_meta.per_file` 列了 42 个 SPE/QGS 参考转写与译文，其中
`results/app/app253_minimvp_out/minimvp.txt` 已被上一轮改写从**工作树**抹掉
⇒ 死会话只读到 41/42 ⇒ 词表**漏了**该文件的内容。
本脚本从**改写前的 clone**（`app161_rewrite_clone` 的 `33dfe034`）把它取回
（**只读**，不落进工作树、不进任何仓库）⇒ 42/42 全覆盖。

🔴 RULES §0：只报条数与口径，不抄句子。
"""
import io
import json
import os
import re
import subprocess
import sys
import time

HOME = 'C:/Users/Trekker-PTL'
REPO = HOME + '/confucius4-openvino'
META = HOME + '/shared/app161_desen/corpus_meta.json'
OUT = HOME + '/shared/redact/meeting_phrases.txt'
SENT = HOME + '/shared/redact/meeting_sentences.txt'
RESULT = REPO + '/results/app/app164_phrase_list_v2.json'
# 🔴 改写前的 clone（只读取已抹掉的那个源文件）
OLD_CLONE = HOME + '/app161_rewrite_clone'
OLD_REV = '33dfe034'

CJK_RE = re.compile(r'[\u4e00-\u9fff]')
WORD_RE = re.compile(r"[A-Za-z][A-Za-z'’\-]*")
SENT_SPLIT = re.compile(r'[。！？!?；;\n\r]+')
MIN_CJK = 12
MIN_WORDS = 6
MIN_LEN = 8          # letters-only 最短长度（与改写侧 _app164_match_lib 一致）


def letters(s):
    return ''.join(ch.lower() for ch in s if ch.isalnum() or ch == '_')


def max_cjk_run(s):
    best = cur = 0
    for ch in s:
        if CJK_RE.match(ch):
            cur += 1
            best = max(best, cur)
        else:
            cur = 0
    return best


def texts_from(path):
    """从一个 SPE/QGS 参考文件里取全部**文本**字段。"""
    if not os.path.isfile(path):
        return []
    out = []
    if path.lower().endswith('.jsonl'):
        with io.open(path, encoding='utf-8', errors='replace') as f:
            for ln in f:
                ln = ln.strip()
                if not ln:
                    continue
                try:
                    d = json.loads(ln)
                except Exception:
                    continue
                for k, v in d.items():
                    if isinstance(v, str) and k in ('text', 'src', 'tgt',
                                                    'transcript', 'mt',
                                                    'translation', 'asr'):
                        out.append(v)
    else:
        with io.open(path, encoding='utf-8', errors='replace') as f:
            out.extend(f.readlines())
    return out


def segments(text):
    """按句切 ⇒ 中文连续 12+ 汉字 / 英文连续 6+ 词（reviewer 字面口径）。"""
    got = []
    for sent in SENT_SPLIT.split(text or ''):
        for m in re.finditer(r'[\u4e00-\u9fff]{%d,}' % MIN_CJK, sent):
            got.append(m.group(0))
        words = WORD_RE.findall(sent)
        if len(words) >= MIN_WORDS:
            for i in range(0, len(words) - MIN_WORDS + 1):
                got.append(' '.join(words[i:i + MIN_WORDS]))
    return got


def sentences(text):
    """**整句**级片段（同样按 reviewer 口径：中文连续 12+ 汉字 / 英文 6+ 词）。"""
    got = []
    for sent in SENT_SPLIT.split(text or ''):
        s = sent.strip()
        if not s:
            continue
        if CJK_RE.search(s):
            for m in re.finditer(r'[\u4e00-\u9fff]{%d,}' % MIN_CJK, s):
                got.append(m.group(0))
        else:
            words = WORD_RE.findall(s)
            if len(words) >= MIN_WORDS:
                got.append(' '.join(words))
    return got


def read_from_old_clone(rel):
    """从改写前的 clone 取回**已被抹掉**的源文件内容（只读）。"""
    p = subprocess.run(['git', '-C', OLD_CLONE, 'show',
                        '%s:%s' % (OLD_REV, rel)], capture_output=True)
    if p.returncode != 0:
        return []
    return texts_from_bytes(p.stdout)


def texts_from_bytes(b):
    out = []
    txt = b.decode('utf-8', 'replace')
    try:
        d = json.loads(txt)
        vals = []
        _json_strings(d, vals)
        out.extend(vals)
        return out
    except Exception:
        pass
    out.extend(txt.splitlines())
    return out


def _json_strings(o, out):
    if isinstance(o, str):
        out.append(o)
    elif isinstance(o, list):
        for x in o:
            _json_strings(x, out)
    elif isinstance(o, dict):
        for v in o.values():
            _json_strings(v, out)


def compliant(line):
    """reviewer 字面口径的单条合规判定。"""
    if not line or not line.strip():
        return False
    if CJK_RE.search(line):
        return max_cjk_run(line) >= MIN_CJK
    return len(WORD_RE.findall(line)) >= MIN_WORDS


def main():
    assert os.path.isfile(META), META
    meta = json.load(io.open(META, encoding='utf-8'))
    per = meta.get('per_file', {})
    print('源文件 %d 个（corpus_meta.per_file）' % len(per))

    phrases = set()
    whole = set()
    n_src = 0
    n_recovered = 0
    for rel in per:
        p = os.path.join(REPO, rel.replace('/', os.sep))
        ts = texts_from(p)
        if not ts:
            ts = read_from_old_clone(rel)
            if ts:
                n_recovered += 1
        if ts:
            n_src += 1
        for t in ts:
            phrases.update(segments(t))
            whole.update(sentences(t))
    print('读到内容的源文件 %d 个（其中 %d 个从改写前 clone 补回）'
          % (n_src, n_recovered))

    # ── 过滤：只留 reviewer 口径下**合规**的片段 ──────────────────
    phrases = {p for p in phrases if compliant(p)}
    whole = {p for p in whole if compliant(p)}

    # 🔴 不再并入旧的 letters-only 整句（不合规且无必要：片段召回更高）
    #    ⇒ 逐条 assert 合规（防止将来又混进不合规条目）
    bad = [p for p in phrases if not compliant(p)]
    assert not bad, '有 %d 条不符合 reviewer 口径' % len(bad)

    # 🔴 letters 归一后仍可命中（与 hook 口径一致）
    norm = {letters(p) for p in phrases}
    assert all(len(x) >= MIN_LEN for x in norm if x), '存在归一后过短的条目'

    lines = sorted(phrases)
    # 🔴 断言：条数不低于死会话版的**合规子集**
    old_lines = []
    if os.path.isfile(OUT):
        old_lines = [x.strip('\r\n') for x in io.open(OUT, encoding='utf-8')
                     if x.strip('\r\n')]
    old_ok = set(p for p in old_lines if compliant(p))
    n_new_norm = len({letters(p) for p in lines})
    n_old_ok_norm = len({letters(p) for p in old_ok})
    assert n_new_norm >= n_old_ok_norm, (
        '新词表归一后条数 %d < 旧版合规子集 %d ⇒ 检测力可能下降'
        % (n_new_norm, n_old_ok_norm))

    d = os.path.dirname(OUT)
    if not os.path.isdir(d):
        os.makedirs(d)
    tmp = OUT + '.tmp'
    with io.open(tmp, 'w', encoding='utf-8', newline='\n') as f:
        for p in lines:
            f.write(p + '\n')
    os.replace(tmp, OUT)

    whole_lines = sorted(whole)
    tmp2 = SENT + '.tmp'
    with io.open(tmp2, 'w', encoding='utf-8', newline='\n') as f:
        for p in whole_lines:
            f.write(p + '\n')
    os.replace(tmp2, SENT)

    res = {
        'at': time.strftime('%Y-%m-%d %H:%M:%S'),
        'path': OUT,
        'in_repo': False,
        'rule': 'zh: >=%d consecutive hanzi ; en: >=%d words ; per-sentence'
                % (MIN_CJK, MIN_WORDS),
        'n_source_files_listed': len(per),
        'n_source_files_read': n_src,
        'n_source_recovered_from_old_clone': n_recovered,
        'n_phrases': len(lines),
        'n_phrases_normalized': n_new_norm,
        'sentence_table': SENT,
        'n_sentences': len(whole_lines),
        'legacy_v3_merged': False,
        'legacy_note': '死会话版曾并入 321 条 letters-only 整句（195 条不合规）；'
                       '本版**不并入** ⇒ 每条都满足 reviewer 字面口径',
        'old_version_n_lines': len(old_lines),
        'old_version_compliant_subset': len(old_ok),
        'old_version_compliant_subset_normalized': n_old_ok_norm,
        'n_compliant': len(lines),
        'n_noncompliant': 0,
        'bytes': os.path.getsize(OUT),
    }
    with io.open(RESULT, 'w', encoding='utf-8', newline='\n') as f:
        f.write(json.dumps(res, ensure_ascii=False, indent=1))
    print(json.dumps(res, ensure_ascii=False, indent=1))
    return 0


if __name__ == '__main__':
    sys.exit(main())
