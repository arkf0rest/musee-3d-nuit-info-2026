"""Regroupe les huit salles d'origine en un hall et trois grandes salles.

Usage : python3 tools/build_layout.py
Réécrit museum-layout.json en place. Les coordonnées d'une salle sont
locales, l'origine étant son coin nord-ouest (X largeur, Z profondeur).
"""
import json
import math
from future_wing import build_future
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PATH = ROOT / 'museum-layout.json'
# Les huit salles thématiques d'origine, conservées comme source des œuvres.
SOURCE = ROOT / 'tools' / 'salles-origine.json'
PI = math.pi
HEIGHT = 6.0
DOOR = {'width': 4.6, 'height': 3.9}

GROUPS = [
    {
        'id': 'explorer', 'title': 'Explorer',
        'description': 'L’Univers, les secrets de la science et les mystères de nos origines.',
        'sources': ['univers', 'sciences', 'origines'],
        'position': {'x': -39, 'y': 0, 'z': -12}, 'dimensions': {'width': 30, 'depth': 22},
        'door': 'east', 'accent': '#c89b5e',
    },
    {
        'id': 'inventer', 'title': 'Inventer',
        'description': 'Le génie des inventeurs et le cabinet des curiosités.',
        'sources': ['inventeurs', 'curiosites'],
        'position': {'x': -13, 'y': 0, 'z': -36}, 'dimensions': {'width': 26, 'depth': 24},
        'door': 'south', 'accent': '#5d7f99',
    },
    {
        'id': 'proteger', 'title': 'Protéger',
        'description': 'Les victoires de la médecine, la sauvegarde de la planète et la force de l’union.',
        'sources': ['medecine', 'planete', 'cooperation'],
        'position': {'x': 9, 'y': 0, 'z': -12}, 'dimensions': {'width': 30, 'depth': 22},
        'door': 'west', 'accent': '#6f9a7c',
    },
]

# Orientation d'une œuvre accrochée à chaque mur (face vers l'intérieur).
WALL_ROTATION = {'north': 0.0, 'south': PI, 'west': PI / 2, 'east': -PI / 2}
OPPOSITE = {'north': 'south', 'south': 'north', 'east': 'west', 'west': 'east'}
# Orientation d'un socle tourné vers la porte.
FACE_DOOR = {'south': 0.0, 'north': PI, 'east': PI / 2, 'west': -PI / 2}


def door_center(group):
    w, d = group['dimensions']['width'], group['dimensions']['depth']
    return d / 2 if group['door'] in ('east', 'west') else w / 2


def wall_points(side, w, d, count, margin=2.6):
    """Points régulièrement espacés le long d'un mur."""
    length = w if side in ('north', 'south') else d
    if count <= 0:
        return []
    step = (length - 2 * margin) / count
    out = []
    for i in range(count):
        t = margin + step * (i + .5)
        if side == 'north':
            out.append((t, .23))
        elif side == 'south':
            out.append((t, d - .23))
        elif side == 'west':
            out.append((.23, t))
        else:
            out.append((w - .23, t))
    return out


def footprint(exhibit, rotation):
    fw, fd = exhibit['footprint']['width'], exhibit['footprint']['depth']
    if exhibit['furniture'] == 'suspendue':
        fw, fd = 2.45, .78
    return (fd, fw) if abs(math.sin(rotation)) > .5 else (fw, fd)


def overlaps(a, b, gap):
    return (abs(a[0] - b[0]) * 2 < a[2] + b[2] + 2 * gap and
            abs(a[1] - b[1]) * 2 < a[3] + b[3] + 2 * gap)


SIZES = {1: (1.65, 1.3), 2: (1.85, 1.7), 3: (2.65, 2.4), 4: (3.4, 2.9)}

PARTITION = {'length': 8.0, 'thickness': .3, 'height': 3.6}


def partitions_for(group):
    """Deux cimaises parallèles à l'axe de la porte, de part et d'autre de la pièce maîtresse."""
    w, d = group['dimensions']['width'], group['dimensions']['depth']
    if group['door'] in ('east', 'west'):
        return [dict(PARTITION, x=w / 2, z=z, along='x') for z in (d * .24, d * .76)]
    return [dict(PARTITION, x=x, z=d / 2, along='z') for x in (w * .24, w * .76)]


def benches_for(group, parts):
    """Un banc dans chaque allée extérieure et un banc central face au mur du fond."""
    w, d = group['dimensions']['width'], group['dimensions']['depth']
    out = []
    if group['door'] == 'east':
        out.append({'x': w * .3, 'z': d / 2, 'rotation': PI / 2})
    elif group['door'] == 'west':
        out.append({'x': w * .7, 'z': d / 2, 'rotation': PI / 2})
    else:
        out.append({'x': w / 2, 'z': d * .32, 'rotation': 0.0})
    for p in parts:
        if p['along'] == 'x':
            side = -1 if p['z'] < group['dimensions']['depth'] / 2 else 1
            out.append({'x': p['x'], 'z': p['z'] + side * 2.3, 'rotation': 0.0})
        else:
            side = -1 if p['x'] < group['dimensions']['width'] / 2 else 1
            out.append({'x': p['x'] + side * 2.3, 'z': p['z'], 'rotation': PI / 2})
    return out


def place(group, exhibits, parts, benches):
    w, d = group['dimensions']['width'], group['dimensions']['depth']
    door = group['door']
    dc = door_center(group)

    # Tableaux : murs latéraux et mur du fond.
    paintings = [e for e in exhibits if e['furniture'] == 'tableau']
    paintings.sort(key=lambda e: -e['importance'])
    far = OPPOSITE[door]
    masters = [e for e in paintings if e['importance'] == 4][:1]
    paintings = [e for e in paintings if e not in masters]
    for k, e in enumerate(masters):
        offset = (k - (len(masters) - 1) / 2) * 4.6
        if far == 'west':
            x, z = .23, d / 2 + offset
        elif far == 'east':
            x, z = w - .23, d / 2 + offset
        else:
            x, z = w / 2 + offset, .23
        e['position'] = {'x': round(x, 2), 'y': e['position']['y'], 'z': round(z, 2)}
        e['rotation'] = WALL_ROTATION[far]
    faces = []
    for p in parts:
        half = p['thickness'] / 2 + .11
        if p['along'] == 'x':
            faces += [(p, 'south', (p['x'], p['z'] + half)), (p, 'north', (p['x'], p['z'] - half))]
        else:
            faces += [(p, 'east', (p['x'] + half, p['z'])), (p, 'west', (p['x'] - half, p['z']))]
    on_parts = paintings[:2 * len(faces)]
    paintings = paintings[2 * len(faces):]
    per_face = [[] for _ in faces]
    for i, e in enumerate(on_parts):
        per_face[i % len(faces)].append(e)
    # Rotation : la face sud regarde vers +z (0), nord vers -z (π), est vers +x (π/2), ouest vers -x.
    face_rot = {'south': 0.0, 'north': PI, 'east': PI / 2, 'west': -PI / 2}
    for (p, face, (fx, fz)), items in zip(faces, per_face):
        for k, e in enumerate(items):
            offset = (k + .5) / len(items) * p['length'] - p['length'] / 2
            x, z = (fx + offset, fz) if p['along'] == 'x' else (fx, fz + offset)
            e['position'] = {'x': round(x, 2), 'y': e['position']['y'], 'z': round(z, 2)}
            e['rotation'] = face_rot[face]
    walls = [s for s in ('north', 'west', 'south', 'east') if s != door]
    lengths = {s: (w if s in ('north', 'south') else d) for s in walls}
    total = sum(lengths.values())
    # Capacité de chaque mur : un tableau tous les 3 m, centre du mur du fond réservé.
    usable = {s: lengths[s] - 5.2 - (6.0 if s == far and masters else 0) for s in walls}
    capacity = {s: max(0, int(usable[s] // 3.0)) for s in walls}
    counts = {s: 0 for s in walls}
    for _ in range(len(paintings)):
        free = [s for s in walls if counts[s] < capacity[s]]
        if not free:
            raise SystemExit(f'Plus de place aux murs dans {group["id"]}')
        side = min(free, key=lambda s: (counts[s] + 1) / max(capacity[s], 1))
        counts[side] += 1
    queue = list(paintings)
    for side in walls:
        points = wall_points(side, w, d, counts[side])
        if side == far and masters:
            span = 3.0
            length = w if side in ('north', 'south') else d
            pos = lambda pt: pt[0] if side in ('north', 'south') else pt[1]
            left = max(1, counts[side] // 2)
            right = counts[side] - left
            a = wall_points(side, w, d, left * 2, margin=2.6)[:left] if left else []
            b = wall_points(side, w, d, right * 2, margin=2.6)[right:] if right else []
            # Recalcule pour laisser libre la zone centrale.
            def spread(n, lo, hi):
                return [lo + (hi - lo) * (i + .5) / n for i in range(n)] if n else []
            ts = spread(left, 2.6, length / 2 - span) + spread(right, length / 2 + span, length - 2.6)
            if side == 'north':
                points = [(t, .23) for t in ts]
            elif side == 'south':
                points = [(t, d - .23) for t in ts]
            elif side == 'west':
                points = [(.23, t) for t in ts]
            else:
                points = [(w - .23, t) for t in ts]
        for (x, z) in points:
            e = queue.pop(0)
            e['position'] = {'x': round(x, 2), 'y': e['position']['y'], 'z': round(z, 2)}
            e['rotation'] = WALL_ROTATION[side]

    # Objets au sol : pièces maîtresses sur l'axe de la porte, le reste en grille.
    floor = [e for e in exhibits if e['furniture'] != 'tableau']
    floor.sort(key=lambda e: (-e['importance'], -e['footprint']['width'] * e['footprint']['depth']))
    rotation = FACE_DOOR[door]
    taken = []
    # Allée dégagée depuis la porte.
    if door in ('east', 'west'):
        x0 = w - 5 if door == 'east' else 0
        taken.append((x0 + 2.5, dc, 5.0, 4.0))
    else:
        taken.append((dc, d - 2.5, 4.0, 5.0))
    for p in parts:
        length, thick = p['length'] + 1.2, p['thickness'] + 2.2
        taken.append((p['x'], p['z'], length, thick) if p['along'] == 'x' else (p['x'], p['z'], thick, length))
    for b in benches:
        taken.append((b['x'], b['z'], 2.2, 1.4) if b['rotation'] == 0 else (b['x'], b['z'], 1.4, 2.2))

    def axis_point(t):
        # t = 0 près de la porte, 1 au fond
        if door == 'east':
            return (w - 6 - t * (w - 12), dc)
        if door == 'west':
            return (6 + t * (w - 12), dc)
        return (dc, d - 6 - t * (d - 12))

    candidates = []
    step = 0.5
    zx = 2.6
    x = zx
    while x <= w - zx:
        z = zx
        while z <= d - zx:
            candidates.append((x, z))
            z += step
        x += step

    masters = [e for e in floor if e['importance'] == 4]
    others = [e for e in floor if e['importance'] != 4]
    spots = [.5] if len(masters) == 1 else [i / (len(masters) - 1) * .7 + .15 for i in range(len(masters))]
    for e, t in zip(masters, spots):
        px, pz = axis_point(t)
        fw, fd = footprint(e, rotation)
        taken.append((px, pz, fw, fd))
        e['position'] = {'x': round(px, 2), 'y': e['position']['y'], 'z': round(pz, 2)}
        e['rotation'] = rotation

    # Répartit les autres objets : chaque nouvel objet va au point libre le plus éloigné
    # des objets déjà posés, ce qui étale la collection dans la salle.
    for e in others:
        fw, fd = footprint(e, rotation)
        best, best_score = None, -1
        for (cx, cz) in candidates:
            if cx - fw / 2 < 2.0 or cx + fw / 2 > w - 2.0 or cz - fd / 2 < 2.0 or cz + fd / 2 > d - 2.0:
                continue
            rect = (cx, cz, fw, fd)
            if any(overlaps(rect, t, 1.0) for t in taken):
                continue
            score = min(math.hypot(cx - t[0], cz - t[1]) for t in taken)
            if score > best_score:
                best, best_score = rect, score
        if best is None:
            raise SystemExit(f'Plus de place pour {e["id"]} dans {group["id"]}')
        taken.append(best)
        e['position'] = {'x': round(best[0], 2), 'y': e['position']['y'], 'z': round(best[1], 2)}
        e['rotation'] = rotation


def main():
    data = json.loads(PATH.read_text(encoding='utf-8'))
    if not SOURCE.exists():
        SOURCE.write_text(json.dumps(data['rooms'], ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    source_rooms = json.loads(SOURCE.read_text(encoding='utf-8'))
    by_id = {r['id']: r for r in source_rooms}
    rooms = []
    for g in GROUPS:
        exhibits = []
        values = []
        for sid in g['sources']:
            src = by_id[sid]
            for e in src['exhibits']:
                e = dict(e)
                size = SIZES[e['importance']]
                e['furniture'] = 'tableau'
                e['dimensions'] = {'width': size[0], 'height': size[1], 'depth': .25}
                e['footprint'] = {'width': size[0], 'depth': .25, 'allocationM2': e['footprint'].get('allocationM2', 3)}
                e['position'] = {'x': 0, 'y': 1.85 if e['importance'] >= 3 else 1.77, 'z': 0}
                e['room'] = g['id']
                e['theme'] = src['title']
                exhibits.append(e)
            values += [v for v in src.get('values', []) if v not in values]
        exhibits.sort(key=lambda e: (e['year'], e['title']))
        parts = partitions_for(g)
        benches = benches_for(g, parts)
        place(g, exhibits, parts, benches)
        dims = dict(g['dimensions'], height=HEIGHT)
        rooms.append({
            'id': g['id'], 'title': g['title'], 'description': g['description'],
            'dimensions': dims, 'position': g['position'],
            'door': {'side': g['door'], 'center': door_center(g), **DOOR},
            'colors': {'wall': '#e9e7e3', 'floor': '#6b4a30', 'accent': g['accent']},
            'floorMaterial': 'oak',
            'lighting': {'height': HEIGHT - .6, 'ambient': .9},
            'values': values[:4],
            'partitions': parts,
            'benches': benches,
            'exhibits': exhibits,
        })
    rooms.append(build_future())
    out = {
        'period': data['period'], 'unit': data['unit'], 'axis': data['axis'],
        'entrance': {'x': 0, 'z': -4, 'yaw': math.pi, 'pitch': .02},
        'hall': {'title': 'Le présent · Hall', 'minX': -9, 'maxX': 9, 'minZ': -12, 'maxZ': 10, 'height': HEIGHT},
        'rooms': rooms,
    }
    PATH.write_text(json.dumps(out, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    for r in rooms:
        print(r['id'], len(r['exhibits']), 'œuvres')


if __name__ == '__main__':
    main()
