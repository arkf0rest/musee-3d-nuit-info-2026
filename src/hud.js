import { layout, roomBounds, roomEntrance } from './gallery.js';

// Barre latérale (salle courante, mini-carte, liste des œuvres, œuvre suivante)
// et barre de progression du parcours.
// Une œuvre est « vue » quand on s'en approche à moins de VIEW_DISTANCE mètres,
// ou quand on ouvre son cartel.
const VIEW_DISTANCE = 3.2;
const STORAGE_KEY = 'musee-oeuvres-vues';

function loadSeen() {
  try {
    return new Set(JSON.parse(localStorage.getItem(STORAGE_KEY) || '[]'));
  } catch {
    return new Set();
  }
}

function saveSeen(seen) {
  try {
    localStorage.setItem(STORAGE_KEY, JSON.stringify([...seen]));
  } catch { /* stockage indisponible : la progression reste en mémoire */ }
}

function worldPosition(room, exhibit) {
  return [room.position.x + exhibit.position.x, room.position.z + exhibit.position.z];
}

// Point de vue face à un tableau, à deux mètres.
export function viewpoint(room, exhibit) {
  const [wx, wz] = worldPosition(room, exhibit);
  return { x: wx + Math.sin(exhibit.rotation) * 2.1, z: wz + Math.cos(exhibit.rotation) * 2.1,
    yaw: -exhibit.rotation, pitch: .02 };
}

function doorPoint(room) {
  const b = roomBounds(room), { side, center } = room.door;
  return [side === 'east' ? b.maxX : side === 'west' ? b.minX : b.minX + center,
    side === 'south' ? b.maxZ : side === 'north' ? b.minZ : b.minZ + center];
}

export function createHud({ sidebar, progress, travel }) {
  const seen = loadSeen();
  const ordered = layout.rooms.map(room => ({
    room,
    exhibits: [...room.exhibits].sort((a, b) => (a.order ?? 0) - (b.order ?? 0)),
  }));
  const minimap = sidebar.querySelector('#minimap');
  const pen = minimap.getContext('2d');
  const title = sidebar.querySelector('#side-title');
  const description = sidebar.querySelector('#side-description');
  const list = sidebar.querySelector('#side-list');
  const next = sidebar.querySelector('#side-next');
  const toggle = sidebar.querySelector('#side-toggle');
  toggle.addEventListener('click', () => {
    const collapsed = sidebar.classList.toggle('is-collapsed');
    toggle.setAttribute('aria-expanded', String(!collapsed));
    toggle.textContent = collapsed ? '‹' : '›';
  });

  // Barre de progression : un segment par salle, un point par œuvre.
  progress.replaceChildren();
  const dots = new Map();
  const segments = new Map();
  for (const { room, exhibits } of ordered) {
    const segment = document.createElement('button');
    segment.type = 'button';
    segment.className = 'progress-room';
    segment.style.setProperty('--grow', Math.max(16, exhibits.length));
    segment.title = 'Aller à la salle ' + room.title;
    segment.addEventListener('click', () => travel(roomEntrance(room)));
    const label = document.createElement('span');
    label.className = 'progress-label';
    label.textContent = room.title;
    const track = document.createElement('span');
    track.className = 'progress-track';
    for (const exhibit of exhibits) {
      const dot = document.createElement('span');
      dot.className = 'progress-dot';
      track.append(dot);
      dots.set(exhibit.id, dot);
    }
    const count = document.createElement('span');
    count.className = 'progress-count';
    segment.append(label, track, count);
    progress.append(segment);
    segments.set(room.id, { segment, count, total: exhibits.length });
  }

  let current = null;
  const items = new Map();

  function nextExhibit() {
    const start = current ? ordered.findIndex(o => o.room === current) : 0;
    for (let k = 0; k < ordered.length; k++) {
      const { room, exhibits } = ordered[(start + k) % ordered.length];
      const target = exhibits.find(e => !seen.has(e.id));
      if (target) return { room, exhibit: target };
    }
    return null;
  }

  function refresh() {
    for (const { room, exhibits } of ordered) {
      const done = exhibits.filter(e => seen.has(e.id)).length;
      const info = segments.get(room.id);
      info.count.textContent = done + '/' + info.total;
      info.segment.querySelector('.progress-track').style.setProperty('--done', (done / info.total * 100) + '%');
      info.segment.classList.toggle('is-current', room === current);
      info.segment.classList.toggle('is-complete', done === info.total);
    }
    for (const [id, dot] of dots) dot.classList.toggle('is-seen', seen.has(id));
    for (const [id, item] of items) item.classList.toggle('is-seen', seen.has(id));
    const target = nextExhibit();
    next.hidden = !target;
    if (target) next.querySelector('span').textContent = target.exhibit.title;
  }

  function entry(year, name, onClick) {
    const item = document.createElement('li');
    const button = document.createElement('button');
    button.type = 'button';
    const y = document.createElement('span');
    y.className = 'side-year';
    y.textContent = year;
    const n = document.createElement('span');
    n.className = 'side-name';
    n.textContent = name;
    button.append(y, n);
    button.addEventListener('click', onClick);
    item.append(button);
    list.append(item);
    return item;
  }

  function buildList() {
    list.replaceChildren();
    items.clear();
    if (current) {
      title.textContent = current.title;
      description.textContent = current.description;
      for (const exhibit of ordered.find(o => o.room === current).exhibits) {
        items.set(exhibit.id, entry(exhibit.year, exhibit.title, () => travel(viewpoint(current, exhibit))));
      }
    } else {
      title.textContent = 'Hall d’entrée';
      description.textContent = 'Choisissez une salle. Chaque salle se visite en serpent : suivez les cimaises jusqu’au mur du fond.';
      for (const { room, exhibits } of ordered) {
        const done = exhibits.filter(e => seen.has(e.id)).length;
        entry(done + '/' + exhibits.length, room.title + ' · ' + room.description, () => travel(roomEntrance(room)));
      }
    }
    refresh();
  }

  next.addEventListener('click', () => {
    const target = nextExhibit();
    if (target) travel(viewpoint(target.room, target.exhibit));
  });

  function markSeen(exhibit) {
    if (!exhibit || seen.has(exhibit.id)) return;
    seen.add(exhibit.id);
    saveSeen(seen);
    refresh();
  }

  function drawMap(camera) {
    const area = current ? roomBounds(current) : layout.hall;
    const width = minimap.clientWidth || 200, height = minimap.clientHeight || 160;
    const ratio = window.devicePixelRatio || 1;
    if (minimap.width !== Math.round(width * ratio) || minimap.height !== Math.round(height * ratio)) {
      minimap.width = Math.round(width * ratio);
      minimap.height = Math.round(height * ratio);
    }
    pen.setTransform(ratio, 0, 0, ratio, 0, 0);
    pen.clearRect(0, 0, width, height);
    const pad = 12;
    const scale = Math.min((width - 2 * pad) / (area.maxX - area.minX), (height - 2 * pad) / (area.maxZ - area.minZ));
    const ox = (width - (area.maxX - area.minX) * scale) / 2;
    const oz = (height - (area.maxZ - area.minZ) * scale) / 2;
    const X = x => ox + (x - area.minX) * scale;
    const Z = z => oz + (z - area.minZ) * scale;

    pen.fillStyle = 'rgba(245, 240, 230, .10)';
    pen.strokeStyle = 'rgba(255, 255, 255, .7)';
    pen.lineWidth = 1.5;
    pen.fillRect(X(area.minX), Z(area.minZ), (area.maxX - area.minX) * scale, (area.maxZ - area.minZ) * scale);
    pen.strokeRect(X(area.minX), Z(area.minZ), (area.maxX - area.minX) * scale, (area.maxZ - area.minZ) * scale);

    if (current) {
      pen.strokeStyle = 'rgba(255, 255, 255, .85)';
      pen.lineWidth = 3;
      for (const p of current.partitions ?? []) {
        const cx = current.position.x + p.x, cz = current.position.z + p.z, half = p.length / 2;
        pen.beginPath();
        if (p.along === 'x') { pen.moveTo(X(cx - half), Z(cz)); pen.lineTo(X(cx + half), Z(cz)); }
        else { pen.moveTo(X(cx), Z(cz - half)); pen.lineTo(X(cx), Z(cz + half)); }
        pen.stroke();
      }
      const exhibits = ordered.find(o => o.room === current).exhibits;
      pen.setLineDash([3, 4]);
      pen.strokeStyle = 'rgba(240, 203, 130, .6)';
      pen.lineWidth = 1.2;
      pen.beginPath();
      exhibits.forEach((e, i) => {
        const v = viewpoint(current, e);
        if (i === 0) pen.moveTo(X(v.x), Z(v.z)); else pen.lineTo(X(v.x), Z(v.z));
      });
      pen.stroke();
      pen.setLineDash([]);
      for (const e of exhibits) {
        const [wx, wz] = worldPosition(current, e);
        pen.beginPath();
        pen.arc(X(wx), Z(wz), 2.6, 0, Math.PI * 2);
        pen.fillStyle = seen.has(e.id) ? '#f0cb82' : 'rgba(255, 255, 255, .5)';
        pen.fill();
      }
      const [dx, dz] = doorPoint(current);
      pen.fillStyle = '#9fd3a8';
      pen.fillRect(X(dx) - 4, Z(dz) - 4, 8, 8);
    } else {
      pen.font = '600 10px "Helvetica Neue", Inter, Arial, sans-serif';
      pen.textAlign = 'center';
      for (const r of layout.rooms) {
        const [dx, dz] = doorPoint(r);
        pen.fillStyle = '#f0cb82';
        pen.fillRect(X(dx) - 4, Z(dz) - 4, 8, 8);
        pen.fillStyle = 'rgba(255, 255, 255, .9)';
        const side = r.door.side;
        const lx = Math.min(Math.max(X(dx) + (side === 'east' ? 22 : side === 'west' ? -22 : 0), 22), width - 22);
        const lz = Math.min(Math.max(Z(dz) + (side === 'south' ? 15 : -9), 12), height - 6);
        pen.fillText(r.title, lx, lz);
      }
    }

    const px = X(camera.x), pz = Z(camera.z);
    const heading = Math.atan2(-Math.cos(camera.yaw), Math.sin(camera.yaw));
    pen.beginPath();
    pen.moveTo(px, pz);
    pen.arc(px, pz, 22, heading - .5, heading + .5);
    pen.closePath();
    pen.fillStyle = 'rgba(240, 203, 130, .3)';
    pen.fill();
    pen.beginPath();
    pen.arc(px, pz, 4.5, 0, Math.PI * 2);
    pen.fillStyle = '#ffffff';
    pen.fill();
    pen.strokeStyle = '#1d1b18';
    pen.lineWidth = 1.5;
    pen.stroke();
  }

  buildList();
  return {
    markSeen,
    update(camera) {
      const room = layout.rooms.find(r => {
        const b = roomBounds(r);
        return camera.x > b.minX && camera.x < b.maxX && camera.z > b.minZ && camera.z < b.maxZ;
      }) ?? null;
      if (room) {
        for (const e of room.exhibits) {
          const [wx, wz] = worldPosition(room, e);
          if (Math.hypot(camera.x - wx, camera.z - wz) < VIEW_DISTANCE) markSeen(e);
        }
      }
      if (room !== current) {
        current = room;
        buildList();
      }
      drawMap(camera);
    },
  };
}
