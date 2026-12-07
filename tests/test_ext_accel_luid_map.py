"""12-06 (G-115/G-116): ext/accel_usage.py attributes engines with the machine_lock v3.2 LUID map.

Script-style test (python tests/test_ext_accel_luid_map.py), exit 1 on any failure.
Counterexample (A, 12-06): a pure GPU.0 OpenVINO job loads the Panther Lake iGPU's own engtype "Neural"
engine to ~95 %; the old rule ("any neural engine => NPU") reported that as NPU and igpu_pct None.
"""
import os, sys
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
from ext import accel_usage as a

FAILS = []


def check(name, ok, detail=""):
    print(("  PASS " if ok else "  FAIL ") + name + ("" if ok else "  <- " + str(detail)))
    if not ok:
        FAILS.append(name)


IG, DG, NP = '0x00000000_0x000134d1', '0x00000000_0x00013a0f', '0x00000000_0x00014d37'
DX = {IG: 'igpu', DG: 'dgpu', '0x00000000_0x00013986': 'basic'}
TYPES = {IG: {'3d', 'copy', 'compute', 'neural', 'gsc', ''}, DG: {'3d', 'copy', 'ofa_0'}, NP: {'neural-3t'}}

check("Intel Graphics => igpu", a.classify_adapter("Intel(R) Graphics", 0x8086) == 'igpu')
check("Intel Arc => igpu", a.classify_adapter("Intel(R) Arc(TM) Graphics", 0x8086) == 'igpu')
check("NVIDIA => dgpu", a.classify_adapter("NVIDIA GeForce RTX 5050 Laptop GPU", 0x10DE) == 'dgpu')
check("Basic Render => basic", a.classify_adapter("Microsoft Basic Render Driver", 0x1414) == 'basic')
check("iGPU LUID with a Neural engine stays igpu", a.classify_luid(IG, TYPES[IG], DX) == 'igpu')
check("non-DXGI LUID with Neural-3T => npu", a.classify_luid(NP, TYPES[NP], DX) == 'npu')
check("dGPU => dgpu", a.classify_luid(DG, TYPES[DG], DX) == 'dgpu')
check("non-DXGI LUID without neural => unknown", a.classify_luid('0x0_0x1', {'3d'}, DX) is None)
check("upper-case PDH LUID matches", a.classify_luid(IG.upper().replace('0X', '0x'), TYPES[IG], DX) == 'igpu')

# pure iGPU job (counterexample): Neural engine of the iGPU at 94.9 %
eng = {(IG, '0', '13'): 94.9, (IG, '0', '0'): 3.0, (NP, '0', '0'): 0.0, (DG, '0', '0'): 10.0}
r = a._summarize(eng, TYPES, DX)
check("iGPU job => igpu 94.9, npu 0", r == {"igpu_pct": 94.9, "npu_pct": 0.0}, r)
# pure NPU job
eng = {(IG, '0', '0'): 7.1, (NP, '0', '0'): 92.9}
r = a._summarize(eng, TYPES, DX)
check("NPU job => npu 92.9, igpu 7.1", r == {"igpu_pct": 7.1, "npu_pct": 92.9}, r)
# no DXGI: heuristic, gsc first
r = a._summarize({(IG, '0', '13'): 50.0, (NP, '0', '0'): 20.0}, TYPES, {})
check("without DXGI the GSC adapter is still the iGPU", r == {"igpu_pct": 50.0, "npu_pct": 20.0}, r)
if os.name == 'nt':
    m = a._luid_map()
    check("DXGI enumeration on this machine finds an adapter", isinstance(m, dict) and len(m) >= 1, m)
print("== test_ext_accel_luid_map: %d failed ==" % len(FAILS))
sys.exit(1 if FAILS else 0)
