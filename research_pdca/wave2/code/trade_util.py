"""Retest step for events whose neckline is already broken at emission (detector A): same rule as events.life_cycle."""


def old_retest(e, b):
    if e.side == 0 or e.neck_a != e.neck_a:
        return e
    s, a, i0, nk = e.side, e.atr, e.t_broken, e.neck_a
    touched = False
    for i in range(i0 + 1, len(b)):
        if s * (b.c[i] - nk) < -0.5 * a:
            e.t_invalid = i
            return e
        if i <= i0 + 24:
            if abs((b.h[i] if s < 0 else b.l[i]) - nk) <= 0.2 * a:
                touched = True
        elif not touched:
            return e
        if touched and s * (b.c[i] - nk) > 0:
            e.t_retest = i
            e.state = "RETESTED"
            return e
    return e
