"""Prescribed tool-tip sweeps in local mm and degrees, without pickup or an arm."""

from labtool.ftir import PARK, SLOT, SOURCE


def path(k):
    if k == "H1":
        yield 0.2, [SLOT[0], 3.9, 360]
        for original, dest in ((SLOT, PARK), (SOURCE, SLOT)):
            x, y, z = original
            yield 1, [x, y + 3.9, 360]
            yield 1.8, [x, y + 3.9, z + 27]
            yield 0.3, [x, y + 2, z + 27]
            yield 0.3, [x, y + 2, z + 30]
            yield 2, [x, y + 2, 360]
            x, y, z = dest
            yield 3, [x, y + 2, 360]
            yield 2, [x, y + 2, z + 30]
            yield 0.4, [x, y + 2, z + 27]
            yield 0.3, [x, y + 3.9, z + 27]
            yield 1.8, [x, y + 3.9, 360]
    elif k == "H2":
        for x, end in [(-14, -7.64), (14, 9.58)]:
            yield 0.3, [x, 0, 60]
            yield 0.5, [x, 0, 18.4]
            yield 0.7, [end, 0, 18.4]
            yield 0.25, [x, 0, 18.4]
            yield 0.5, [x, 0, 60]
    elif k == "H3":
        yield 0.2, [0, 0, 100]
        yield 1, [0, 0, 11]
        yield 1.2, [0, 0, 11, 60]
        yield 0.22, [0, 0, 11, 56]
        yield 1, [0, 0, 100, 56]
    elif k == "H4":
        yield 0.2, [-1.8, 1.5, 100]
        yield 1, [-1.8, 1.5, 10]
        yield 0.6, [0.2, -0.2, 10]
        yield 0.2, [0, 0, 10]
        yield 1, [0, 0, 100]
    else:
        yield 0.2, [0, 0, 110]
        yield 1, [0, 0, 33]
        yield 0.6, [0, 0, 22]
        yield 1, [0, 0, 110]
