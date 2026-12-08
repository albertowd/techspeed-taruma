"""Read Assetto Corsa kn5 models (version 6): materials, meshes in world space and dummies.

From techspeed-velopark's tools/kn5io.py, its reading half."""
import struct

import numpy as np


class Reader:
    def __init__(s, b):
        s.b, s.p = b, 0

    def i(s):
        s.p += 4
        return struct.unpack_from('<i', s.b, s.p - 4)[0]

    def f(s):
        s.p += 4
        return struct.unpack_from('<f', s.b, s.p - 4)[0]

    def st(s):
        n = s.i()
        s.p += n
        return s.b[s.p - n:s.p].decode('latin1')


class Model:
    """Textures and materials as raw byte blocks, meshes as arrays with their byte offsets."""

    def __init__(s, path):
        """From a file, or from a kn5's bytes."""
        b = bytes(path) if isinstance(path, (bytes, bytearray)) else open(path, 'rb').read()
        s.bytes = b
        r = Reader(b)
        assert b[:6] == b'sc6969'
        r.p = 6
        s.version = r.i()
        if s.version > 5:
            r.i()
        s.textures = {}
        for _ in range(r.i()):
            start = r.p
            r.i()
            name = r.st()
            size = r.i()
            r.p += size
            s.textures[name] = b[start:r.p]
        s.materials = []
        for _ in range(r.i()):
            start = r.p
            name = r.st()
            shader = r.st()
            blend, alpha_tested = b[r.p], b[r.p + 1]
            r.p += 2 + (4 if s.version > 4 else 0)
            for _ in range(r.i()):
                r.st()
                r.p += 40
            tex = {}
            for _ in range(r.i()):
                sampler = r.st()
                r.i()
                tex[sampler] = r.st()
            s.materials.append(dict(name=name, shader=shader, tex=tex, raw=b[start:r.p], blend=blend, alpha_tested=bool(alpha_tested)))
        s.meshes = []
        s.dummies = {}
        s.dummy_at = {}         # where each dummy's own matrix is in the file, and its parent's
        s._node(r, np.eye(4))

    def _node(s, r, parent):
        kind = r.i()
        name = r.st()
        kids = r.i()
        r.p += 1
        m = parent
        if kind == 1:
            s.dummy_at[name] = (r.p, parent)
            local = np.array(struct.unpack_from('<16f', s.bytes, r.p)).reshape(4, 4)
            r.p += 64
            m = local @ parent
            s.dummies[name] = m
        elif kind == 2:
            visible = bool(s.bytes[r.p + 1])
            r.p += 3
            vc = r.i()
            vp = r.p
            r.p += vc * 44
            ic = r.i()
            ip = r.p
            r.p += ic * 2
            mat = r.i()
            # the distances it is drawn from and to (0 to 0: always)
            lod_in, lod_out = struct.unpack_from('<ff', s.bytes, r.p + 4)
            renderable = bool(s.bytes[r.p + 28])
            r.p += 12 + 16 + 1
            d = np.frombuffer(s.bytes, dtype='<f4', count=vc * 11, offset=vp).reshape(-1, 11).copy()
            # rows of the kn5 matrix: v' = v @ m
            d[:, :3] = d[:, :3] @ m[:3, :3] + m[3, :3]
            idx = np.frombuffer(s.bytes, dtype='<u2', count=ic, offset=ip).reshape(-1, 3).copy()
            s.meshes.append(dict(name=name, mat=mat, v=d, f=idx, vp=vp, ip=ip, ic=ic, visible=visible, renderable=renderable,
                                 lod_in=lod_in, lod_out=lod_out))
        else:
            raise ValueError('node type %d' % kind)
        for _ in range(kids):
            s._node(r, m)

    def mesh(s, name):
        return next(x for x in s.meshes if x['name'] == name)

    def material_name(s, mesh):
        return s.materials[mesh['mat']]['name']
