"""A north-up Moon at the render instant, flanked by four-day intervals."""

from datetime import datetime, timedelta, timezone
from math import cos, pi, radians, sin, sqrt, tau

J2000 = datetime(2000, 1, 1, 12, tzinfo=timezone.utc)


def phase(when):
    """Return lunar longitude relative to the Sun (0..2π) and lit fraction.

    Short solar and lunar series (Meeus, Astronomical Algorithms, ch. 25,
    47–48). The lunar anomaly matters more than the omitted small terms
    at this scale. No ephemeris download or fixed 29.53-day clock.
    """
    days = (when - J2000).total_seconds() / 86400
    d = radians(297.85019 + 12.19074912 * days)  # mean elongation
    m = radians(357.52911 + .98560028 * days)   # solar anomaly
    n = radians(134.96340 + 13.06499295 * days)  # lunar anomaly
    f = radians(93.27210 + 13.22935024 * days)   # argument of latitude
    correction = (
        6.289 * sin(n) + 1.274 * sin(2*d-n) + .658 * sin(2*d)
        + .214 * sin(2*n) - 2.100 * sin(m) - .114 * sin(2*f)
        + .059 * sin(2*d-2*n) + .057 * sin(2*d-m-n) + .053 * sin(2*d+n)
        + .046 * sin(2*d-m) - .041 * sin(m-n) - .035 * sin(d)
        - .030 * sin(m+n) - .020 * sin(2*m)
    )
    longitude = (d + radians(correction)) % tau
    latitude = radians(5.128*sin(f) + .280*sin(n+f) + .277*sin(n-f) + .173*sin(2*d-f))
    projection = cos(longitude) * cos(latitude)
    ratio = .00257  # mean Earth–Moon distance in astronomical units
    lit = (1 + (ratio - projection) / sqrt(1 + ratio**2 - 2*ratio*projection)) / 2
    return longitude, lit


def disc(when, offset):
    angle, lit = phase(when)
    # The first arc follows the limb. The second traces the projected
    # terminator, reversing at half phase. Waxing is lit on the right.
    side = int(angle < pi)
    inner = side if lit >= .5 else 1 - side
    width = abs(1 - 2 * lit) * 12
    outline = f'M0 -12 A12 12 0 0 {side} 0 12 A{width:.3f} 12 0 0 {inner} 0 -12Z'
    scale = (1.15, .93, .88, .80)[abs(offset)]
    opacity = (1, .90, .79, .68)[abs(offset)]
    return (
        f'<g transform="translate({127 + 38*offset} 27) scale({scale})" opacity="{opacity}">'
        f'<title>{when:%Y-%m-%d} · {lit:.0%} illuminated</title>'
        '<circle r="12" stroke="#454754" stroke-width=".64" fill="#20232c"/>'
        f'<path d="{outline}" fill="url(#silver)"/><use href="#porous" opacity=".6"/></g>'
    )


def moon_strip(when):
    moons = [disc(when + timedelta(days=4*i), i) for i in range(-3, 4)]
    return '\n'.join(moons) + '\n<circle cx="127" cy="48" r="1.55" fill="#bd96f6"/>'
