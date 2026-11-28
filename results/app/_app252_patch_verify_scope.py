"""APP-158 §252：把复核脚本的判据作用域对齐到**逐行 + 词边界**（与脱敏算法同口径），
同时把「整篇拼接」的命中**另计**（不隐藏、只标明它属 §249/§250 口径外）。"""
import io

p = r'C:\Users\Trekker-PTL\confucius4-openvino\results\app\app158_rewrite_verify.py'
s = io.open(p, encoding='utf-8').read()

old = """    fuzzy_trig = {}
    for k, v in idx.items():
        ws = re.findall(r'\\w+', k.lower())
        if len(ws) < 3:
            continue
        trig = max(ws, key=len)
        if len(trig) < 5:
            continue
        pat = re.compile(r'\\W{0,4}'.join(re.escape(w) for w in ws), re.I)
        fuzzy_trig.setdefault(trig, []).append((v, pat))"""
new = """    #    🔴 加**词边界**（`(?<!\\w)` / `(?!\\w)`）⇒ 不再把「更长词的前缀」误当命中
    #       （实测 idx=183 那类 1 字符词会撞进 4 字符词里 ⇒ 假阳性）。
    #    🔴 作用域与脱敏算法一致＝**逐行**（§249/§250 口径）；
    #       「整篇拼接」的命中**另计**（跨行/跨 JSON 值拼接 ⇒ 该口径外）。
    fuzzy_trig = {}
    for k, v in idx.items():
        ws = re.findall(r'\\w+', k.lower())
        if len(ws) < 3:
            continue
        trig = max(ws, key=len)
        if len(trig) < 5:
            continue
        pat = re.compile(r'(?<!\\w)' + r'\\W{0,4}'.join(re.escape(w) for w in ws)
                         + r'(?!\\w)', re.I)
        fuzzy_trig.setdefault(trig, []).append((v, pat))"""
assert old in s, 'fuzzy block not found'
s = s.replace(old, new, 1)

old2 = """            nt = norm(text)
            sha = a[0].decode()
            # 口径 A（与脱敏算法同口径）：无标点形态 vs 无标点形态
            lt = ''.join(ch.lower() for ch in text if ch.isalnum() or ch == '_')
            hit_letters = False
            for lk in sents_letters:
                if lk in lt:
                    hits.append(sha)
                    hit_letters = True
                    break
            if not hit_letters and nt:
                # 口径 B（归一化并集，留作对照）
                for s in sents_union:
                    if s in nt:
                        hits_raw.append(sha)
                        break
                else:
                    # 口径 C（旧口径，留作对照）
                    for s in sents_raw:
                        if s in nt:
                            hits_raw.append(sha)
                            break
            # 口径 C（🔴 独立判据，原文上的词序模糊匹配，不用任何归一化）
            low = text.lower()
            for trig, lst in fuzzy_trig.items():
                if trig in low:
                    for v, pat in lst:
                        if pat.search(text):
                            hits_fuzzy.append((sha, v))
                            break"""
new2 = """            nt = norm(text)
            sha = a[0].decode()
            # ── 口径 A（与脱敏算法同口径）：**逐行**、无标点形态、**带词边界** ──
            hit_letters = False
            hit_fuzzy = False
            for line in text.splitlines():
                lt = ''.join(ch.lower() for ch in line if ch.isalnum() or ch == '_')
                if len(lt) < 10:
                    continue
                if not hit_letters:
                    for lk in sents_letters:
                        if lk in lt:
                            hit_letters = True
                            break
                if not hit_fuzzy:
                    low = line.lower()
                    for trig, lst in fuzzy_trig.items():
                        if trig in low:
                            for v, pat in lst:
                                if pat.search(line):
                                    hit_fuzzy = True
                                    break
                            if hit_fuzzy:
                                break
            if hit_letters:
                hits.append(sha)
            if hit_fuzzy:
                hits_fuzzy.append((sha, 0))
            # ── 口径 B（**整篇拼接**，§249/§250 口径外：跨行/跨 JSON 值）──
            if not hit_letters and nt:
                for s in sents_union:
                    if s in nt:
                        hits_raw.append(sha)
                        break
            # ── 口径 C（**整篇**独立模糊匹配：跨行拼接的量，供 reviewer 判断）──
            if not hit_fuzzy:
                low = text.lower()
                for trig, lst in fuzzy_trig.items():
                    if trig in low:
                        for v, pat in lst:
                            if pat.search(text):
                                hits_fuzzy_whole.append((sha, v))
                                break
                        break"""
assert old2 in s, 'scan block not found'
s = s.replace(old2, new2, 1)

s = s.replace("    hits_fuzzy = []\n", "    hits_fuzzy = []\n    hits_fuzzy_whole = []\n", 1)

old3 = """    ev['n_residual_blobs'] = len(hits)
    ev['n_residual_blobs_norm_union'] = len(hits_raw)
    ev['n_residual_blobs_fuzzy'] = len(hits_fuzzy)
    ev['fuzzy_sentence_idx'] = sorted({v for _, v in hits_fuzzy})
    ev['scan_elapsed_s'] = round(time.time() - t0, 1)
    print('① 扫 %d 个对象（二进制 %d）⇒ 无标点口径残留 %d / 归一化并集口径 %d / '
          '🔴独立模糊口径 %d，%.0f s'
          % (n_read, n_binary, len(hits), len(hits_raw), len(hits_fuzzy),
             time.time() - t0), flush=True)"""
new3 = """    ev['n_residual_blobs'] = len(hits)
    ev['n_residual_blobs_norm_union_whole'] = len(hits_raw)
    ev['n_residual_blobs_fuzzy'] = len(hits_fuzzy)
    ev['n_residual_blobs_fuzzy_whole'] = len(hits_fuzzy_whole)
    ev['scan_elapsed_s'] = round(time.time() - t0, 1)
    print('① 扫 %d 个对象（二进制 %d）⇒ 逐行无标点口径残留 %d / 逐行🔴独立模糊口径 %d / '
          '（整篇拼接口径：归一化 %d、模糊 %d —— 属 §249/§250 口径外）'
          '，%.0f s'
          % (n_read, n_binary, len(hits), len(hits_fuzzy), len(hits_raw),
             len(hits_fuzzy_whole), time.time() - t0), flush=True)"""
assert old3 in s, 'stats block not found'
s = s.replace(old3, new3, 1)

old4 = """    ev['residual_paths_fuzzy'] = sorted({path_of.get(h, '(unknown)')
                                         for h, _ in hits_fuzzy})"""
new4 = """    ev['residual_paths_fuzzy'] = sorted({path_of.get(h, '(unknown)')
                                         for h, _ in hits_fuzzy})
    ev['residual_paths_fuzzy_whole'] = sorted({path_of.get(h, '(unknown)')
                                                for h, _ in hits_fuzzy_whole})"""
assert old4 in s, 'paths block not found'
s = s.replace(old4, new4, 1)

io.open(p, 'w', encoding='utf-8', newline='\n').write(s)
print('verify updated (per-line scope + word boundary)')
