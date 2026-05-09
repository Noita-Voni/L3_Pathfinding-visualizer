"""
sound_engine.py — UAV target-tracking audio for the Search Visualizer.

All sounds are synthesised in pure Python/pygame — no audio files needed.

Audio design
────────────
  Hum      : Continuous UAV engine drone (low harmonics, loops forever)
  Ping     : Radar blip — rate and pitch rise as frontier closes on goal
  Fanfare  : Military "target acquired" ascending tones when path found
  Fail     : Descending square-wave buzz when no path exists

The ping interval maps distance → time:
  far (ratio≈1) → ~1.8 s between pings  (slow, low pitch)
  close (ratio≈0) → ~65 ms between pings (frantic, high pitch)
"""
import array
import math
import pygame

# Must run before pygame.init() — module-level so import order handles it.
pygame.mixer.pre_init(44100, -16, 2, 512)

_RATE  = 44100
_DEPTH = 32767   # max 16-bit amplitude


# ── low-level synthesis helpers ───────────────────────────────────────

def _blank(n_frames: int) -> array.array:
    return array.array('h', [0] * n_frames * 2)


def _put(buf: array.array, i: int, val: float):
    v = max(-_DEPTH, min(_DEPTH, int(val)))
    buf[i * 2]     = v
    buf[i * 2 + 1] = v


def _env(i: int, n: int, atk=0.006, rel=0.04) -> float:
    a = int(atk * _RATE)
    r = int(rel * _RATE)
    if a and i < a:
        return i / a
    if r and i >= n - r:
        return (n - i) / r
    return 1.0


# ── sound constructors ────────────────────────────────────────────────

def _make_ping(freq: float, dur=0.065, vol=0.55) -> pygame.mixer.Sound:
    n = int(dur * _RATE)
    b = _blank(n)
    for i in range(n):
        v = math.sin(2 * math.pi * freq * i / _RATE)
        _put(b, i, v * _env(i, n, 0.003, 0.025) * vol * _DEPTH)
    return pygame.mixer.Sound(buffer=b)


def _make_hum(base=85, dur=1.0, vol=0.20, tremolo_hz=0.0, tremolo_depth=0.0
              ) -> pygame.mixer.Sound:
    """Seamlessly loopable engine drone with optional tremolo."""
    n = int(dur * _RATE)
    b = _blank(n)
    # harmonic series: fund + 2nd + 3rd + 4th + sub
    partials = [(1.0, 1.00), (2.0, 0.42), (3.0, 0.22),
                (4.0, 0.10), (0.5, 0.16)]
    norm = sum(a for _, a in partials)
    for i in range(n):
        t = i / _RATE
        v = sum(a * math.sin(2 * math.pi * base * h * t)
                for h, a in partials) / norm
        # engine "breathing" LFO
        v *= 1.0 + 0.06 * math.sin(2 * math.pi * 1.1 * t)
        # optional weight-based tremolo
        if tremolo_hz:
            v *= 1.0 + tremolo_depth * math.sin(2 * math.pi * tremolo_hz * t)
        _put(b, i, v * vol * _DEPTH)
    return pygame.mixer.Sound(buffer=b)


def _make_fanfare() -> pygame.mixer.Sound:
    """C5 → E5 → G5 → C6 ascending lock-on."""
    notes = [(523, 0.08), (659, 0.08), (784, 0.08), (1047, 0.38)]
    total = sum(int(d * _RATE) for _, d in notes)
    b = _blank(total)
    off = 0
    for freq, dur in notes:
        n = int(dur * _RATE)
        for i in range(n):
            v = math.sin(2 * math.pi * freq * i / _RATE)
            _put(b, off + i, v * _env(i, n, 0.005, 0.06) * 0.65 * _DEPTH)
        off += n
    return pygame.mixer.Sound(buffer=b)


def _make_fail() -> pygame.mixer.Sound:
    """E4 → D4 → C4 descending buzzer."""
    notes = [(330, 0.13), (294, 0.13), (220, 0.28)]
    total = sum(int(d * _RATE) for _, d in notes)
    b = _blank(total)
    off = 0
    for freq, dur in notes:
        n = int(dur * _RATE)
        for i in range(n):
            t = i / _RATE
            # square wave for harsh buzzer feel
            v = 1.0 if math.sin(2 * math.pi * freq * t) >= 0 else -1.0
            _put(b, off + i, v * _env(i, n, 0.004, 0.07) * 0.40 * _DEPTH)
        off += n
    return pygame.mixer.Sound(buffer=b)


# ── ping ladder (low → high pitch as we approach goal) ───────────────
_PING_FREQS = [260, 360, 490, 650, 860, 1100, 1400, 1720]


class SoundEngine:
    """
    Drive UAV tracking audio based on frontier proximity to goal.

    Usage:
        engine = SoundEngine()          # after pygame.init()
        engine.start(max_dist)          # when algorithm begins
        engine.update(min_dist, ms)     # every frame during search
        engine.play_found()             # goal reached
        engine.play_not_found()         # search exhausted, no path
        engine.stop()                   # reset / board clear
        engine.toggle_mute() -> bool    # M key
    """

    def __init__(self):
        self._pings   = [_make_ping(f) for f in _PING_FREQS]
        self._hum     = _make_hum()
        self._fanfare = _make_fanfare()
        self._fail    = _make_fail()

        self._hum_ch       = None
        self._active       = False
        self._muted        = False
        self._last_ping_ms = 0
        self._interval_ms  = 2000
        self._max_dist     = 1

    # ── control ──────────────────────────────────────────────────────
    def start(self, max_dist: float):
        """Start the engine hum and arm the ping timer."""
        if self._hum_ch:
            self._hum_ch.stop()
        self._max_dist     = max(1, max_dist)
        self._active       = True
        self._last_ping_ms = pygame.time.get_ticks()
        self._interval_ms  = 1800
        self._hum_ch = self._hum.play(-1)   # loop until stopped
        if self._muted:
            self._hum_ch.set_volume(0)

    def update(self, min_dist: float, ms: int):
        """
        Call once per frame with the minimum manhattan distance
        from any frontier node to the goal.
        """
        if not self._active or self._muted:
            return
        ratio = max(0.0, min(1.0, min_dist / self._max_dist))
        # exponential speedup: 65 ms (at goal) → 1800 ms (at start)
        self._interval_ms = int(65 + 1735 * ratio ** 1.5)

        if ms - self._last_ping_ms >= self._interval_ms:
            # higher index = higher pitched ping = closer to goal
            idx = min(len(_PING_FREQS) - 1,
                      int((1.0 - ratio) * len(_PING_FREQS)))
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
