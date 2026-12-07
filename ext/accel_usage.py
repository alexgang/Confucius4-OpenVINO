r"""iGPU / NPU utilization via PDH '\GPU Engine(*)\Utilization Percentage' (no psutil, no PowerShell).
Adapter = LUID. Per adapter utilization = max over engines of (sum over processes), like Task Manager.

12-06 (G-115/G-116): adapters are attributed with the same LUID map as shared\tools\machine_lock.py v3.2:
a read-only DXGI enumeration (ctypes) names every display adapter - Intel(R) Graphics / Arc => igpu
(INCLUDING its own engtype "Neural" engine: the Panther Lake iGPU has one, and the old rule "any neural
engine => NPU" counted the iGPU as the NPU and left igpu_pct None), NVIDIA => dgpu (ignored here),
Microsoft Basic Render => ignored. The NPU is not a DXGI adapter: a LUID absent from DXGI that carries an
engtype_Neural* engine => npu. Without DXGI the old engine-type heuristic is used, with "gsc" checked first."""
import ctypes as C
import ctypes.wintypes as W
import re
import threading
import time

_RX = re.compile(r'luid_(0x[0-9a-f]+_0x[0-9a-f]+)_phys_(\d+)_eng_(\d+)_engtype_(.*)$', re.I)


class _FMT(C.Structure):
    _fields_ = [('CStatus', W.DWORD), ('doubleValue', C.c_double)]


class _ITEM(C.Structure):
    _fields_ = [('szName', C.c_wchar_p), ('FmtValue', _FMT)]


_MAP = None


def _dxgi_adapters():
    """Read-only DXGI enumeration -> {luid(lower 0x%08x_0x%08x): kind}; {} if unavailable."""
    import ctypes.wintypes as wt

    class LUID(C.Structure):
        _fields_ = [('LowPart', wt.DWORD), ('HighPart', wt.LONG)]

    class DESC1(C.Structure):
        _fields_ = [('Description', wt.WCHAR * 128), ('VendorId', wt.UINT), ('DeviceId', wt.UINT),
                    ('SubSysId', wt.UINT), ('Revision', wt.UINT), ('DedicatedVideoMemory', C.c_size_t),
                    ('DedicatedSystemMemory', C.c_size_t), ('SharedSystemMemory', C.c_size_t),
                    ('AdapterLuid', LUID), ('Flags', wt.UINT)]

    def vt(obj, idx, restype, *argtypes):
        v = C.cast(obj, C.POINTER(C.POINTER(C.c_void_p))).contents
        return C.WINFUNCTYPE(restype, C.c_void_p, *argtypes)(v[idx])

    out = {}
    dxgi = C.WinDLL('dxgi.dll')
    iid = (C.c_ubyte * 16)(0x78, 0xAE, 0x0A, 0x77, 0x6F, 0xF2, 0xBA, 0x4D,
                           0xA8, 0x29, 0x25, 0x3C, 0x83, 0xD1, 0xB3, 0x87)  # IID_IDXGIFactory1
    fac = C.c_void_p()
    if dxgi.CreateDXGIFactory1(C.byref(iid), C.byref(fac)) != 0 or not fac:
        return out
    try:
        enum = vt(fac, 12, C.c_long, wt.UINT, C.POINTER(C.c_void_p))  # EnumAdapters1
        for i in range(32):
            ad = C.c_void_p()
            if enum(fac, i, C.byref(ad)) != 0:
                break
            d = DESC1()
            vt(ad, 10, C.c_long, C.POINTER(DESC1))(ad, C.byref(d))  # GetDesc1
            vt(ad, 2, wt.ULONG)(ad)  # Release
            luid = '0x%08x_0x%08x' % (d.AdapterLuid.HighPart & 0xFFFFFFFF, d.AdapterLuid.LowPart & 0xFFFFFFFF)
            out[luid] = classify_adapter(d.Description, d.VendorId)
    finally:
        vt(fac, 2, wt.ULONG)(fac)
    return out


def classify_adapter(name, vendor):
    """Same rule as machine_lock.py v3.2."""
    n = (name or '').lower()
    if vendor == 0x10DE or 'nvidia' in n:
        return 'dgpu'
    if vendor == 0x8086 and ('graphics' in n or 'arc' in n):
        return 'igpu'
    if vendor == 0x1414 or 'basic render' in n:
        return 'basic'
    return 'other'


def _luid_map():
    global _MAP
    if _MAP is None:
        try:
            _MAP = _dxgi_adapters()
        except Exception:
            _MAP = {}
    return _MAP


def classify_luid(luid, engtypes, dxgi_map):
    """luid -> 'igpu' | 'npu' | 'dgpu' | 'basic' | 'other' | None."""
    luid = luid.lower()
    ets = [t.lower() for t in engtypes]
    if dxgi_map:
        if luid in dxgi_map:
            return dxgi_map[luid]
        return 'npu' if any(t.startswith('neural') for t in ets) else None
    # no DXGI: engine-type heuristic, an adapter with a GSC engine is the Intel iGPU even if it has a Neural engine
    if 'gsc' in ets:
        return 'igpu'
    if any(t.startswith('neural') for t in ets) or (ets and all(t.startswith('compute') for t in ets)):
        return 'npu'
    return None


def _summarize(eng, types, dxgi_map):
    """eng {(luid, phys, eng): util summed over processes}, types {luid: set(engtype)} -> igpu/npu %."""
    per = {}
    for (luid, _p, _e), v in eng.items():
        per[luid] = max(per.get(luid, 0.0), v)
    npu = igpu = None
    for luid, ts in types.items():
        k = classify_luid(luid, ts, dxgi_map)
        if k == 'npu':
            npu = max(npu or 0.0, per.get(luid, 0.0))
        elif k == 'igpu':
            igpu = max(igpu or 0.0, per.get(luid, 0.0))
    r = lambda v: None if v is None else round(min(100.0, v), 1)
    return {"igpu_pct": r(igpu), "npu_pct": r(npu)}


class AccelUsage:
    def __init__(self, period=1.0):
        self.period = period
        self.latest = {"igpu_pct": None, "npu_pct": None}
        self._t = None

    def start(self):
        if self._t is None:
            self._t = threading.Thread(target=self._run, name="accel-usage", daemon=True)
            self._t.start()
        return self

    def _run(self):
        try:
            pdh = C.WinDLL('pdh')
            pdh.PdhOpenQueryW.argtypes = [C.c_wchar_p, C.c_size_t, C.POINTER(C.c_void_p)]
            pdh.PdhAddEnglishCounterW.argtypes = [C.c_void_p, C.c_wchar_p, C.c_size_t, C.POINTER(C.c_void_p)]
            pdh.PdhCollectQueryData.argtypes = [C.c_void_p]
            pdh.PdhGetFormattedCounterArrayW.argtypes = [C.c_void_p, W.DWORD, C.POINTER(W.DWORD),
                                                         C.POINTER(W.DWORD), C.c_void_p]
            q = C.c_void_p(); h = C.c_void_p()
            if pdh.PdhOpenQueryW(None, 0, C.byref(q)) != 0:
                return
            if pdh.PdhAddEnglishCounterW(q, r'\GPU Engine(*)\Utilization Percentage', 0, C.byref(h)) != 0:
                return
            pdh.PdhCollectQueryData(q)
            while True:
                time.sleep(self.period)
                try:
                    self.latest = self._sample(pdh, q, h)
                except Exception:
                    pass
        except Exception:
            return

    @staticmethod
    def _sample(pdh, q, h):
        pdh.PdhCollectQueryData(q)
        size = W.DWORD(0); cnt = W.DWORD(0)
        fmt = 0x00000200 | 0x00008000          # PDH_FMT_DOUBLE | PDH_FMT_NOCAP100
        pdh.PdhGetFormattedCounterArrayW(h, fmt, C.byref(size), C.byref(cnt), None)
        if size.value == 0:
            return {"igpu_pct": None, "npu_pct": None}
        buf = C.create_string_buffer(size.value)
        if pdh.PdhGetFormattedCounterArrayW(h, fmt, C.byref(size), C.byref(cnt), buf) != 0:
            return {"igpu_pct": None, "npu_pct": None}
        items = C.cast(buf, C.POINTER(_ITEM))
        eng = {}       # (luid, phys, eng) -> sum
        types = {}     # luid -> set(engtype)
        for i in range(cnt.value):
            it = items[i]
            m = _RX.search(it.szName or '')
            if not m or it.FmtValue.CStatus not in (0, 1):
                continue
            luid, phys, e, et = m.group(1), m.group(2), m.group(3), m.group(4).lower()
            types.setdefault(luid, set()).add(et)
            k = (luid, phys, e)
            eng[k] = eng.get(k, 0.0) + max(0.0, it.FmtValue.doubleValue)
        return _summarize(eng, types, _luid_map())


if __name__ == '__main__':
    a = AccelUsage(1.0).start()
    for _ in range(6):
        time.sleep(1.0); print(a.latest, flush=True)
