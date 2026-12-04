import { layout, roomBounds } from './gallery.js';
import { sculpture } from './sculptures.js';

const faces = [
  [[0, 0, -1], [1, 0, 0], [0, -1, 0]],
  [[0, 0, 1], [1, 0, 0], [0, 1, 0]],
  [[0, 1, 0], [1, 0, 0], [0, 0, -1]],
  [[0, -1, 0], [1, 0, 0], [0, 0, 1]],
  [[-1, 0, 0], [0, 1, 0], [0, 0, -1]],
  [[1, 0, 0], [0, 1, 0], [0, 0, 1]],
];

function buildChunk(id, area, detail) {
  const vertices = [];
  const solids = [];
  const targets = [];
  const colors = new Map();
  const signs = [];
  const contacts = [];
  const plaster = 0;
  const stone = 1;
  const oak = 2;
  const metal = 3;
  const placard = 4;
  const greenMarble = 5;
  const brass = 6;
  const glass = 7;
  const glassVertices = [];
  let transform = null;

  function point([x, y, z], vector = false) {
    if (!transform) return [x, y, z];
    const { c, s, origin } = transform;
    const offset = vector ? [0, 0, 0] : origin;
    return [x * c + z * s + offset[0], y + offset[1], z * c - x * s + offset[2]];
  }

  function volume(center, half) {
    const extents = transform ? [
      Math.abs(transform.c) * half[0] + Math.abs(transform.s) * half[2], half[1],
      Math.abs(transform.s) * half[0] + Math.abs(transform.c) * half[2],
    ] : half;
    return bounds(point(center), extents);
  }

  function triangle(corners, normal, hex, surface = metal) {
    for (const corner of corners) vertices.push(...point(corner), ...point(normal, true), ...material(hex), 0, surface, 0, 0);
  }

  function material(hex) {
    if (!colors.has(hex)) {
      colors.set(hex, [1, 3, 5].map(offset => parseInt(hex.slice(offset, offset + 2), 16) / 255));
    }
    return colors.get(hex);
  }
  function quad(corners, normals, hex, glow = 0, surface = plaster, uv = [[0, 0], [1, 0], [1, 1], [0, 1]]) {
    const color = material(hex);
    for (const index of [0, 1, 2, 0, 2, 3]) {
      const destination = surface === glass ? glassVertices : vertices;
      destination.push(...point(corners[index]), ...point(normals[index], true), ...color, glow, surface, ...uv[index]);
    }
  }
  function box(x, y, z, width, height, depth, hex, { solid = false, glow = 0, surface = plaster } = {}) {
    const center = [x, y, z];
    const half = [width / 2, height / 2, depth / 2];
    for (const [normal, u, v] of faces) {
      const corners = [[-1, -1], [1, -1], [1, 1], [-1, 1]].map(([a, b]) =>
        center.map((value, i) => value + half[i] * (normal[i] + a * u[i] + b * v[i])));
      quad(corners, [normal, normal, normal, normal], hex, glow, surface);
    }
    if (solid) solids.push(volume(center, half));
  }
  function sign(x, y, z, width, height, title, caption, dark = false, illustration = null) {
    const index = signs.length;
    signs.push({ title, caption, dark, illustration });
    const left = index % 2;
    const top = Math.floor(index / 2);
    const uv = [[left + .002, top + .99], [left + .998, top + .99],
      [left + .998, top + .01], [left + .002, top + .01]];
    const corners = [[-1, -1], [1, -1], [1, 1], [-1, 1]].map(([a, b]) =>
      [x + a * width / 2, y + b * height / 2, z]);
    const normal = [0, 0, 1];
    quad(corners, [normal, normal, normal, normal], '#ffffff', 0, placard, uv);
  }
  function ring(x, y, z, radius, tube, tilt, hex) {
    const radialSegments = 24;
    const tubularSegments = 8;
    const grid = [];
    for (let i = 0; i <= radialSegments; i++) {
      const a = i / radialSegments * Math.PI * 2;
      const row = [];
      for (let j = 0; j <= tubularSegments; j++) {
        const b = j / tubularSegments * Math.PI * 2;
        const reach = radius + tube * Math.cos(b);
        const rotate = (u, w) => [u * Math.cos(tilt) + w * Math.sin(tilt), -u * Math.sin(tilt) + w * Math.cos(tilt)];
        const [px, pz] = rotate(reach * Math.cos(a), tube * Math.sin(b));
        const [nx, nz] = rotate(Math.cos(b) * Math.cos(a), Math.sin(b));
        row.push({
          point: [x + px, y + reach * Math.sin(a), z + pz],
          normal: [nx, Math.cos(b) * Math.sin(a), nz],
        });
      }
      grid.push(row);
    }
    for (let i = 0; i < radialSegments; i++) {
      for (let j = 0; j < tubularSegments; j++) {
        const cell = [grid[i][j], grid[i + 1][j], grid[i + 1][j + 1], grid[i][j + 1]];
        quad(cell.map(vertex => vertex.point), cell.map(vertex => vertex.normal), hex, 0, metal);
      }
    }
  }

  function orient(x, y, z, angle) {
    transform = { origin: [x, y, z], c: Math.cos(angle), s: Math.sin(angle) };
  }

  function wall(x, z, width, depth, height, color, accent) {
    const plasterTone = '#eeeae3';
    box(x, height / 2, z, width, height, depth, plasterTone, { solid: true });
    box(x, .12, z, width + .045, .24, depth + .045, '#dad5cb', { surface: stone });
  }

  function portal(x, z, angle, width, height, title, caption) {
    orient(x, 0, z, angle);
    const radius = width / 2;
    const spring = height - radius;
    const top = height + .6;
    const halfDepth = .27;
    for (const side of [-1, 1]) {
      box(side * (radius + .16), top / 2, 0, .32, top, halfDepth * 2, '#ede9e2', { solid: true });
      box(side * (radius + .16), .19, 0, .37, .38, .60, '#dedbd3', { surface: stone });
    }
    for (let i = 0; i < 40; i++) {
      const a = i * Math.PI / 40, b = (i + 1) * Math.PI / 40;
      const ax = Math.cos(a) * radius, ay = spring + Math.sin(a) * radius;
      const bx = Math.cos(b) * radius, by = spring + Math.sin(b) * radius;
      for (const side of [-1, 1]) {
        const depth = side * halfDepth, n = [0, 0, side];
        quad([[ax, ay, depth], [bx, by, depth], [bx, top, depth], [ax, top, depth]],
          [n,n,n,n], '#ede9e2');
      }
      const na = [-Math.cos(a), -Math.sin(a), 0], nb = [-Math.cos(b), -Math.sin(b), 0];
      quad([[ax,ay,-halfDepth],[bx,by,-halfDepth],[bx,by,halfDepth],[ax,ay,halfDepth]],
        [na,nb,nb,na], '#e3ded5');
    }
    sign(0, height + .30, halfDepth + .012, width * .8, .38, title, caption);
    transform = null;
  }

  function floorAndCeiling() {
    const { minX, maxX, minZ, maxZ, height } = area;
    const w = maxX - minX, d = maxZ - minZ;
    const x = (minX + maxX) / 2, z = (minZ + maxZ) / 2;
    box(x, -.10, z, w, .20, d, '#e1dcd1', { surface: stone });
    box(x, height + .055, z, w, .11, d, '#aaa9a5');
    const nx = Math.ceil(w / 3), nz = Math.ceil(d / 3);
    const sx = w / nx, sz = d / nz;
    for (let i = 0; i < nx; i++) {
      for (let j = 0; j < nz; j++) {
        const px = minX + (i + .5) * sx, pz = minZ + (j + .5) * sz;
        box(px, height - .035, pz, sx - .055, .065, sz - .055, '#f2f0ec');
        if (i % 2 === 0) box(px + sx / 2, height - .022, pz, .026, .016, sz - .07, '#fff8e9', { glow: .65 });
      }
    }
  }

  function bench(x, z) {
    box(x, .50, z, 1.8, .14, .44, '#70503c', { surface: oak, solid: true });
    for (const side of [-1, 1]) box(x + side * .67, .23, z, .15, .46, .32, '#524637', { surface: metal });
    contacts.push({ x, z, width: 1.8, depth: .44 });
  }

  function display(exhibit, room) {
    const { width: w, depth: d } = exhibit.dimensions;
    const { x, y, z } = exhibit.position;
    orient(room.position.x + x, y, room.position.z + z, exhibit.rotation);
    const accent = room.colors.accent;
    const title = exhibit.title;
    const caption = exhibit.year + (exhibit.importance === 4 ? ' • PIÈCE MAÎTRESSE' : '');
    if (exhibit.furniture === 'tableau') {
      const h = exhibit.dimensions.height * .69;
      box(0, .18, 0, w, h, .16, '#ae8850', { surface: brass, solid: true });
      box(0, .18, .081, w - .12, h - .12, .029, '#3c3029', { surface: oak });
      sign(0, .18, .108, w - .25, h - .24, title, caption, true, { model: exhibit.model, accent,
        image: exhibit.image, aspect: (w - .25) / (h - .24) });
      sign(0, -.54 - (h - .9) / 2, .15, w * .80, .24, title, caption);
      targets.push({ exhibit, bounds: volume([0, .08, .02], [w / 2 + .035, h / 2 + .25, .16]) });
    } else {
      const suspended = exhibit.furniture === 'suspendue';
      const main = exhibit.importance === 4;
      const showcase = exhibit.furniture.startsWith('vitrine');
      const plinthDepth = suspended ? .78 : d;
      const plinthWidth = suspended ? 2.45 : w;
      const top = suspended ? .72 : main ? .79 : .94;
      const base = suspended ? -y : 0;
      const oldSolids = solids.length;
      box(0, base + .08, 0, plinthWidth, .16, plinthDepth, '#e6e4dd', { solid: true });
      box(0, base + top / 2, 0, plinthWidth - .10, top - .15, plinthDepth - .10, '#eeede8', { surface: oak });
      box(0, base + top, 0, plinthWidth + .02, .10, plinthDepth + .02, '#f4f3ee', { surface: stone });
      box(0, base + top - .07, 0, plinthWidth + .01, .034, plinthDepth + .01, '#be9e64', { surface: brass });
      sign(0, base + top - .30, plinthDepth / 2 + .018, plinthWidth * .77, .35, title, caption, true);
      if (showcase) {
        const h = main ? 1.02 : .76;
        // Thin planes pick up the gallery lighting from either side.
        const alphaGlass = '#a0bab3';
        const halfW = w / 2 - .09, halfD = d / 2 - .09, low = top + .053, high = top + h;
        const faceGlass = (corners, normal) =>
          quad(corners, [normal, normal, normal, normal], alphaGlass, 0, glass);
        for (const sign of [-1, 1]) {
          const gx = halfW * sign, gz = halfD * sign;
          faceGlass([[-halfW, low, gz], [halfW, low, gz], [halfW, high, gz], [-halfW, high, gz]], [0, 0, sign]);
          faceGlass([[gx, low, -halfD], [gx, low, halfD], [gx, high, halfD], [gx, high, -halfD]], [sign, 0, 0]);
        }
        faceGlass([[-halfW, high, -halfD], [halfW, high, -halfD], [halfW, high, halfD], [-halfW, high, halfD]], [0, 1, 0]);
        for (const side of [-1, 1]) {
          for (const edge of [-1, 1]) {
            box(side * (w / 2 - .08), top + h / 2, edge * (d / 2 - .085), .026, h, .026, '#b89e75', { surface: brass });
          }
          box(0, top + h, side * (d / 2 - .085), w - .13, .025, .025, '#b89e75', { surface: brass });
          box(side * (w / 2 - .08), top + h, 0, .025, .025, d - .145, '#b89e75', { surface: brass });
        }
      }
      const scale = main ? (exhibit.model === 'scroll' ? 1.7 : 2.15) : exhibit.importance === 3 ? 1.05 : .66;
      const objectY = suspended ? 0 : top + .22;
      sculpture({ box, ring, triangle }, exhibit.model, objectY, scale, accent, exhibit.id);
      if (suspended) {
        const cable = room.dimensions.height - y - .12;
        for (const dx of [-1.25, 1.25]) box(dx, (cable + .34) / 2, 0, .025, cable - .34, .025, '#534a3c', { surface: metal });
      }
      const minY = base + .25, maxY = suspended ? 1.34 : Math.max(1.7, objectY + scale * 1.05);
      targets.push({ exhibit, bounds: volume([0, (maxY + minY) / 2, 0],
        [w / 2 + .09, (maxY - minY) / 2, plinthDepth / 2 + .12]) });
      const contact = volume([0, 0, 0], [plinthWidth / 2, 0, plinthDepth / 2]);
      contacts.push({ x: room.position.x + x, z: room.position.z + z,
        width: contact.max[0] - contact.min[0], depth: contact.max[2] - contact.min[2] });
      for (const item of solids.slice(oldSolids)) {
        item.exhibit = exhibit;
        item.max[1] = top + (suspended ? .06 : .9);
      }
    }
    transform = null;
  }

  const { minX, maxX, minZ, maxZ, height } = area;
  const w = maxX - minX, d = maxZ - minZ, x = (minX + maxX) / 2, z = (minZ + maxZ) / 2;
  const thickness = .24;
  if (detail) {
    const { colors, door } = detail;
    floorAndCeiling();
    wall(x, minZ, w, thickness, height, colors.wall, colors.accent);
    wall(x, maxZ, w, thickness, height, colors.wall, colors.accent);
    const doorX = door.side === 'west' ? minX : maxX;
    const outerX = door.side === 'west' ? maxX : minX;
    wall(outerX, z, thickness, d, height, colors.wall, colors.accent);
    box(doorX, (height + door.height + .60) / 2, z, thickness, height - door.height - .60, door.width + .12, '#eeeae3');
    for (const exhibit of detail.exhibits) display(exhibit, detail);
    if (id === 'univers') {
      for (let i = 0; i < 114; i++) {
        const sx = minX + .45 + ((i * 97) % 521) / 521 * (w - .9);
        const sz = minZ + .45 + ((i * 149) % 499) / 499 * (d - .9);
        const size = i % 9 === 0 ? .071 : .030;
        box(sx, height - .009, sz, size, .018, size, '#e3dcbd', { glow: .65 });
      }
    }
    orient(doorX + (door.side === 'west' ? .19 : -.19), 0, z, door.side === 'west' ? Math.PI / 2 : -Math.PI / 2);
    sign(0, 3.48, .105, 2.25, .31, 'Galerie centrale', 'RETOUR', true);
    transform = null;
  } else {
    floorAndCeiling();
    const tone = '#d9cdb7', accent = '#b99869';
    if (id === 'corridor') {
      for (const side of [-1, 1]) {
        const edge = side === -1 ? minX : maxX;
        const doors = layout.rooms.filter(room => room.door.side === (side === -1 ? 'east' : 'west'))
          .sort((a, b) => a.position.z - b.position.z);
        let cursor = minZ;
        for (const room of doors) {
          const center = room.position.z + room.door.center;
          const start = center - room.door.width / 2;
          wall(edge, (cursor + start) / 2, thickness, start - cursor, height, tone, accent);
          portal(edge, center, -side * Math.PI / 2, room.door.width, room.door.height,
            room.title, 'SALLE ' + String(layout.rooms.indexOf(room) + 1).padStart(2, '0'));
          cursor = center + room.door.width / 2;
        }
        wall(edge, (cursor + maxZ) / 2, thickness, maxZ - cursor, height, tone, accent);
      }
    } else {
      const hall = id === 'hall';
      const openZ = hall ? minZ : maxZ;
      const closedZ = hall ? maxZ : minZ;
      for (const side of [-1, 1]) {
        wall(side * w / 2, z, thickness, d, height, tone, accent);
        wall(side * (w / 2 + 2.25) / 2, openZ, w / 2 - 2.25, thickness, height, tone, accent);
      }
      portal(0, openZ, hall ? 0 : Math.PI, 4.5, 3.75, hall ? 'Les réussites de l’Humanité' : 'Vers la salle du présent', hall ? layout.period : 'FIN DE L’AILE HISTORIQUE');
      box(0, 4.75, openZ, 4.5, 1, thickness, tone);
      wall(0, closedZ, w, thickness, height, tone, accent);
      if (hall) {
        bench(-3.9, 5);
        bench(3.9, 5);
        orient(-5.31, 0, 5, Math.PI / 2);
        sign(0, 2.05, 0, 3.75, 1.18, 'Huit salles à explorer', 'AILE HISTORIQUE • 2006–2025');
      } else {
        box(0, 1.88, closedZ + .17, 3.8, 3.76, .27, '#634d3e', { surface: oak });
        box(0, 1.79, closedZ + .32, .036, 3.12, .018, '#ba9560', { surface: brass });
        for (const side of [-1, 1]) box(side * .18, 1.62, closedZ + .36, .053, .28, .09, '#c8a05d', { surface: brass });
        sign(0, 4.29, closedZ + .16, 3.6, .66, 'La salle du présent', 'AU-DELÀ DE L’AILE HISTORIQUE');
      }
    }
  }
  const verticesAll = new Float32Array(vertices.length + glassVertices.length);
  verticesAll.set(vertices);
  verticesAll.set(glassVertices, vertices.length);
  return { id, area, vertices: verticesAll, opaqueCount: vertices.length / 13, solids, targets, signs, contacts,
    light: detail?.lighting ?? { height: height - .65, ambient: .82 } };
}

export function createScene() {
  const publicAreas = [
    ['hall', layout.hall], ['corridor', layout.spine], ['transition', layout.transition],
  ].map(([id, area]) => buildChunk(id, area));
  const rooms = new Map();
  return {
    nearby(z) {
      const active = publicAreas.slice();
      for (const room of layout.rooms) {
        const area = roomBounds(room);
        const near = z >= area.minZ - 8 && z <= area.maxZ + 8;
        if (near && !rooms.has(room.id)) rooms.set(room.id, buildChunk(room.id, area, room));
        if (near) active.push(rooms.get(room.id));
        else rooms.delete(room.id);
      }
      return active;
    },
  };
}

function bounds(center, half) {
  return {
    min: center.map((value, i) => value - half[i]),
    max: center.map((value, i) => value + half[i]),
  };
}

export function intersectsPlayer(x, z, solids, radius = .28) {
  return solids.some(({ min, max }) => {
    const dx = x - Math.max(min[0], Math.min(max[0], x));
    const dz = z - Math.max(min[2], Math.min(max[2], z));
    return dx * dx + dz * dz < radius * radius;
  });
}

export function rayDistance(origin, direction, { min, max }) {
  let near = 0;
  let far = Infinity;
  for (let axis = 0; axis < 3; axis++) {
    if (Math.abs(direction[axis]) < 1e-8) {
      if (origin[axis] < min[axis] || origin[axis] > max[axis]) return Infinity;
      continue;
    }
    const a = (min[axis] - origin[axis]) / direction[axis];
    const b = (max[axis] - origin[axis]) / direction[axis];
    near = Math.max(near, Math.min(a, b));
    far = Math.min(far, Math.max(a, b));
    if (near > far) return Infinity;
  }
  return near;
}

export function inspectRay(origin, direction, scene, reach = 4) {
  let nearest = null;
  let limit = reach;
  for (const { exhibit, bounds } of scene.targets) {
    const distance = rayDistance(origin, direction, bounds);
    if (distance < limit) {
      nearest = exhibit;
      limit = distance;
    }
  }
  if (nearest && scene.solids.some(solid => nearest !== solid.exhibit && rayDistance(origin, direction, solid) + .002 < limit)) return null;
  return nearest;
}
