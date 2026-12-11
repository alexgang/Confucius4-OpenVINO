"""APP-186/187/191: create loopback-based listen2 directory (never overwrite old)."""
import datetime
import json
import os
import shutil

SRC = r'C:\Users\Trekker-PTL\confucius4-openvino\results\app\app191_listen\listen'
DST = r'C:\Users\Trekker-PTL\LiveCaption_MiniMVP_v1.2.2_r2_listen2'
os.makedirs(DST, exist_ok=True)

manifest = []
for name in ('seg1.wav', 'seg2.wav', 'seg3.wav'):
    s = os.path.join(SRC, name)
    d = os.path.join(DST, name)
    shutil.copy2(s, d)
    st = os.stat(d)
    manifest.append({
        'name': name,
        'bytes': st.st_size,
        'mtime': datetime.datetime.fromtimestamp(st.st_mtime).isoformat(timespec='seconds'),
    })

howto = "\n".join([
    'APP-186/187 + APP-191 section 1: loopback-captured listening clips',
    '===============================================================',
    'Source: r2 candidate package, isolated unpack, product CLI with 600 s audio',
    '  (test_audio/clip_10min_0_600.wav), WASAPI loopback 634.77 s,',
    '  cut at 0-25 s / 287.5-312.5 s / 575-600 s from the real capture.',
    'Evidence: results/app/app191_listen/app191_listen_loopback.json',
    '  capture.n_samples=30469120, duration_s=634.77, sr=48000, channels=2',
    '  clips[].start_s=0.0 / 287.5 / 575.0, actual_len_s=25.0',
    'WARNING: capture floor measured with continuous 440 Hz tone: 99.74 %',
    '  digital silence in 120.06 s (results/app/_app191_capture_floor.json).',
    '  Therefore the 30 % dub-ratio gate is NOT reliable on this capture;',
    '  seg1 measured 0.2517 < 0.30 is NOT a product FAIL verdict.',
    'WARNING: in-sentence silence / underflow accounting is not closed;',
    '  see results/app/_app191_underflow_verdict.json and _app191_gap_final.json.',
    '  r2 is HELD, not delivered to customer, pending reviewer ruling.',
    'Old directory LiveCaption_MiniMVP_v1.2.2_r2_listen is unchanged;',
    'this is a NEW directory, not an in-place overwrite.',
    '',
])
p = os.path.join(DST, 'HOWTO.txt')
with open(p, 'w', encoding='utf-8', newline='\n') as f:
    f.write(howto)
st = os.stat(p)
manifest.append({
    'name': 'HOWTO.txt',
    'bytes': st.st_size,
    'mtime': datetime.datetime.fromtimestamp(st.st_mtime).isoformat(timespec='seconds'),
})
m = {
    'generated_at': datetime.datetime.now().isoformat(timespec='seconds'),
    'dir': DST,
    'files': manifest,
}
with open(os.path.join(DST, 'manifest.json'), 'w', encoding='utf-8', newline='\n') as f:
    json.dump(m, f, ensure_ascii=False, indent=1)
    f.write('\n')
print(json.dumps(m, ensure_ascii=False, indent=1))
