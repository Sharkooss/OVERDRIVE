"""Sonde FBX binaire — lit les Lcl Scaling / UnitScaleFactor sans Blender ni UE.

Objet : mesurer d'où vient le facteur ~100 relevé sur SKEL_Enemy_Humanoid
(cf. Docs/Journal/2026-08-21_J12 et 12_PIEGES 5.78).
Usage : python Saved/fbx_probe.py <fichier.fbx>
"""
import struct, sys, zlib


def read_prop(f):
    t = f.read(1).decode('ascii')
    if t == 'Y':  return struct.unpack('<h', f.read(2))[0]
    if t == 'C':  return struct.unpack('<?', f.read(1))[0]
    if t == 'I':  return struct.unpack('<i', f.read(4))[0]
    if t == 'F':  return struct.unpack('<f', f.read(4))[0]
    if t == 'D':  return struct.unpack('<d', f.read(8))[0]
    if t == 'L':  return struct.unpack('<q', f.read(8))[0]
    if t in 'SR':
        n = struct.unpack('<I', f.read(4))[0]
        b = f.read(n)
        return b if t == 'R' else b.decode('utf-8', 'replace')
    if t in 'fdlib':
        cnt, enc, clen = struct.unpack('<III', f.read(12))
        raw = f.read(clen)
        if enc == 1:
            raw = zlib.decompress(raw)
        fmt = {'f': 'f', 'd': 'd', 'l': 'q', 'i': 'i', 'b': 'b'}[t]
        return list(struct.unpack('<%d%s' % (cnt, fmt), raw))
    raise ValueError('type inconnu %r a 0x%x' % (t, f.tell()))


def read_node(f, ver):
    hdr = '<QQQB' if ver >= 7500 else '<IIIB'
    sz = struct.calcsize(hdr)
    end, nprops, plen, nlen = struct.unpack(hdr, f.read(sz))
    if end == 0:
        return None
    name = f.read(nlen).decode('utf-8', 'replace')
    props = [read_prop(f) for _ in range(nprops)]
    children = []
    while f.tell() < end - sz:
        c = read_node(f, ver)
        if c is None:
            break
        children.append(c)
    f.seek(end)
    return {'name': name, 'props': props, 'children': children}


def parse(path):
    f = open(path, 'rb')
    assert f.read(21).startswith(b'Kaydara FBX Binary')
    f.read(2)
    ver = struct.unpack('<I', f.read(4))[0]
    roots = []
    while True:
        n = read_node(f, ver)
        if n is None:
            break
        roots.append(n)
    return ver, roots


def walk(nodes, depth=0):
    for n in nodes:
        yield depth, n
        yield from walk(n['children'], depth + 1)


if __name__ == '__main__':
    path = sys.argv[1]
    ver, roots = parse(path)
    print('=== %s (FBX %d) ===' % (path, ver))

    for _, n in walk(roots):
        if n['name'] == 'P' and n['props'] and n['props'][0] in (
                'UnitScaleFactor', 'OriginalUnitScaleFactor'):
            print('GLOBAL %-26s = %s' % (n['props'][0], n['props'][4]))

    print('--- Models (Lcl Scaling != 1 ou 20 premiers) ---')
    shown = 0
    for _, n in walk(roots):
        if n['name'] != 'Model' or len(n['props']) < 3:
            continue
        mname = n['props'][1].split('\x00')[0]
        mtype = n['props'][2]
        scal, trans = None, None
        for _, p in walk(n['children']):
            if p['name'] == 'P' and p['props']:
                if p['props'][0] == 'Lcl Scaling':
                    scal = tuple(round(v, 6) for v in p['props'][4:7])
                if p['props'][0] == 'Lcl Translation':
                    trans = tuple(round(v, 4) for v in p['props'][4:7])
        flag = '  <<< NON UNITAIRE' if scal and any(abs(v - 1) > 1e-6 for v in scal) else ''
        if flag or shown < 20:
            print('  %-28s %-12s scale=%s trans=%s%s' % (mname, mtype, scal, trans, flag))
            shown += 1

    nmodels = sum(1 for _, n in walk(roots) if n['name'] == 'Model')
    nlimb = sum(1 for _, n in walk(roots)
                if n['name'] == 'Model' and len(n['props']) > 2 and n['props'][2] == 'LimbNode')
    print('--- total Model=%d  dont LimbNode=%d ---' % (nmodels, nlimb))

    for _, n in walk(roots):
        if n['name'] == 'Deformer' and len(n['props']) > 2 and n['props'][2] == 'Cluster':
            for c in n['children']:
                if c['name'] == 'TransformLink':
                    m = c['props'][0]
                    sx = round((m[0]**2 + m[1]**2 + m[2]**2) ** .5, 6)
                    print('CLUSTER %-24s TransformLink echelle X = %s' %
                          (n['props'][1].split('\x00')[0][:24], sx))
                    break
