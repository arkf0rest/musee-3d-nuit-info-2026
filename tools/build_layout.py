"""Construit le plan du musée : un hall et trois salles en labyrinthe (Passé, Présent, Futur).

Usage : python3 tools/build_layout.py
Réécrit museum-layout.json en place.

Repères : les coordonnées d'une salle sont locales, l'origine étant son coin
nord-ouest (X largeur, Z profondeur). Pour construire le labyrinthe, on raisonne
dans un repère « parcours » : `a` part de la porte vers le fond de la salle, `b`
est l'axe latéral. Des cimaises perpendiculaires à `a` laissent un passage
alternativement d'un côté puis de l'autre, ce qui impose un sens de visite.
"""
import json
import math
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PATH = ROOT / 'museum-layout.json'
SOURCE = ROOT / 'tools' / 'salles-origine.json'
FUTURE = ROOT / 'tools' / 'oeuvres-futur.json'
PI = math.pi
HEIGHT = 6.0
DOOR = {'width': 4.6, 'height': 3.9}
SIZES = {1: (1.5, 1.2), 2: (1.85, 1.5), 3: (2.3, 1.9), 4: (2.8, 2.25)}
PARTITION = {'thickness': .3, 'height': 3.8}
GAP = 4.2          # largeur du passage au bout de chaque cimaise
SPACING = 2.75     # distance minimale entre deux tableaux d'une même face

ROOMS = [
    {
        'id': 'passe', 'title': 'Passé',
        'description': 'De 2006 à 2015 : les premières grandes réussites du siècle.',
        'years': (2006, 2015),
        'position': {'x': -39, 'y': 0, 'z': -12}, 'dimensions': {'width': 30, 'depth': 22},
        'door': 'east', 'accent': '#b48a52', 'partitions': 4,
    },
    {
        'id': 'present', 'title': 'Présent',
        'description': 'De 2016 à 2025 : les réussites qui façonnent notre quotidien.',
        'years': (2016, 2025),
        'position': {'x': -13, 'y': 0, 'z': -36}, 'dimensions': {'width': 26, 'depth': 24},
        'door': 'south', 'accent': '#5d7f99', 'partitions': 3,
    },
    {
        'id': 'futur', 'title': 'Futur',
        'description': 'Les découvertes de demain, telles que nous les imaginons.',
        'years': None,
        'position': {'x': 9, 'y': 0, 'z': -12}, 'dimensions': {'width': 30, 'depth': 22},
        'door': 'west', 'accent': '#7a6aa8', 'partitions': 2,
    },
]


def frame_of(room):
    """Renvoie (A, B, to_local, axe) : longueur, largeur, passage du repère parcours au repère salle."""
    w, d = room['dimensions']['width'], room['dimensions']['depth']
    door = room['door']
    if door == 'east':
        return w, d, (lambda a, b: (w - a, b)), (-1, 0)
    if door == 'west':
        return w, d, (lambda a, b: (a, d - b)), (1, 0)
    return d, w, (lambda a, b: (b, d - a)), (0, -1)  # porte au sud


def rotation_facing(fx, fz):
    """Rotation d'un tableau dont la face regarde la direction (fx, fz)."""
    return math.atan2(fx, fz)


def build_room(room, exhibits):
    A, B, to_local, axis = frame_of(room)
    n = room['partitions']
    step = A / (n + 1)
    t = PARTITION['thickness']
    partitions = []
    for k in range(1, n + 1):
        a = k * step
        # Les passages alternent : d'un côté pour la 1re cimaise, de l'autre pour la 2e, etc.
        lo, hi = (0.0, B - GAP) if k % 2 else (GAP, B)
        partitions.append({'a': a, 'lo': lo, 'hi': hi})

    # Faces exposées, dans l'ordre du parcours. Le couloir k est entre la cimaise k et k+1.
    slots = []
    for k in range(n + 1):
        direction = 1 if k % 2 == 0 else -1      # sens de marche le long de b
        faces = []
        if k > 0:
            p = partitions[k - 1]
            faces.append((p['a'] + t / 2 + .11, p['lo'], p['hi'], 1))     # regarde vers le fond
        if k < n:
            p = partitions[k]
            faces.append((p['a'] - t / 2 - .11, p['lo'], p['hi'], -1))    # regarde vers la porte
        else:
            faces.append((A - .23, 0.0, B, -1))                            # mur du fond
        corridor = []
        for (a, lo, hi, facing) in faces:
            usable = hi - lo - 2.6
            count = max(1, int(usable // SPACING))
            for i in range(count):
                b = lo + 1.3 + usable * (i + .5) / count
                corridor.append((b * direction, a, b, facing))
        corridor.sort()
        slots += [(a, b, facing) for (_, a, b, facing) in corridor]

    if len(exhibits) > len(slots):
        raise SystemExit(f'Pas assez de place dans {room["id"]} : {len(exhibits)} œuvres, {len(slots)} places')
    # Choisit des places régulièrement réparties le long du parcours.
    if len(exhibits) > 1:
        picks = [slots[round(i * (len(slots) - 1) / (len(exhibits) - 1))] for i in range(len(exhibits))]
    else:
        picks = slots[:1]
    for order, (e, (a, b, facing)) in enumerate(zip(exhibits, picks)):
        x, z = to_local(a, b)
        fx, fz = axis[0] * facing, axis[1] * facing
        e['position'] = {'x': round(x, 2), 'y': e['position']['y'], 'z': round(z, 2)}
        e['rotation'] = rotation_facing(fx, fz)
        e['order'] = order

    # Cimaises en repère salle.
    out = []
    for p in partitions:
        (x1, z1), (x2, z2) = to_local(p['a'], p['lo']), to_local(p['a'], p['hi'])
        along = 'x' if abs(z1 - z2) < 1e-6 else 'z'
        out.append({'x': round((x1 + x2) / 2, 2), 'z': round((z1 + z2) / 2, 2),
                    'length': round(abs(x2 - x1) + abs(z2 - z1), 2), 'along': along, **PARTITION})

    # Un banc au milieu de chaque couloir, parallèle aux cimaises ; des plantes dans les angles.
    benches, plants = [], []
    for k in range(n + 1):
        bx, bz = to_local((k + .5) * step, B / 2)
        benches.append({'x': round(bx, 2), 'z': round(bz, 2),
                        'rotation': 0.0 if axis[0] == 0 else PI / 2})
    for (a, b) in [(1.0, 1.0), (1.0, B - 1.0), (A - 1.0, 1.0), (A - 1.0, B - 1.0)]:
        px, pz = to_local(a, b)
        plants.append({'x': round(px, 2), 'z': round(pz, 2)})
    return out, benches, plants


def as_painting(e, room_id):
    e = dict(e)
    size = SIZES[e['importance']]
    e['furniture'] = 'tableau'
    e['dimensions'] = {'width': size[0], 'height': size[1], 'depth': .25}
    e['footprint'] = {'width': size[0], 'depth': .25, 'allocationM2': 3}
    e['position'] = {'x': 0, 'y': 1.75, 'z': 0}
    e['room'] = room_id
    return e


def main():
    data = json.loads(PATH.read_text(encoding='utf-8'))
    history = [e for r in json.loads(SOURCE.read_text(encoding='utf-8')) for e in r['exhibits']]
    future = json.loads(FUTURE.read_text(encoding='utf-8'))
    rooms = []
    for g in ROOMS:
        if g['years']:
            lo, hi = g['years']
            chosen = [e for e in history if lo <= int(e['year'][:4]) <= hi]
        else:
            chosen = future
        exhibits = sorted((as_painting(e, g['id']) for e in chosen), key=lambda e: (e['year'], e['title']))
        parts, benches, plants = build_room(g, exhibits)
        w, d = g['dimensions']['width'], g['dimensions']['depth']
        rooms.append({
            'id': g['id'], 'title': g['title'], 'description': g['description'],
            'dimensions': dict(g['dimensions'], height=HEIGHT), 'position': g['position'],
            'door': {'side': g['door'], 'center': d / 2 if g['door'] in ('east', 'west') else w / 2, **DOOR},
            'colors': {'wall': '#e3dccd', 'floor': '#4f3d2e', 'accent': g['accent']},
            'floorMaterial': 'oak',
            'lighting': {'height': HEIGHT - .6, 'ambient': .9},
            'partitions': parts, 'benches': benches, 'plants': plants,
            'exhibits': exhibits,
        })
    out = {
        'period': '2006–2046', 'unit': data['unit'], 'axis': data['axis'],
        'entrance': {'x': 0, 'z': 7, 'yaw': 0, 'pitch': .02},
        'hall': {'title': 'Hall d’entrée', 'minX': -9, 'maxX': 9, 'minZ': -12, 'maxZ': 10, 'height': HEIGHT},
        'rooms': rooms,
    }
    PATH.write_text(json.dumps(out, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    for r in rooms:
        print(r['id'], len(r['exhibits']), 'œuvres,', len(r['partitions']), 'cimaises')


if __name__ == '__main__':
    main()
