const baseHeight = 0.65;
const shoulderHeight = 0.17;
const upperArm = 0.36;
const forearm = 0.32;

export function solveUr5Pose(target) {
  const [x, y, z] = target;
  const yaw = Math.atan2(y, x);
  const radial = Math.max(0.08, Math.hypot(x, y) - 0.08);
  const vertical = z - baseHeight - shoulderHeight;
  const reach = clamp(Math.hypot(radial, vertical), 0.12, upperArm + forearm - 0.02);
  const cosElbow = clamp((reach * reach - upperArm * upperArm - forearm * forearm) / (2 * upperArm * forearm), -1, 1);
  const elbow = Math.acos(cosElbow);
  const shoulder = Math.atan2(vertical, radial) - Math.atan2(forearm * Math.sin(elbow), upperArm + forearm * Math.cos(elbow));
  const wrist = -shoulder - elbow - Math.PI / 2;
  return {
    yaw,
    shoulder,
    elbow,
    wrist,
    points: buildPoints(yaw, shoulder, elbow, wrist),
  };
}

function buildPoints(yaw, shoulder, elbow) {
  const radial = [Math.cos(yaw), Math.sin(yaw)];
  const base = [0, 0, baseHeight];
  const shoulderPoint = [radial[0] * 0.08, radial[1] * 0.08, baseHeight + shoulderHeight];
  const elbowPoint = [
    shoulderPoint[0] + radial[0] * Math.cos(shoulder) * upperArm,
    shoulderPoint[1] + radial[1] * Math.cos(shoulder) * upperArm,
    shoulderPoint[2] + Math.sin(shoulder) * upperArm,
  ];
  const wristAngle = shoulder + elbow;
  const wristPoint = [
    elbowPoint[0] + radial[0] * Math.cos(wristAngle) * forearm,
    elbowPoint[1] + radial[1] * Math.cos(wristAngle) * forearm,
    elbowPoint[2] + Math.sin(wristAngle) * forearm,
  ];
  return [base, shoulderPoint, elbowPoint, wristPoint];
}

function clamp(value, min, max) {
  return Math.min(Math.max(value, min), max);
}
