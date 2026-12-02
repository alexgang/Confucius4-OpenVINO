#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""APP-164 §3 —— 生成**仓外**的会议短语词表（不进任何仓库）。

reviewer 指令（APP-164 §3）：
  · 词表文件放仓库外：`C:\\Users\\Trekker-PTL\\shared\\redact\\meeting_phrases.txt`
  · 用 A 上现有的 **SPE 与 QGS 参考转写与译文**生成：
      中文取连续 **12 个汉字以上**的片段；英文取连续 **6 个词以上**的片段；
      按句切成片段，一行一条。
  · 这个文件**不进任何仓库**。
  · hook 按片段做子串匹配，大小写和空白归一后比较；命中就 exit 1，
    只打印**文件名和命中条数**，不打印片段内容。

源：`shared/app161_desen/corpus_meta.json` 的 `per_file`（就是 A 上那批 SPE/QGS
参考转写与译文的清单）。另外把 `corpus_v3_keys.json` 的 321 条**已验证命中过
294 个路径**的归一化片段并进去 ⇒ 新词表是旧词表的**超集**，检测力只增不减。

🔴 输出文件在 **shared/**（仓外），生成脚本本身入库（§222：证据/产生脚本同入库）。
"""
import io
import json
import os
import re
import sys
import time

HOME = 'C:/Users/Trekker-PTL'
REPO = HOME + '/confucius4-openvino'
META = HOME + '/shared/app161_desen/corpus_meta.json'
V3 = HOME + '/shared/app161_desen/corpus_v3_keys.json'
OUT = HOME + '/shared/redact/meeting_phrases.txt'
SENT = HOME + '/shared/redact/meeting_sentences.txt'
RESULT = REPO + '/results/app/app164_phrase_list.json'

CJK_RE = re.compile(r'[\u4e00-\u9fff]')
WORD_RE = re.compile(r"[A-Za-z][A-Za-z'’\-]*")
SENT_SPLIT = re.compile(r'[。！？!?；;\n\r]+')

MIN_CJK = 12
MIN_WORDS = 6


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
    """按句切 ⇒ 中文连续 12+ 汉字 / 英文连续 6+ 词。"""
    got = []
    for sent in SENT_SPLIT.split(text or ''):
        # 中文连续段
        for m in re.finditer(r'[\u4e00-\u9fff]{%d,}' % MIN_CJK, sent):
            got.append(m.group(0))
        # 英文连续 6+ 词（允许标点夹在词间，用空格归一）
        words = WORD_RE.findall(sent)
        if len(words) >= MIN_WORDS:
            for i in range(0, len(words) - MIN_WORDS + 1):
                seg = words[i:i + MIN_WORDS]
                got.append(' '.join(seg))
    return got


def sentences(text):
    """**整句**级片段（中文连续 12+ 汉字 / 英文连续 6+ 词的**整句**）。

    🔴 为什么另出一张表：APP-161 的 `corpus_keys.json`（665 条）里**混进了
       技术标识符**（`t_first_packet`／`underflow_in_sentence` 等遥测字段名）
       ⇒ 拿它当判据会把正文里的正常技术词误替换掉。
       ⇒ 这里从**源文件**重新取「整句」，自带词边界 ⇒ 不含标识符。
    """
    got = []
    for sent in SENT_SPLIT.split(text or ''):
        s = sent.strip()
        if not s:
            continue
        if re.search(r'[\u4e00-\u9fff]', s):
            for m in re.finditer(r'[\u4e00-\u9fff]{%d,}' % MIN_CJK, s):
                got.append(m.group(0))
        else:
            words = WORD_RE.findall(s)
            if len(words) >= MIN_WORDS:
                got.append(' '.join(words))
    return got


def main():
    assert os.path.isfile(META), META
    meta = json.load(io.open(META, encoding='utf-8'))
    per = meta.get('per_file', {})
    print('源文件 %d 个（corpus_meta.per_file）' % len(per))

    phrases = set()
    whole = set()
    n_src = 0
    for rel in per:
        p = os.path.join(REPO, rel.replace('/', os.sep))
        ts = texts_from(p)
        if ts:
            n_src += 1
        for t in ts:
            phrases.update(segments(t))
            whole.update(sentences(t))

    # 🔴 并入已验证的 321 条（超集，检测力只增不减）
    v3 = json.load(io.open(V3, encoding='utf-8')) if os.path.isfile(V3) else []
    for k in v3:
        if isinstance(k, str) and k:
            phrases.add(k)

    # 只留真正可匹配的片段（去纯空白/控制符）
    phrases = {p for p in phrases if p.strip() and not any(
        ord(c) < 32 for c in p)}

    d = os.path.dirname(OUT)
    if not os.path.isdir(d):
        os.makedirs(d)
    tmp = OUT + '.tmp'
    with io.open(tmp, 'w', encoding='utf-8', newline='\n') as f:
        for p in sorted(phrases):
            f.write(p + '\n')
    os.replace(tmp, OUT)

    # 🔴 整句表（另存一份，仓外）：不带技术标识符的「整句」口径
    whole = {p for p in whole if p.strip() and not any(ord(c) < 32 for c in p)}
    tmp2 = SENT + '.tmp'
    with io.open(tmp2, 'w', encoding='utf-8', newline='\n') as f:
        for p in sorted(whole):
            f.write(p + '\n')
    os.replace(tmp2, SENT)

    # 反证/验收：新词表必须**完全包含**旧 321 条
    lines = [x.strip('\n') for x in io.open(OUT, encoding='utf-8')]
    missing = [k for k in v3 if k not in lines]
    assert not missing, '旧词表有 %d 条没进新词表' % len(missing)
    assert all(len(x) > 0 for x in lines)

    res = {
        'at': time.strftime('%Y-%m-%d %H:%M:%S'),
        'path': OUT,
        'in_repo': False,
        'n_source_files_listed': len(per),
        'n_source_files_read': n_src,
        'n_phrases': len(lines),
        'sentence_table': SENT,
        'n_sentences': len(whole),
        'n_legacy_v3_keys': len(v3),
        'legacy_all_included': True,
        'n_cjk_ge_12': sum(1 for x in lines if len(CJK_RE.findall(x)) >= 12),
        'n_en_ge_6_words': sum(
            1 for x in lines if len(WORD_RE.findall(x)) >= 6),
        'bytes': os.path.getsize(OUT),
    }
    with io.open(RESULT, 'w', encoding='utf-8', newline='\n') as f:
        f.write(json.dumps(res, ensure_ascii=False, indent=1))
    print(json.dumps(res, ensure_ascii=False))
    return 0


if __name__ == '__main__':
    sys.exit(main())
