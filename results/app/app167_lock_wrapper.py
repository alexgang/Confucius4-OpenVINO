# -*- coding: utf-8 -*-
"""schtasks wrapper: run APP-167 measurement under the shared machine lock.

Writes its own PID immediately so the session lease can register it, and
performs all redirection inside Python (schtasks does not accept shell '>').
"""
import io
import os
import subprocess
import sys
import time

BASEDIR = r'C:\Users\Trekker-PTL\confucius4-openvino\results\app'
LOCK = r'C:\Users\Trekker-PTL\shared\tools\machine_lock.py'
JOB = os.path.join(BASEDIR, 'app167_runtime_measure.py')
PIDF = os.path.join(BASEDIR, 'app167_lock_job.pid')
RCF = os.path.join(BASEDIR, 'app167_lock_job.rc')
OUT = os.path.join(BASEDIR, 'app167_lock_job.stdout')
ERR = os.path.join(BASEDIR, 'app167_lock_job.stderr')

with io.open(PIDF, 'w', encoding='ascii', newline='\n') as f:
    f.write(str(os.getpid()) + '\n')

cmd = [sys.executable, LOCK, 'run', '--module', 'app',
       '--note', 'APP-167 runtime CLI bridge cold cache ABBA',
       '--wait-min', '90', '--timeout-min', '240',
       '--', sys.executable, JOB]
env = dict(os.environ)
env['APP167_MODE'] = 'bridge_compile'
with io.open(OUT, 'wb') as fo, io.open(ERR, 'wb') as fe:
    p = subprocess.Popen(cmd, stdout=fo, stderr=fe, env=env)
    rc = p.wait()
with io.open(RCF, 'w', encoding='ascii', newline='\n') as f:
    f.write(str(rc) + '\n')
