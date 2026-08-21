"""Controle du re-export du Grunt : ancien FBX (git) vs nouveau, fichier par fichier.

Verifie 3 choses, sur des octets reellement lus dans les fichiers produits :
  1. plus aucune echelle ~100 (UnitScaleFactor, noeuds, clusters de skin)
  2. la structure est inchangee (nb de LimbNode, Geometry, AnimationStack)
  3. toute la geometrie d'os et toutes les courbes d'anim valent exactement x2
"""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from fbx_probe import parse, walk

K = 200.0   # metres -> centimetres (x100) x la taille doublee (x2)
FILES = ['SK_Enemy_Grunt', 'A_Enemy_Idle', 'A_Enemy_Run', 'A_Enemy_Walk',
         'A_Grunt_ChargeWindup', 'A_Grunt_Charge', 'A_Grunt_ChargeRecover']
OLD = 'Saved/_orig/%s.fbx'
NEW = 'Art_Source/Grunt/%s.fbx'


def summary(roots):
    d = {'unit': None, 'models': {}, 'counts': {}, 'clusters': {}, 'curves': {}}
    # --- connexions : AnimationCurve -> AnimationCurveNode (T/R/S) -> Model
    curve_of, node_of = {}, {}
    for _, n in walk(roots):
        if n['name'] == 'AnimationCurveNode':
            node_of[n['props'][0]] = n['props'][1].split('\x00')[0]   # 'T' / 'R' / 'S'
        if n['name'] == 'Model' and len(n['props']) > 2:
            node_of[n['props'][0]] = 'MODEL:' + n['props'][1].split('\x00')[0]
    parent, subpath = {}, {}
    for _, n in walk(roots):
        if n['name'] == 'C' and len(n['props']) >= 3 and n['props'][0] == 'OP':
            parent[n['props'][1]] = n['props'][2]
            subpath[n['props'][1]] = n['props'][3] if len(n['props']) > 3 else ''
    for _, n in walk(roots):
        if n['name'] != 'AnimationCurve':
            continue
        cid = n['props'][0]
        nid = parent.get(cid)
        chan = node_of.get(nid, '?')
        model = node_of.get(parent.get(nid), '?')
        curve_of[cid] = '%s|%s|%s' % (model, chan, subpath.get(cid, ''))

    for _, n in walk(roots):
        nm = n['name']
        if nm == 'P' and n['props'] and n['props'][0] == 'UnitScaleFactor':
            d['unit'] = n['props'][4]
        if nm in ('Model', 'Geometry', 'AnimationStack', 'AnimationCurve', 'Deformer'):
            d['counts'][nm] = d['counts'].get(nm, 0) + 1
        if nm == 'Model' and len(n['props']) > 2:
            name = n['props'][1].split('\x00')[0]
            scal = trans = None
            for _, p in walk(n['children']):
                if p['name'] == 'P' and p['props']:
                    if p['props'][0] == 'Lcl Scaling':
                        scal = tuple(p['props'][4:7])
                    if p['props'][0] == 'Lcl Translation':
                        trans = tuple(p['props'][4:7])
            d['models'][name] = {'type': n['props'][2], 'scale': scal, 'trans': trans}
        if nm == 'Deformer' and len(n['props']) > 2 and n['props'][2] == 'Cluster':
            cname = n['props'][1].split('\x00')[0]
            for c in n['children']:
                if c['name'] == 'TransformLink':
                    m = c['props'][0]
                    d['clusters'][cname] = (m[0] ** 2 + m[1] ** 2 + m[2] ** 2) ** .5
        if nm == 'AnimationCurve':
            key = curve_of.get(n['props'][0], str(n['props'][0]))
            for c in n['children']:
                if c['name'] == 'KeyValueFloat':
                    d['curves'][key] = c['props'][0]
    return d


ok_all = True
for f in FILES:
    o = summary(parse(OLD % f)[1])
    n = summary(parse(NEW % f)[1])
    errs = []

    if abs(n['unit'] - 1.0) > 1e-4:
        errs.append('UnitScaleFactor=%s attendu 1 (nombres bruts en cm)' % n['unit'])
    bad_scale = {k: v['scale'] for k, v in n['models'].items()
                 if v['scale'] and any(abs(s - 1) > 1e-6 for s in v['scale'])}
    if bad_scale:
        errs.append('noeuds a echelle non unitaire: %s' % bad_scale)
    bad_cl = {k: v for k, v in n['clusters'].items() if abs(v - 1) > 1e-4}
    if bad_cl:
        errs.append('clusters a echelle != 1: %s' % list(bad_cl)[:3])
    if o['counts'] != n['counts']:
        errs.append('structure changee %s -> %s' % (o['counts'], n['counts']))
    if set(o['models']) != set(n['models']):
        errs.append('noeuds differents')

    # translations de noeuds : doivent valoir exactement x2
    tmax, twho = 0.0, None
    for name, ov in o['models'].items():
        nv = n['models'].get(name)
        if not (ov['trans'] and nv and nv['trans']):
            continue
        for i in range(3):
            e = abs(nv['trans'][i] - K * ov['trans'][i])
            if e > tmax:
                tmax, twho = e, '%s.%s' % (name, 'xyz'[i])
    if tmax > 1e-3:   # tolerance en uu : le float32 du FBX donne ~1e-5 sur des valeurs de ~200
        errs.append('translation de noeud pas x2: %s ecart %.8f' % (twho, tmax))

    # courbes d'anim : translation x2, rotation inchangee, scale inchangee
    cmax_t = cmax_r = 0.0
    fixed = False
    nT = nRS = 0
    ok, ko = set(o['curves']), set(n['curves'])
    if ok != ko:
        errs.append('jeu de courbes different (%d vs %d), ex. %s'
                    % (len(ok), len(ko), sorted(ok ^ ko)[:3]))
    else:
        for k in sorted(ok):
            ov, nv = o['curves'][k], n['curves'][k]
            if len(ov) != len(nv):
                errs.append('longueur de courbe differente sur %s' % k)
                break
            chan = k.split('|')[1]
            if k.startswith('MODEL:SKEL_Enemy_Humanoid|S|'):
                # LE correctif : l'echelle animee du noeud Armature passe de 100 a 1
                if not (abs(max(ov) - 100.0) < 1e-4 and abs(max(nv) - 1.0) < 1e-4):
                    errs.append('noeud Armature: echelle %s -> %s, attendu 100 -> 1'
                                % (max(ov), max(nv)))
                fixed = True
                continue
            if chan == 'T':          # translation : doit valoir x2
                e = max((abs(b - K * a) for a, b in zip(ov, nv)), default=0.0)
                cmax_t = max(cmax_t, e)
                nT += 1
                if e > 1e-3:
                    errs.append('translation pas x2 sur %s (ecart %.6f)' % (k, e))
                    break
            else:                    # rotation / scale : doit etre inchangee
                e = max((abs(b - a) for a, b in zip(ov, nv)), default=0.0)
                cmax_r = max(cmax_r, e)
                nRS += 1
                if e > 1e-3:
                    errs.append('%s modifiee sur %s (ecart %.6f)' % (chan, k, e))
                    break

    if n['counts'].get('AnimationCurve') and not fixed:
        errs.append('echelle du noeud Armature non corrigee (aucune courbe S trouvee)')
    status = 'OK ' if not errs else 'ECHEC'
    print('%s %-22s unit=%-5s noeuds=%d  T=%-4d R/S=%-4d  os_x2_ecart=%.1e  T_x2_ecart=%.1e  R/S_ecart=%.1e'
          % (status, f, n['unit'], len(n['models']), nT, nRS, tmax, cmax_t, cmax_r))
    for e in errs:
        ok_all = False
        print('        -> %s' % e)

print()
print('RESULTAT GLOBAL :', 'TOUT CONFORME' if ok_all else 'AU MOINS UN ECHEC')
