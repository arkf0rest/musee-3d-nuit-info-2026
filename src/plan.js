import { layout, rooms, roomBounds } from './gallery.js';

function block(parent, style, rect, total, text = '') {
  const box = document.createElement('span');
  box.className = style;
  box.style.left = (rect.minX - total.minX) / (total.maxX - total.minX) * 100 + '%';
  box.style.top = (rect.minZ - total.minZ) / (total.maxZ - total.minZ) * 100 + '%';
  box.style.width = (rect.maxX - rect.minX) / (total.maxX - total.minX) * 100 + '%';
  box.style.height = (rect.maxZ - rect.minZ) / (total.maxZ - total.minZ) * 100 + '%';
  box.textContent = text;
  parent.append(box);
  return box;
}

export function setupPlan(travel, pause) {
  const dialog = document.querySelector('#plan');
  const overview = document.querySelector('#museum-map');
  const detail = document.querySelector('#room-map');
  const overviewButton = document.querySelector('#plan-overview');
  const description = document.querySelector('#plan-description');
  const title = document.querySelector('#plan-title');
  const entries = document.querySelector('#plan-entries');
  const enter = document.querySelector('#plan-enter');
  const tabs = document.querySelector('#plan-rooms');
  const areas = [layout.hall, ...rooms.map(roomBounds)];
  const total = { minX: Math.min(...areas.map(a => a.minX)), maxX: Math.max(...areas.map(a => a.maxX)),
    minZ: Math.min(...areas.map(a => a.minZ)), maxZ: Math.max(...areas.map(a => a.maxZ)) };
  overview.style.aspectRatio = (total.maxX - total.minX) + ' / ' + (total.maxZ - total.minZ);
  block(overview, 'map-public', layout.hall, total, 'Hall');
  for (const [index, room] of rooms.entries()) {
    const number = String(index + 1).padStart(2, '0');
    block(overview, 'map-room', roomBounds(room), total, number).style.background = room.colors.wall;
    const button = document.createElement('button');
    button.type = 'button';
    button.textContent = number + ' · ' + room.title;
    button.addEventListener('click', () => select(room));
    tabs.append(button);
  }

  let selected = null;
  function select(room) {
    selected = room;
    const all = !room;
    title.textContent = all ? 'Plan du musée' : room.title;
    description.textContent = all
      ? 'Le hall marque le présent. Au nord, à l’est et à l’ouest se trouvent les archives. Au sud, avancez vers 2030, 2040 puis 2050. Choisissez une salle pour voir ses œuvres et y entrer.'
      : room.description + ' · ' + room.dimensions.width + ' × ' + room.dimensions.depth + ' m';
    overview.hidden = !all;
    detail.hidden = all;
    overviewButton.hidden = all;
    enter.hidden = all;
    entries.hidden = all;
    tabs.hidden = !all;
    detail.replaceChildren();
    entries.replaceChildren();
    if (all) return;

    const { width, depth } = room.dimensions;
    const { door } = room;
    detail.style.aspectRatio = width + ' / ' + depth;
    detail.style.setProperty('--room-color', room.colors.wall);
    const rect = { minX: 0, maxX: width, minZ: 0, maxZ: depth };
    const along = door.side === 'west' || door.side === 'east';
    const edge = door.side === 'west' ? 0 : door.side === 'east' ? width - .30
      : door.side === 'north' ? 0 : depth - .30;
    block(detail, 'map-door', along
      ? { minX: edge, maxX: edge + .30, minZ: door.center - door.width / 2, maxZ: door.center + door.width / 2 }
      : { minX: door.center - door.width / 2, maxX: door.center + door.width / 2, minZ: edge, maxZ: edge + .30 }, rect);
    for (const [index, exhibit] of room.exhibits.entries()) {
      const { x, z } = exhibit.position;
      const swapped = Math.abs(Math.sin(exhibit.rotation)) > .5;
      const w = swapped ? exhibit.footprint.depth : exhibit.footprint.width;
      const d = swapped ? exhibit.footprint.width : exhibit.footprint.depth;
      block(detail, 'map-object' + (exhibit.importance === 4 ? ' map-highlight' : ''),
        { minX: x - w / 2, maxX: x + w / 2, minZ: z - d / 2, maxZ: z + d / 2 }, rect);
      block(detail, 'map-number', { minX: x - .63, maxX: x + .63, minZ: z - .63, maxZ: z + .63 },
        rect, String(index + 1));
      const entry = document.createElement('li');
      const link = document.createElement('a');
      link.href = './catalogue.html#oeuvre-' + exhibit.id;
      link.textContent = exhibit.year + ' · ' + exhibit.title;
      entry.append(link);
      if (exhibit.importance === 4) entry.className = 'plan-masterpiece';
      entries.append(entry);
    }
    overviewButton.focus();
  }
  overviewButton.addEventListener('click', () => {
    select(null);
    tabs.querySelector('button').focus();
  });
  document.querySelector('#open-plan').addEventListener('click', () => {
    pause();
    select(null);
    dialog.showModal();
  });
  enter.addEventListener('click', () => {
    if (!selected) return;
    dialog.close();
    travel(selected);
    requestAnimationFrame(() => document.querySelector('#gallery').focus({ preventScroll: true }));
  });
}
