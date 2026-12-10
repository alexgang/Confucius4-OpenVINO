# -*- coding: utf-8 -*-
r"""APP-179 第 4 步：EXT 那一轮实跑（v2：收发分离，避免单线程死锁）。

v1 缺陷：客户端**单线程**只发不收 ⇒ 服务端下发 TTS 时 socket 缓冲满 ⇒
双方互等 ⇒ `sendall` 超时。
v2：**后台线程持续收**，主线程持续发。

判据（APP-179）：
- EXT 那一轮日志里要能看到**流式/熔断状态切换**，以及 **seed 等待**
  （seed 等待的证据行 = EXT 的 `[spk] 段 … 标签=…` 行里的 label_wait_plan）。
"""
import base64
import hashlib
import json
import os
import re
import socket
import struct
import subprocess
import sys
import threading
import time
import wave

# APP-183 one: parameterised (r2 uses the dir extracted from the r2 zip)
import argparse as _ap
_apz = _ap.ArgumentParser()
_apz.add_argument('--pkg', required=True, help='extracted package root')
_apz.add_argument('--wav', required=True)
_apz.add_argument('--out', required=True)
_apz.add_argument('--port', type=int, default=8765)
_apz.add_argument('--max-sec', type=float, default=120.0)
_a = _apz.parse_args()

PKG = os.path.abspath(_a.pkg)
PY = os.path.join(PKG, 'python', 'python.exe')
WAV = _a.wav
OUT = os.path.abspath(_a.out)
PORT = _a.port
MAX_SEC = _a.max_sec
FRAME_MS = 100

os.makedirs(OUT, exist_ok=True)


def log(m):
    print('[ext-run] %s' % m, flush=True)


class WS:
    def __init__(self, host, port, path, origin, timeout=600.0):
        self.sock = socket.create_connection((host, port), timeout=timeout)
        self.sock.settimeout(timeout)
        key = base64.b64encode(os.urandom(16)).decode()
        req = (
            'GET %s HTTP/1.1\r\nHost: %s:%d\r\nUpgrade: websocket\r\n'
            'Connection: Upgrade\r\nSec-WebSocket-Key: %s\r\n'
            'Sec-WebSocket-Version: 13\r\nOrigin: %s\r\n\r\n'
            % (path, host, port, key, origin))
        self.sock.sendall(req.encode('utf-8'))
        buf = b''
        while b'\r\n\r\n' not in buf:
            chunk = self.sock.recv(4096)
            if not chunk:
                raise RuntimeError('handshake closed')
            buf += chunk
        head, _, rest = buf.partition(b'\r\n\r\n')
        self.status = head.split(b'\r\n')[0].decode('latin-1')
        if '101' not in self.status:
            raise RuntimeError('handshake failed: %s' % self.status)
        accept = base64.b64encode(hashlib.sha1(
            (key + '258EAFA5-E914-47DA-95CA-C5AB0DC85B11').encode()).digest()).decode()
        if accept.lower() not in head.decode('latin-1').lower():
            raise RuntimeError('bad Sec-WebSocket-Accept')
        self.buf = rest
        self.rx = []
        self.rx_err = None
        self.stop = threading.Event()
        self._th = threading.Thread(target=self._reader, daemon=True)
        self._th.start()

    def _reader(self):
        try:
            while not self.stop.is_set():
                try:
                    msg = self.recv_text()
                except socket.timeout:
                    continue
                except Exception as e:
                    self.rx_err = repr(e)
                    return
                self.rx.append(msg)
        except Exception as e:
            self.rx_err = repr(e)

    def send_text(self, s):
        payload = s.encode('utf-8')
        n = len(payload)
        hdr = bytearray([0x81])
        if n < 126:
            hdr.append(0x80 | n)
        elif n < 65536:
            hdr.append(0x80 | 126)
            hdr += struct.pack('>H', n)
        else:
            hdr.append(0x80 | 127)
            hdr += struct.pack('>Q', n)
        mask = os.urandom(4)
        hdr += mask
        masked = bytes(b ^ mask[i % 4] for i, b in enumerate(payload))
        self.sock.sendall(bytes(hdr) + masked)

    def _read(self, n):
        while len(self.buf) < n:
            chunk = self.sock.recv(65536)
            if not chunk:
                raise RuntimeError('closed')
            self.buf += chunk
        out, self.buf = self.buf[:n], self.buf[n:]
        return out

    def recv_text(self):
        while True:
            b0, b1 = self._read(2)
            opcode = b0 & 0x0F
            ln = b1 & 0x7F
            if ln == 126:
                ln = struct.unpack('>H', self._read(2))[0]
            elif ln == 127:
                ln = struct.unpack('>Q', self._read(8))[0]
            data = self._read(ln) if ln else b''
            if opcode == 0x8:
                raise RuntimeError('server closed')
            if opcode in (0x1, 0x2):
                return data.decode('utf-8', 'replace')
            if opcode == 0x9:
                self.sock.sendall(bytes([0x8A, 0x80]) + os.urandom(4))

    def close(self):
        self.stop.set()
        try:
            self.sock.close()
        except Exception:
            pass


def main():
    sys.path.insert(0, PKG)
    os.chdir(PKG)
    eid = os.environ.get('EXT_EXTENSION_ID')
    if not eid:
        try:
            sys.path.insert(0, os.path.join(PKG, 'ext'))
            from ext.bridge.extension_id import compute_extension_id
            eid = compute_extension_id()
        except Exception as e:
            eid = None
            log('插件 id 解析失败：%r' % (e,))
    origin = 'chrome-extension://%s' % (eid or 'unknown')
    log('extension_id = %r' % eid)

    env = dict(os.environ)
    env['EXT_STREAM_LABEL_WAIT_SEED_S'] = '1.0'
    bridge_log = os.path.join(OUT, 'bridge.log')
    lf = open(bridge_log, 'w', encoding='utf-8')
    cmd = [PY, '-m', 'ext.bridge', '--real', '--host', '127.0.0.1',
           '--port', str(PORT), '--target-lang', 'zh']
    log('启动 EXT：%s' % ' '.join(cmd))
    proc = subprocess.Popen(cmd, cwd=PKG, env=env, stdout=lf,
                            stderr=subprocess.STDOUT)
    tts_dir = os.path.join(OUT, 'tts_wav')
    os.makedirs(tts_dir, exist_ok=True)
    summary = {'pkg': PKG, 'cmd': cmd, 'origin': origin,
               'extension_id': eid, 'port': PORT, 'max_sec': MAX_SEC}

    try:
        ready = False
        for _ in range(240):
            if proc.poll() is not None:
                log('EXT 进程已退出 rc=%s' % proc.returncode)
                break
            try:
                s = socket.create_connection(('127.0.0.1', PORT), timeout=1.0)
                s.close()
                ready = True
                break
            except OSError:
                time.sleep(1)
        summary['server_ready'] = ready
        log('服务端就绪 = %s' % ready)
        if not ready:
            return 2

        ws = WS('127.0.0.1', PORT, '/', origin)
        log('WS 握手成功：%s' % ws.status)
        ws.send_text(json.dumps({
            'type': 'hello', 'role': 'probe', 'targetLang': 'Chinese',
            'delay_sec': 20.0, 'capture_mode': 'tabCapture',
        }, ensure_ascii=False))
        log('已发 hello')

        with wave.open(WAV, 'rb') as w:
            sr = w.getframerate()
            ch = w.getnchannels()
            raw = w.readframes(w.getnframes())
        summary['wav'] = {'sr': sr, 'ch': ch, 'frame_ms': FRAME_MS}
        frames_per = int(sr * FRAME_MS / 1000)
        idx = 0
        seq = 0
        sample_index = 0
        t0 = time.perf_counter()
        n_sent = 0
        while idx < len(raw) and (time.perf_counter() - t0) < MAX_SEC:
            chunk = raw[idx:idx + frames_per * ch * 2]
            idx += len(chunk)
            ws.send_text(json.dumps({
                'type': 'pcm', 'seq': seq, 'sample_index': sample_index,
                'pcm': base64.b64encode(chunk).decode('ascii'),
            }))
            seq += 1
            n_sent += 1
            sample_index += len(chunk) // (2 * ch)
            target = t0 + n_sent * FRAME_MS / 1000.0
            dt = target - time.perf_counter()
            if dt > 0:
                time.sleep(dt)
        log('已喂 %d 帧（%.1f s 音频）' % (n_sent, n_sent * FRAME_MS / 1000.0))

        # 收尾：等下行任务（后台线程已在收）
        t_recv = time.perf_counter()
        while time.perf_counter() - t_recv < 240.0:
            time.sleep(2.0)
            if ws.rx_err:
                log('接收线程结束：%s' % ws.rx_err)
                break
            # 连续 20 s 没有新消息 ⇒ 认为已稳定
            if len(ws.rx) and (time.perf_counter() - t_recv) > 60.0:
                break
        tasks = []
        for msg in ws.rx:
            try:
                d = json.loads(msg)
            except Exception:
                continue
            if d.get('type') == 'tts':
                pcm = d.get('pcm24k') or d.get('pcm') or ''
                try:
                    rawt = base64.b64decode(pcm)
                except Exception:
                    rawt = b''
                if rawt:
                    with open(os.path.join(tts_dir,
                                          'seg_%03d.pcm24k' % len(tasks)),
                              'wb') as f:
                        f.write(rawt)
                tasks.append({'id': d.get('id'), 'dur_s': d.get('dur_s'),
                              'speech_sec': d.get('speech_sec'),
                              'pcm_bytes': len(rawt)})
        summary['tasks'] = tasks
        summary['n_tasks'] = len(tasks)
        summary['frames_sent'] = n_sent
        summary['rx_messages'] = len(ws.rx)
        summary['rx_err'] = ws.rx_err
        log('收到 %d 个 TTS 段（下行消息 %d 条）' % (len(tasks), len(ws.rx)))
        ws.close()
    finally:
        try:
            proc.terminate()
            proc.wait(timeout=40)
        except Exception:
            try:
                proc.kill()
            except Exception:
                pass
        lf.close()

    txt = open(bridge_log, encoding='utf-8', errors='replace').read()
    lines = txt.splitlines()
    summary['bridge_log_bytes'] = len(txt.encode('utf-8'))
    summary['asr_stream_lines'] = [l.strip() for l in lines if '[asr-stream]' in l]
    summary['breaker_lines'] = [
        l.strip() for l in lines
        if any(k in l for k in ('熔断', 'NON_STREAMING', '回退整段', '回到流式',
                                'fuse', 'breaker', '积压', 'backpressure'))]
    summary['seed_lines'] = [
        l.strip() for l in lines
        if ('[spk]' in l and '标签' in l) or 'seed' in l.lower()
        or 'STREAM_LABEL_WAIT_SEED' in l]
    summary['segment_lines'] = [l.strip() for l in lines if 't_start=' in l]
    summary['n_segment_lines'] = len(summary['segment_lines'])
    summary['errors'] = [l.strip() for l in lines
                         if 'Traceback' in l][:20]

    p = os.path.join(OUT, 'ext_run_summary.json')
    with open(p, 'w', encoding='utf-8') as f:
        f.write(json.dumps(summary, ensure_ascii=False, indent=1))
    log('SAVED %s' % p)
    log('asr-stream %d；熔断/积压 %d；seed/标签 %d；段 %d；TTS 段 %d'
        % (len(summary['asr_stream_lines']), len(summary['breaker_lines']),
           len(summary['seed_lines']), summary['n_segment_lines'],
           len(tasks)))
    return 0


if __name__ == '__main__':
    sys.exit(main())
