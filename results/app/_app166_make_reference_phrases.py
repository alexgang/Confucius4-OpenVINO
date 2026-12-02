# -*- coding: utf-8 -*-
"""APP-166 §1：词表改为**只从参考转写/参考译文**生成（不再用 App 自己输出）。

reviewer 指定源：
  · SPE：reports/c026_minimax_raw.json、reports/spe_61min_transcript.txt
         ＋ hy_bench 下的 SPE 参考译文（本机 hy_bench 为空 ⇒ 无可用文件，如实登记）
  · QGS：video_subs/out 下的季度会转写（本机 C:/Users/Trekker-PTL/video_subs/out）

规则（APP-164 §3）：中文连续 12+ 汉字 / 英文连续 6+ 词；按句切成片段，一行一条。
词表仍在仓外 shared/redact/meeting_phrases.txt ⇒ 不进任何仓库。

🔴 RULES §0：证据只报条数与口径，不抄任何会议原句。
"""
import io, json, os, re, sys, hashlib

HOME = 'C:/Users/Trekker-PTL'
REPO = HOME + '/confucius4-openvino'
OUT = HOME + '/shared/redact/meeting_phrases.txt'
RES = REPO + '/results/app/app166_reference_phrases.json'

SRC = [
    REPO + '/reports/c026_minimax_raw.json',
    REPO + '/reports/spe_61min_transcript.txt',
    HOME + '/video_subs/out/261030_83891_1_Daves_Take_Q3_26_Earnings_2.txt',
]
CJK = re.compile(r'[\u4e00-\u9fff]')
WORD = re.compile(r"[A-Za-z][A-Za-z'’\-]*")
SPLIT = re.compile(r'[。！？!?；;\n\r]+')
MIN_CJK, MIN_WORDS, MIN_LEN = 12, 6, 8


def letters(s):
    return ''.join(ch.lower() for ch in s if ch.isalnum() or ch == '_')


def max_cjk_run(s):
    best = cur = 0
    for ch in s:
        cur = cur + 1 if CJK.match(ch) else 0
        best = max(best, cur)
    return best


def compliant(p):
    if max_cjk_run(p) >= MIN_CJK:
        return True
    return len(WORD.findall(p)) >= MIN_WORDS


def texts_from(path):
    if not os.path.isfile(path):
        return []
    raw = io.open(path, encoding='utf-8', errors='replace').read()
    out = []
    if path.endswith('.json'):
        try:
            obj = json.loads(raw)
        except Exception:
            return []
        stack = [obj]
        while stack:
            x = stack.pop()
            if isinstance(x, str):
                out.append(x)
            elif isinstance(x, list):
                stack.extend(x)
            elif isinstance(x, dict):
                stack.extend(x.values())
    else:
        out = [ln for ln in raw.splitlines() if ln.strip()]
    return out


def segments(text):
    # 去掉时间戳前缀 [  0.0-  13.7]
    t = re.sub(r'^\[\s*[\d.]+\s*-\s*[\d.]+\]\s*', '', text)
    out = []
    for sent in SPLIT.split(t):
        sent = sent.strip()
        if not sent:
            continue
        # 按标点再切逗号 → 片段；整句也留
        parts = [x.strip() for x in re.split(r'[,，、]', sent) if x.strip()]
        out.append(sent)
        out.extend(parts)
    # 🔴 片段**长度上限**（APP-164 §3「按句切成片段」）：
    #   参考 json 的整段文本可能长达数千字符 ⇒ 必须再按句号/分号/换行细切，
    #   否则会生成 2111 字符的超长键（非片段、命中语义失真）。
    fine = []
    for s in out:
        chunks = [s] if len(s) <= 200 else [
            x for x in re.split(r'[。！？!?；;.\n\r]', s) if x.strip()]
        for sub in chunks:
            sub = sub.strip()
            if not sub:
                continue
            if len(sub) <= 200:
                fine.append(sub)
                continue
            # 仍超长（无句读符号的原始段落）⇒ 按空白/字符定长滑切成 ≤180 段
            words = sub.split()
            if len(words) > 1:
                cur, n = [], 0
                for w in words:
                    if n + len(w) + 1 > 180 and cur:
                        fine.append(' '.join(cur)); cur, n = [], 0
                    cur.append(w); n += len(w) + 1
                if cur:
                    fine.append(' '.join(cur))
            else:
                for i in range(0, len(sub), 180):
                    fine.append(sub[i:i + 180])
    return fine


def main():
    phrases = set()
    per_src = {}
    for p in SRC:
        ts = texts_from(p)
        n = 0
        for t in ts:
            for seg in segments(t):
                if compliant(seg):
                    phrases.add(seg)
                    n += 1
        per_src[os.path.basename(p)] = {'exists': os.path.isfile(p),
                                        'n_texts': len(ts), 'n_segments': n}
    assert phrases, '参考源未产生任何合规片段'
    # 🔴 片段长度上限断言（APP-164 §3「按句切成片段」）
    _too_long = [p for p in phrases if len(p) > 200]
    assert not _too_long, '存在 %d 条超长片段（>200 字符）' % len(_too_long)
    # letters 归一后仍须命中（hook 口径）
    norm = {letters(p) for p in phrases}
    assert all(len(x) >= MIN_LEN for x in norm if x), '归一后过短的条目'
    assert all(compliant(p) for p in phrases), '存在不合规条目'
    lines = sorted(phrases)
    old = []
    if os.path.isfile(OUT):
        old = [x.strip('\r\n') for x in io.open(OUT, encoding='utf-8')
               if x.strip('\r\n')]
    # 新旧归一集合：新词表来自参考源，与旧词表（App 输出）不同源 ⇒ 不比较大小，
    #  只登记差异（reviewer 明确「不要再用 App 自己输出生成的词表」）。
    old_norm = {letters(x) for x in old}
    new_norm = {letters(x) for x in lines}
    d = os.path.dirname(OUT)
    if not os.path.isdir(d):
        os.makedirs(d)
    tmp = OUT + '.app166.tmp'
    with io.open(tmp, 'w', encoding='utf-8', newline='\n') as f:
        for p in lines:
            f.write(p + '\n')
    os.replace(tmp, OUT)
    raw = io.open(OUT, 'rb').read()
    doc = {
        'suite': 'APP-166 §1 reference-only phrase list',
        'rule': '中文连续12+汉字 / 英文连续6+词；按句切成片段，一行一条',
        'sources': per_src,
        'n_phrases': len(lines),
        'n_norm': len(new_norm),
        'n_old_app_output_phrases': len(old),
        'n_norm_added_vs_old': len(new_norm - old_norm),
        'n_norm_removed_vs_old': len(old_norm - new_norm),
        'out_path': OUT,
        'out_bytes': len(raw),
        'out_sha256': hashlib.sha256(raw).hexdigest(),
        'note': '词表只来自 reviewer 指定的参考转写/译文源；无 App 自己输出。'
                'hy_bench 目录本机为空，无可用 SPE 参考译文。',
    }
    with io.open(RES, 'w', encoding='utf-8', newline='\n') as f:
        f.write(json.dumps(doc, ensure_ascii=False, indent=2))
    print(json.dumps(doc, ensure_ascii=False, indent=2))


if __name__ == '__main__':
    main()
