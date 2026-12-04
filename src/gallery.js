const response = await fetch(new URL('../museum-layout.json', import.meta.url));
if (!response.ok) throw new Error('Le plan du musée est indisponible.');
export const layout = await response.json();
export const { entrance, rooms } = layout;
export const exhibits = rooms.flatMap(room => room.exhibits);

export function roomBounds(room) {
  const { position, dimensions } = room;
  return { minX: position.x, maxX: position.x + dimensions.width,
    minZ: position.z, maxZ: position.z + dimensions.depth, height: dimensions.height };
}

export function locationAt(x, z) {
  const current = rooms.find(room => {
    const { minX, maxX, minZ, maxZ } = roomBounds(room);
    return x > minX && x < maxX && z > minZ && z < maxZ;
  });
  return current ?? layout.hall;
}

export function roomEntrance(room) {
  const area = roomBounds(room);
  const { side, center } = room.door;
  if (side === 'south') return { x: area.minX + center, z: area.maxZ - 1.6, yaw: 0, pitch: .02 };
  if (side === 'north') return { x: area.minX + center, z: area.minZ + 1.6, yaw: Math.PI, pitch: .02 };
  const westDoor = side === 'west';
  return { x: westDoor ? area.minX + 1.6 : area.maxX - 1.6,
    z: area.minZ + center,
    yaw: westDoor ? Math.PI / 2 : -Math.PI / 2, pitch: .02 };
}
