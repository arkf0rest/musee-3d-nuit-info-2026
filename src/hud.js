import { layout, roomBounds } from './gallery.js';

// Mini-carte vue de dessus et barre de progression du parcours.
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

export function createHud({ minimap, progress }) {
  const seen = loadSeen();
  const pen = minimap.getContext('2d');
  const ordered = layout.rooms.map(room => ({
    room,
    exhibits: [...room.exhibits].sort((a, b) => (a.order ?? 0) - (b.order ?? 0)),
  }));

  // Barre de progression : un segment par salle, un point par œuvre.
  progress.replaceChildren();
  const dots = new Map();
  const segments = new Map();
  for (const { room, exhibits } of ordered) {
    const segment = document.createElement('div');
    segment.className = 'progress-room';
    segment.style.setProperty('--grow', Math.max(16, exhibits.length));
    const label = document.createElement('span');
    label.className = 'progress-label';
    label.textContent = room.title;
    const track = document.createElement('div');
    track.className = 'progress-track';
    for (const exhibit of exhibits) {
      const dot = document.createElement('span');
      dot.className = 'progress-dot';
      dot.title = exhibit.year + ' · ' + exhibit.title;
      track.append(dot);
      dots.set(exhibit.id, dot);
    }
    const count = document.createElement('span');
    count.className = 'progress-count';
    segment.append(label, track, count);
    progress.append(segment);
    segments.set(room.id, { segment, count, total: exhibits.length });
  }

  function refreshProgress(currentId) {
    for (const { room, exhibits } of ordered) {
      const done = exhibits.filter(e => seen.has(e.id)).length;
      const info = segments.get(room.id);
      info.count.textContent = done + '/' + info.total;
      info.segment.classList.toggle('is-current', room.id === currentId);
      info.segment.classList.toggle('is-complete', done === info.total);
    }
    for (const [id, dot] of dots) dot.classList.toggle('is-seen', seen.has(id));
  }

  function markSeen(exhibit) {
    if (!exhibit || seen.has(exhibit.id)) return;
    seen.add(exhibit.id);
    saveSeen(seen);
    refreshProgress(null);
  }

  function drawMap(camera, area, room) {
    const size = minimap.clientWidth || 180;
    const ratio = window.devicePixelRatio || 1;
    if (minimap.width !== Math.round(size * ratio)) {
      minimap.width = minimap.height = Math.round(size * ratio);
    }
    pen.setTransform(ratio, 0, 0, ratio, 0, 0);
    pen.clearRect(0, 0, size, size);
    const pad = 10;
    const scale = (size - 2 * pad) / Math.max(area.maxX - area.minX, area.maxZ - area.minZ);
    const ox = pad + ((size - 2 * pad) - (area.maxX - area.minX) * scale) / 2;
    const oz = pad + ((size - 2 * pad) - (area.maxZ - area.minZ) * scale) / 2;
    const X = x => ox + (x - area.minX) * scale;
    const Z = z => oz + (z - area.minZ) * scale;

    pen.fillStyle = 'rgba(245, 240, 230, .16)';
    pen.strokeStyle = 'rgba(255, 255, 255, .7)';
    pen.lineWidth = 1.5;
    pen.fillRect(X(area.minX), Z(area.minZ), (area.maxX - area.minX) * scale, (area.maxZ - area.minZ) * scale);
    pen.strokeRect(X(area.minX), Z(area.minZ), (area.maxX - area.minX) * scale, (area.maxZ - area.minZ) * scale);

    if (room) {
      // Cimaises.
      pen.strokeStyle = 'rgba(255, 255, 255, .85)';
      pen.lineWidth = 3;
      for (const p of room.partitions ?? []) {
        const cx = room.position.x + p.x, cz = room.position.z + p.z, half = p.length / 2;
        pen.beginPath();
        if (p.along === 'x') { pen.moveTo(X(cx - half), Z(cz)); pen.lineTo(X(cx + half), Z(cz)); }
        else { pen.moveTo(X(cx), Z(cz - half)); pen.lineTo(X(cx), Z(cz + half)); }
        pen.stroke();
      }
      // Sens du parcours : une ligne pointillée qui relie les œuvres dans l'ordre.
      const list = ordered.find(o => o.room === room).exhibits;
      pen.setLineDash([3, 4]);
      pen.strokeStyle = 'rgba(240, 203, 130, .55)';
      pen.lineWidth = 1.2;
      pen.beginPath();
      list.forEach((e, i) => {
        const [wx, wz] = worldPosition(room, e);
        const ix = wx + Math.sin(e.rotation) * 1.4, iz = wz + Math.cos(e.rotation) * 1.4;
        if (i === 0) pen.moveTo(X(ix), Z(iz)); else pen.lineTo(X(ix), Z(iz));
      });
      pen.stroke();
      pen.setLineDash([]);
      for (const e of list) {
        const [wx, wz] = worldPosition(room, e);
        pen.beginPath();
        pen.arc(X(wx), Z(wz), 2.6, 0, Math.PI * 2);
        pen.fillStyle = seen.has(e.id) ? '#f0cb82' : 'rgba(255, 255, 255, .45)';
        pen.fill();
      }
    } else {
      // Dans le hall : les trois portes et le nom des salles.
      pen.font = '600 10px "Helvetica Neue", Inter, Arial, sans-serif';
      pen.textAlign = 'center';
      for (const r of layout.rooms) {
        const b = roomBounds(r), { side, center } = r.door;
        const dx = side === 'east' ? b.maxX : side === 'west' ? b.minX : b.minX + center;
        const dz = side === 'south' ? b.maxZ : side === 'north' ? b.minZ : b.minZ + center;
        pen.fillStyle = '#f0cb82';
        pen.fillRect(X(dx) - 4, Z(dz) - 4, 8, 8);
        pen.fillStyle = 'rgba(255, 255, 255, .9)';
        const lx = Math.min(Math.max(X(dx) + (side === 'east' ? 18 : side === 'west' ? -18 : 0), 20), size - 20);
        const lz = Math.min(Math.max(Z(dz) + (side === 'south' ? 14 : side === 'north' ? -8 : -10), 12), size - 6);
        pen.fillText(r.title, lx, lz);
      }
    }

    // Visiteur : point et cône de vision.
    const px = X(camera.x), pz = Z(camera.z);
    const dirX = Math.sin(camera.yaw), dirZ = -Math.cos(camera.yaw);
    pen.beginPath();
    pen.moveTo(px, pz);
    pen.arc(px, pz, 22, Math.atan2(dirZ, dirX) - .5, Math.atan2(dirZ, dirX) + .5);
    pen.closePath();
    pen.fillStyle = 'rgba(240, 203, 130, .28)';
    pen.fill();
    pen.beginPath();
    pen.arc(px, pz, 4.5, 0, Math.PI * 2);
    pen.fillStyle = '#ffffff';
    pen.fill();
    pen.strokeStyle = '#1d1b18';
    pen.lineWidth = 1.5;
    pen.stroke();
  }

  let lastRoomId;
  return {
    markSeen,
    update(camera) {
      const room = layout.rooms.find(r => {
        const b = roomBounds(r);
        return camera.x > b.minX && camera.x < b.maxX && camera.z > b.minZ && camera.z < b.maxZ;
      });
      if (room) {
        for (const e of room.exhibits) {
          const [wx, wz] = worldPosition(room, e);
          if (Math.hypot(camera.x - wx, camera.z - wz) < VIEW_DISTANCE) markSeen(e);
        }
      }
      const id = room?.id ?? null;
      if (id !== lastRoomId) {
        lastRoomId = id;
        refreshProgress(id);
      }
      drawMap(camera, room ? roomBounds(room) : layout.hall, room);
    },
  };
}
