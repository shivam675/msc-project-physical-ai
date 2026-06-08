const BOUNDS = {
  xMin: 0.35,
  xMax: 0.85,
  yMin: -0.35,
  yMax: 0.35,
};

export function projectPoint(point, width, height) {
  const x = ((point.x - BOUNDS.xMin) / (BOUNDS.xMax - BOUNDS.xMin)) * width;
  const y = height - ((point.y - BOUNDS.yMin) / (BOUNDS.yMax - BOUNDS.yMin)) * height;
  return { x, y };
}

export function projectObject(object, width, height) {
  return projectPoint({ x: object.position[0], y: object.position[1] }, width, height);
}

