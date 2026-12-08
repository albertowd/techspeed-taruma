"""Which way is which, for the tools that draw the track from above, as the Top Race Editor's src/engine/compass.ts has it: so no
picture of the track mirrors or turns anything of its own. The track's axes are AC's: x runs west, y up, z north. Drawn from above,
north is up and west on the left: east, north = -x, z (enu), and a picture's columns run east, its rows south (NorthUp). The same
file is in techspeed-velopark and techspeed-taruma."""
import numpy as np


def enu(p):
    """Points (..., 3) of the track's x, y, z as east, north, up."""
    p = np.asarray(p, float)
    return np.stack([-p[..., 0], p[..., 2], p[..., 1]], -1)


def enu_flat(xz):
    """Points (..., 2) of the track's x, z as east, north."""
    xz = np.asarray(xz, float)
    return np.stack([-xz[..., 0], xz[..., 1]], -1)


class NorthUp:
    """A picture from above, north up and west on the left: its north-west corner at west, north (metres east and north), ppm
    pixels a metre, drawn offset pixels in from that corner (a title's band over it, a margin), size its pixels."""

    def __init__(self, west, north, ppm, offset=(0, 0), size=(0, 0)):
        self.west, self.north, self.ppm = float(west), float(north), float(ppm)
        self.offset, self.size = tuple(offset), tuple(int(v) for v in size)

    @classmethod
    def over(cls, xz, margin, ppm, offset=(0, 0), extra=(0, 0)):
        """The picture of the track's points (x, z) with margin metres round them; its size whole pixels, and extra more."""
        en = enu_flat(np.asarray(xz, float).reshape(-1, 2))
        lo, hi = en.min(0) - margin, en.max(0) + margin
        return cls(lo[0], hi[1], ppm, offset, ((hi - lo) * ppm).astype(int) + extra)

    @classmethod
    def area(cls, x0, x1, z0, z1, ppm, offset=(0, 0), extra=(0, 0)):
        """The picture of the track's x from x0 to x1 and z from z0 to z1."""
        return cls(-x1, z1, ppm, offset, (int((x1 - x0) * ppm) + extra[0], int((z1 - z0) * ppm) + extra[1]))

    def px(self, x, z):
        """The pixel (column, row: fractional) the track's point x, z falls on."""
        return float((-x - self.west) * self.ppm) + self.offset[0], float((self.north - z) * self.ppm) + self.offset[1]

    def pxs(self, q):
        """The pixels of the track's points (x, z) in turn."""
        return [self.px(x, z) for x, z in q]
