"""APP-158 §1: v1.2.1 README 的滞后数字改成**区间**（以较慢的那次实测为上限）。

reviewer 原文（APP-158 §1）：
  - README 现在写的是 app154 那次（快）；同一包 app156 重跑更慢 ⇒ **给客户的说明不能只写较快的那次**。
  - 关背景音：中位约 3–41 s，最大约 1–3.5 分钟；
  - 开背景音：中位约 12–74 s，最大约 1.5–5 分钟；
  - 开背景音 + 克隆：中位约 4 分钟，最大约 9.5 分钟，媒体结束后约 7 分钟播完。
  - 加一句：同一台机器上，其他程序占用 GPU/NPU 时滞后会明显变大；讲话中的停顿能让配音追上；
    讲话密集时建议不开克隆。
  - 措辞用客户能看懂的话，不写内部编号、不写开发机路径。

数据来源（两个来源都在 STATUS 里给原始字段）：
  - app154（快）：results/app/app154_three_arms.json
      bgkeep_off       dub_late_p50=3.221    dub_late_max=51.045
      bgkeep_on        dub_late_p50=11.516   dub_late_max=88.06
      bgkeep_on_clone  dub_late_p50=254.669  dub_late_max=566.306
  - app156（慢）：results/app/app156_three_arms.json
      bgkeep_off       dub_late_p50=41.125   dub_late_max=196.528
      bgkeep_on        dub_late_p50=74.111   dub_late_max=286.59
      bgkeep_on_clone  dub_late_p50=106.707  dub_late_max=387.545

纪律（与 app157_readme_patch.py 同款）：
  - **精确字符串替换 + 唯一命中断言**（不是正则、不是模糊匹配）；
  - 写前备份；临时文件 → `os.replace` 原子落盘；
  - 写后**另起**断言逐字节复核（LF 行尾不变、长度、命中数、旧数字必须消失）。
  - 只改客户包 `LiveCaption_MiniMVP_v1.2.1` 里的 README_zh.md / README_en.md
    （APP-158 §1 明确要求改完用**同名**重打 zip，因为 v1.2.1 还没发给客户）。
"""
import io
import os
import shutil
import sys
from pathlib import Path

ROOT = Path(r'C:\Users\Trekker-PTL\LiveCaption_MiniMVP_v1.2.1')
BAK = Path(r'C:\Users\Trekker-PTL\confucius4-openvino\results\app\app158_removed_bak')
TAG = 'app158_lagrange'

ZH_OLD = """- 讲话密集、持续不停顿时，配音会逐渐落后。**v1.2.1 在本机（Core Ultra 7 356H，TTS=NPU 默认档）
  的 10 分钟连续讲话实测**：滞后中位数 3 s（关背景音）／12 s（开背景音）／约 4 分钟（开背景音＋克隆），
  最坏 51 s／88 s／约 9.5 分钟；开克隆时媒体结束后还要约 7 分钟才把积压播完。
  克隆音色在 NPU 上合成较慢，讲话密集场景建议不开克隆（克隆默认关闭）；
  讲话中的停顿能让配音追上；想更跟得上，可关掉「保留背景音」。"""

ZH_NEW = """- 讲话密集、持续不停顿时，配音会逐渐落后。**v1.2.1 在参考机型（Core Ultra 7 356H，默认 TTS = NPU）
  的 10 分钟连续讲话实测**：滞后中位数约 3–41 s（关背景音）／约 12–74 s（开背景音）／约 1.8–4.3 分钟（开背景音＋克隆），
  最坏约 1–3.5 分钟（关背景音）／约 1.5–5 分钟（开背景音）／约 6.5–9.5 分钟（开背景音＋克隆）；
  开克隆时媒体结束后还要约 7 分钟才把积压播完。
  克隆音色在 NPU 上合成较慢，讲话密集场景建议不开克隆（克隆默认关闭）。
  同一台机器上，其他程序占用 GPU/NPU 时，滞后会明显变大；
  讲话中的停顿能让配音追上；想更跟得上，可关掉「保留背景音」。"""

EN_OLD = """- **Dubbing falls behind during dense, continuous speech.** Measured in v1.2.1 on the same
  reference machine (default TTS = NPU), 10 minutes of non-stop speech: median lag 3 s
  (background off) / 12 s (background on) / ~4 min (background on + cloned voice), worst case
  51 s / 88 s / ~9.5 min. With cloning on, playback continues for about 7 minutes after the
  media ends to drain the backlog. Cloned voices synthesize slowly on NPU, so keep cloning
  off (off by default) for dense speech. Pauses let the dubbing catch up; turning background
  keeping off also helps."""

EN_NEW = """- **Dubbing falls behind during dense, continuous speech.** Measured in v1.2.1 on the same
  reference machine (default TTS = NPU), 10 minutes of non-stop speech: median lag about
  3–41 s (background off) / about 12–74 s (background on) / about 4 min (background on + cloned voice),
  worst case about 1–3.5 min (background off) / about 1.5–5 min (background on) / about 9.5 min
  (background on + cloned voice). With cloning on, playback continues for about 7 minutes after
  the media ends to drain the backlog. Cloned voices synthesize slowly on NPU, so keep cloning
  off (off by default) for dense speech. On the same machine, lag gets noticeably worse when other
  programs are using the GPU/NPU; pauses in speech let the dubbing catch up; turning background
  keeping off also helps."""

# 写后必须**消失**的旧数字（只写一次的那次实测值）
MUST_GO_ZH = ['滞后中位数 3 s（关背景音）／12 s（开背景音）',
              '最坏 51 s／88 s／约 9.5 分钟']
MUST_GO_EN = ['median lag 3 s\n', '51 s / 88 s / ~9.5 min']
MUST_STAY_ZH = ['约 3–41 s', '约 12–74 s', '约 1–3.5 分钟', '约 1.5–5 分钟',
                '约 9.5 分钟', '其他程序占用 GPU/NPU 时，滞后会明显变大',
                '讲话中的停顿能让配音追上']
MUST_STAY_EN = ['about\n  3–41 s', 'about 12–74 s', 'about 1–3.5 min',
                'about 1.5–5 min', 'about 9.5 min',
                'lag gets noticeably worse when other',
                'pauses in speech let the dubbing catch up']
# 全文不许出现的内部标记（客户可见文件）
FORBIDDEN = ['APP-1', 'Trekker-PTL', 'confucius', 'app154', 'app156']


def main():
    BAK.mkdir(parents=True, exist_ok=True)
    report = []
    ok = True
    for name, old, new, must_go, must_stay in (
            ('README_zh.md', ZH_OLD, ZH_NEW, MUST_GO_ZH, MUST_STAY_ZH),
            ('README_en.md', EN_OLD, EN_NEW, MUST_GO_EN, MUST_STAY_EN)):
        p = ROOT / name
        raw = p.read_bytes()
        assert b'\r\n' not in raw, '%s 不是纯 LF' % name
        text = raw.decode('utf-8')
        n_hit = text.count(old)
        n_new = text.count(new)
        if n_hit == 0 and n_new == 1:
            # ── 幂等：已打过（上一轮中断在两个文件之间）⇒ 只复核，不重写 ──
            for s in must_go:
                assert s not in text, '%s: 旧数字未消失 %r' % (name, s)
            for s in must_stay:
                assert s in text, '%s: 新数字/新句子缺失 %r' % (name, s)
            low2 = text.lower()
            for s in FORBIDDEN:
                assert s.lower() not in low2, '%s: 客户文件出现内部标记 %r' % (name, s)
            assert raw.count(b'\r\n') == 0, '%s: 行尾被改' % name
            print('[SKIP-已应用] %s（%d bytes，新块唯一命中，旧块清零，行尾 LF）'
                  % (name, len(raw)))
            report.append({'file': name, 'bytes_before': len(raw), 'bytes_after': len(raw),
                           'backup': str(BAK / (name + '.bak_' + TAG)),
                           'state': 'already_applied', 'ok': True})
            continue
        if n_hit != 1:
            print('[FAIL] %s: 旧块命中 %d 次（必须为 1），新块命中 %d 次'
                  % (name, n_hit, n_new))
            ok = False
            continue
        out_text = text.replace(old, new)
        out_bytes = out_text.encode('utf-8')

        # ── 写前在内存跑真不变量 ──
        assert out_bytes.count(b'\r\n') == 0, '%s: 新文含 CRLF' % name
        for s in must_go:
            assert s not in out_text, '%s: 旧数字未消失 %r' % (name, s)
        for s in must_stay:
            assert s in out_text, '%s: 新数字/新句子缺失 %r' % (name, s)
        low = out_text.lower()
        for s in FORBIDDEN:
            assert s.lower() not in low, '%s: 客户文件出现内部标记 %r' % (name, s)
        # 还原式反推：把 new 换回 old 必须逐字等于原文
        assert out_text.replace(new, old) == text, '%s: 还原式复核不等' % name

        bak = BAK / (name + '.bak_' + TAG)
        if not bak.exists():
            shutil.copy2(p, bak)
        tmp = p.with_name(p.name + '.tmp_' + TAG)
        tmp.write_bytes(out_bytes)
        os.replace(tmp, p)

        # ── 写后另起断言复核 ──
        check = p.read_bytes()
        assert check == out_bytes, '%s: 写后逐字节不一致' % name
        ct = check.decode('utf-8')
        assert ct.count(new) == 1, '%s: 写后新块命中数 != 1' % name
        assert ct.count(old) == 0, '%s: 写后旧块仍在' % name
        assert check.count(b'\r\n') == 0, '%s: 写后行尾被改' % name
        assert not list(ROOT.glob(name + '.tmp_*')), '%s: 残留临时文件' % name
        report.append({'file': name, 'bytes_before': len(raw), 'bytes_after': len(check),
                       'backup': str(bak), 'ok': True})
        print('[OK] %s %d -> %d bytes（新块唯一命中，旧块清零，行尾仍为 LF）'
              % (name, len(raw), len(check)))
    print('\n结果：%s' % ('PASS' if ok else 'FAIL'))
    return 0 if ok else 1


if __name__ == '__main__':
    sys.exit(main())
