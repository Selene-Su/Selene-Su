"""Keep the original run, star trails, and the two quiet pauses on one clock."""

from base64 import b64encode
from csv import DictReader
from pathlib import Path

SOURCE = Path(__file__).parent
FPS = 25
LAP = 400
# After the right turn, groom twice. At the next left turn, bow and stretch.
# The other two turns use the unmodified poses. Each insert freezes the route.
HOLDS = {202: 56, LAP + 4: 44}
FRAMES = 2 * LAP + sum(HOLDS.values())


def stamp(frame):
    return f'{100 * frame / FRAMES:.5f}'.rstrip('0').rstrip('.') + '%'


def pct(seconds):
    """Map one 16-second lighting cue onto both passes, including rest time."""
    stops = []
    for start in (0, LAP):
        step = start + seconds * FPS
        delay = sum(length for after, length in HOLDS.items() if step >= after + 1)
        stops.append(stamp(step + delay))
    return ','.join(stops)


def motion():
    with (SOURCE / 'route.csv').open(encoding='ascii') as file:
        points = list(DictReader(file))
    if len(points) != LAP:
        raise ValueError("Incomplete running track")

    routes, tiles = {}, {}
    clock, extra = 0, LAP
    for step in range(2 * LAP):
        tile = step % LAP
        point = points[tile]
        pos = (point['x'], point['y'])
        routes.setdefault(pos, []).append(stamp(clock))
        tiles.setdefault(tile, []).append(stamp(clock))
        clock += 1
        hold = HOLDS.get(step, 0)
        if hold:
            for frame in range(hold):
                tiles[extra] = [stamp(clock)]
                clock += 1
                extra += 1
            routes[pos].append(stamp(clock - 1))

    def rule(times, x, y):
        return f'{",".join(times)}{{transform:translate({x}px,{y}px)}}'

    # At 100% interpolate back to the initial position, never the CSS fallback.
    routes[(points[0]['x'], points[0]['y'])].append('100%')
    tiles[0].append('100%')
    path = ''.join(rule(times, *pos) for pos, times in routes.items())
    sprite = ''.join(rule(times, -44-i%20*88, -50-i//20*54) for i, times in tiles.items())
    return {
        'PERIOD': f'{FRAMES/FPS:g}s',
        'MOTION': f'@keyframes runPath{{{path}}}\n@keyframes pawprints{{{sprite}}}',
        'SHEET': b64encode((SOURCE / 'kitten.png').read_bytes()).decode('ascii'),
    }
