export const table = {
  xMin: 0.35,
  xMax: 0.85,
  yMin: -0.35,
  yMax: 0.35,
  z: 0.65,
  thickness: 0.08,
};

export const homeEndEffector = [0.42, 0, 0.96];

export function worldToThree(position) {
  if (!isValidPosition(position)) return [0, 0, 0];
  return [position[0], position[2], -position[1]];
}

export function threeToWorld(position) {
  if (!isValidPosition(position)) return [0, 0, 0];
  return [position[0], -position[2], position[1]];
}

export function updateObjectPosition(objects, objectId, position) {
  if (!isValidPosition(position)) return objects;
  return objects.map((object) => (object.id === objectId ? { ...object, position } : object));
}

export function randomizeObjects(objects) {
  const used = [];
  return objects.map((object) => {
    const [x, y] = sampleTablePosition(used);
    used.push([x, y]);
    return { ...object, position: [x, y, table.z + object.size[2] / 2], orientation: [0, 0, 0, 1] };
  });
}

function sampleTablePosition(used) {
  for (let i = 0; i < 80; i += 1) {
    const x = table.xMin + 0.05 + Math.random() * (table.xMax - table.xMin - 0.1);
    const y = table.yMin + 0.05 + Math.random() * (table.yMax - table.yMin - 0.1);
    if (used.every((point) => Math.hypot(point[0] - x, point[1] - y) >= 0.12)) {
      return [x, y];
    }
  }
  return [0.55 + Math.random() * 0.2, -0.2 + Math.random() * 0.4];
}

export function formatPosition(position) {
  if (!isValidPosition(position)) return "-";
  return position.map((value) => value.toFixed(2)).join(", ");
}

export function isValidPosition(position) {
  return Array.isArray(position) && position.length >= 3 && position.every((value) => Number.isFinite(Number(value)));
}
