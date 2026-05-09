"""
sound_engine.py — UAV target-tracking audio for the Heuristic Lab.

Extends the Version 2 engine with:
  • Per-heuristic hum pitch — each algorithm has its own engine "signature"
  • Per-weight tremolo depth — higher w = more frantic pulsing engine hum
  • Same ping ladder and fanfare/fail sounds as V2

Heuristic → hum base frequency mapping
  Manhattan   85 Hz  — the standard, solid tone
  Euclidean   92 Hz  — slightly brighter, geometrically cleaner
  Chebyshev   78 Hz  — a touch lower, diagonal feel
  Octile      97 Hz  — highest, diagonal + precise
  Zero (UCS)  68 Hz  — deepest/sluggish, no direction, like driving blind

Weight → tremolo
  w=1.0  no tremolo (steady, optimal)
  w=1.5  3 Hz, depth 0.10  (slightly impatient)
  w=2.0  6 Hz, depth 0.18  (noticeably aggressive)
  w=3.0  12 Hz, depth 0.28 (frantic, willing to sacrifice optimality)
"""
import array
import math
import pygame

pygame.mixer.pre_init(44100, -16, 2, 512)

_RATE  = 44100
_DEPTH = 32767


def _blank(n): return array.array('h', [0] * n * 2)

def _put(buf, i, val):
    v = max(-_DEPTH, min(_DEPTH, int(val)))
    buf[i*2] = v; buf[i*2+1] = v

def _env(i, n, atk=0.006, rel=0.04):
    a, r = int(atk*_RATE), int(rel*_RATE)
    if a and i < a: return i/a
    if r and i >= n-r: return (n-i)/r
    return 1.0


def _make_ping(freq, dur=0.065, vol=0.55):
    n = int(dur * _RATE)
    b = _blank(n)
    for i in range(n):
        v = math.sin(2*math.pi*freq*i/_RATE)
        _put(b, i, v * _env(i,n,0.003,0.025) * vol * _DEPTH)
    return pygame.mixer.Sound(buffer=b)


def _make_hum(base=85, dur=1.0, vol=0.20,
              tremolo_hz=0.0, tremolo_depth=0.0):
    """Loopable UAV engine drone. tremolo adds weight-based pulsing."""
    n = int(dur * _RATE)
    b = _blank(n)
    partials = [(1.0,1.00),(2.0,0.42),(3.0,0.22),(4.0,0.10),(0.5,0.16)]
    norm = sum(a for _,a in partials)
    for i in range(n):
        t = i/_RATE
        v = sum(a*math.sin(2*math.pi*base*h*t) for h,a in partials)/norm
        v *= 1.0 + 0.06*math.sin(2*math.pi*1.1*t)
        if tremolo_hz:
            v *= 1.0 + tremolo_depth*math.sin(2*math.pi*tremolo_hz*t)
        _put(b, i, v * vol * _DEPTH)
    return pygame.mixer.Sound(buffer=b)


def _make_fanfare():
    notes = [(523,0.08),(659,0.08),(784,0.08),(1047,0.38)]
    total = sum(int(d*_RATE) for _,d in notes)
    b = _blank(total); off = 0
    for freq,dur in notes:
        n = int(dur*_RATE)
        for i in range(n):
            v = math.sin(2*math.pi*freq*i/_RATE)
            _put(b, off+i, v*_env(i,n,0.005,0.06)*0.65*_DEPTH)
        off += n
    return pygame.mixer.Sound(buffer=b)


def _make_fail():
    notes = [(330,0.13),(294,0.13),(220,0.28)]
    total = sum(int(d*_RATE) for _,d in notes)
    b = _blank(total); off = 0
    for freq,dur in notes:
        n = int(dur*_RATE)
        for i in range(n):
            t = i/_RATE
            v = 1.0 if math.sin(2*math.pi*freq*t) >= 0 else -1.0
            _put(b, off+i, v*_env(i,n,0.004,0.07)*0.40*_DEPTH)
        off += n
    return pygame.mixer.Sound(buffer=b)


_PING_FREQS = [260, 360, 490, 650, 860, 1100, 1400, 1720]

# Heuristic → (base_hz, vol_boost)
_HUM_PROFILES = {
    "Manhattan":  (85,  0.00),
    "Euclidean":  (92,  0.02),
    "Chebyshev":  (78, -0.02),
    "Octile":     (97,  0.03),
    "Zero (UCS)": (68, -0.03),
}

# Weight → (tremolo_hz, tremolo_depth)
_WEIGHT_TREMOLO = {
    1.0: (0.0,  0.00),
    1.5: (3.0,  0.10),
    2.0: (6.0,  0.18),
    3.0: (12.0, 0.28),
}


class SoundEngine:
    """
    UAV tracking audio for Heuristic Lab.

    engine.start(max_dist, heuristic_name, weight)
    engine.update(min_frontier_dist, ms)
    engine.play_found() / engine.play_not_found()
    engine.stop()
    engine.toggle_mute() -> bool
    """

    def __init__(self):
        self._pings   = [_make_ping(f) for f in _PING_FREQS]
        self._fanfare = _make_fanfare()
        self._fail    = _make_fail()

        # Pre-generate one hum per heuristic × weight combination
        self._hums: dict = {}
        for h_name, (base, vboost) in _HUM_PROFILES.items():
            for w, (t_hz, t_depth) in _WEIGHT_TREMOLO.items():
                self._hums[(h_name, w)] = _make_hum(
                    base=base, vol=0.20+vboost,
                    tremolo_hz=t_hz, tremolo_depth=t_depth
                )

        self._hum_ch       = None
        self._active       = False
        self._muted        = False
        self._last_ping_ms = 0
        self._interval_ms  = 2000
        self._max_dist     = 1

    def start(self, max_dist: float,
              heuristic: str = "Manhattan", weight: float = 1.0):
        if self._hum_ch:
            self._hum_ch.stop()
        key = (heuristic, weight)
        hum = self._hums.get(key, self._hums[("Manhattan", 1.0)])
        self._max_dist     = max(1, max_dist)
        self._active       = True
        self._last_ping_ms = pygame.time.get_ticks()
        self._interval_ms  = 1800
        self._hum_ch = hum.play(-1)
        if self._muted:
            self._hum_ch.set_volume(0)

    def update(self, min_dist: float, ms: int):
        if not self._active or self._muted:
            return
        ratio = max(0.0, min(1.0, min_dist / self._max_dist))
        self._interval_ms = int(65 + 1735 * ratio ** 1.5)
        if ms - self._last_ping_ms >= self._interval_ms:
            idx = min(len(_PING_FREQS)-1, int((1.0-ratio)*len(_PING_FREQS)))
            self._pings[idx].play()
            self._last_ping_ms = ms

    def play_found(self):
        self._active = False
        if self._hum_ch:
            self._hum_ch.fadeout(700)
        if not self._muted:
            self._fanfare.play()

    def play_not_found(self):
        self._active = False
        if self._hum_ch:
            self._hum_ch.fadeout(350)
        if not self._muted:
            self._fail.play()

    def stop(self):
        self._active = False
        if self._hum_ch:
            self._hum_ch.stop()
            self._hum_ch = None

    def toggle_mute(self) -> bool:
        self._muted = not self._muted
        if self._hum_ch:
            self._hum_ch.set_volume(0 if self._muted else 1)
        return self._muted
