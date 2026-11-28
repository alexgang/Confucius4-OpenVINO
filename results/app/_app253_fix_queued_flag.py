# -*- coding: utf-8 -*-
"""§253：**更正 `app253_status_email_direct.json` 的 `queued` 标志**（首次检测漏判）。

🔴 漏判根因：直连 API 的响应是 **JSON 内嵌在 `content[0].text` 里** ⇒ 引号被
   转义成 `\"` ⇒ 朴素地找 `"queued":true` 找不到 ⇒ 被误判成 False。
   ⇒ 真实响应里 `data.queued` **就是 true**（phase2 原始输出可查）。
   本脚本按「转义还原后重算」更正，并**保留**原始响应片段作为审计线索。
"""
from __future__ import annotations

import io
import json
import os
import sys

REPO = r'C:\Users\Trekker-PTL\confucius4-openvino'
P = os.path.join(REPO, 'results', 'app', 'app253_status_email_direct.json')


def main() -> int:
    d = json.load(io.open(P, encoding='utf-8'))
    head = d.get('response_head', '')
    # 转义还原：\" -> " ，并去掉所有空白
    norm = head.replace('\\"', '"').replace(' ', '').replace('\n', '')
    found = ('"queued":true' in norm)
    d['queued'] = found
    d['queued_detect_note'] = (
        '响应 JSON 内嵌在 content[0].text 里 ⇒ 引号被转义成 \\" ⇒ '
        '朴素匹配漏判（首次误记 False）；本字段按转义还原后重算 ⇒ %s'
        % found)
    io.open(P, 'w', encoding='utf-8', newline='\n').write(
        json.dumps(d, ensure_ascii=False, indent=1))
    print('queued = %s' % found)
    print('bytes_sent = %s  sha256 = %s'
          % (d.get('bytes_sent'), d.get('sha256_body_sent', '')[:16]))
    return 0 if found else 1


if __name__ == '__main__':
    sys.exit(main())
