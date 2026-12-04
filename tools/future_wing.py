import json
import math
from pathlib import Path


def build_future():
    chapters = json.loads(Path(__file__).with_name('futur.json').read_text(encoding='utf-8'))
    exhibits = []
    for chapter, (theme, year, entries) in enumerate(chapters):
        for slot, (model, title, story) in enumerate(entries):
            exhibits.append(dict(id=model, model=model, title=title, year='Fiction · ' + year,
                room='futur', theme=theme, text=story, credit='Les Bronzés font du code',
                importance=3, furniture='socle', position=dict(x=4 if slot % 2 == 0 else 14,
                y=0, z=4 + chapter * 12 + slot * 3), rotation=math.pi / 2 if slot % 2 == 0 else -math.pi / 2,
                dimensions=dict(width=2.3, height=2, depth=1.6), values=[theme],
                footprint=dict(width=2.3, depth=1.6), medium='Maquette prospective', legacy=story))
    return dict(id='futur', title='Les futurs possibles',
        description='Trois horizons fictifs : la science en 2030, le travail en 2040 et la condition humaine en 2050.',
        position=dict(x=-9, y=0, z=10), dimensions=dict(width=18, depth=38, height=6),
        door=dict(side='north', center=9, width=4.6, height=3.9),
        colors=dict(wall='#bdd4cd', floor='#6b4a30', accent='#387e78'), floorMaterial='oak',
        lighting=dict(height=5.4, ambient=.9), values=[c[0] for c in chapters],
        chapters=[dict(title=c[0], year=c[1], start=i*12) for i,c in enumerate(chapters)],
        exhibits=exhibits, partitions=[], benches=[])
