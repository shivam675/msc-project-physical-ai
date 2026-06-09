import { useEffect, useMemo, useRef, useState } from "react";
import { Canvas, useFrame, useThree } from "@react-three/fiber";
import { ContactShadows, Environment, Grid, Html, Line, OrbitControls } from "@react-three/drei";
import { BallCollider, CuboidCollider, CylinderCollider, Physics, RigidBody } from "@react-three/rapier";
import * as THREE from "three";
import URDFLoader from "urdf-loader";

import { solveUr5Pose } from "../utils/robotKinematics.js";
import { isValidPosition, table, worldToThree } from "../utils/sceneState.js";

const objectColors = {
  red: "#dc3d42",
  blue: "#2f80ff",
  green: "#35c47d",
  yellow: "#ffd166",
  purple: "#9b6dff",
};

const FLOOR_Y = 0.015;
const defaultCinematicLights = {
  key: true,
  rim: true,
  fill: true,
  glow: true,
};

const ur5JointNames = {
  pan: "shoulder_pan_joint",
  shoulder: "shoulder_lift_joint",
  elbow: "elbow_joint",
  wrist1: "wrist_1_joint",
  wrist2: "wrist_2_joint",
  wrist3: "wrist_3_joint",
};

export function RobotScene({
  objects,
  plan,
  activeStepIndex,
  endEffector,
  gripperOpen,
  jointPositions = {},
  selectedObjectId,
  onSelectObject,
  cameraView,
  onCameraView,
  cinematicLights = defaultCinematicLights,
  debugEnabled = false,
  debugState = null,
}) {
  return (
    <div className="scene-shell">
      <Canvas shadows dpr={[1, 1.75]} camera={{ position: [1.65, 1.42, 1.35], fov: 48, near: 0.01, far: 20 }}>
        <color attach="background" args={["#080d12"]} />
        <CameraRig view={cameraView} />
        <ambientLight intensity={0.32} />
        <hemisphereLight args={["#d9efff", "#101820", 0.34]} />
        <directionalLight position={[0.1, 2.4, 1.8]} intensity={0.72} castShadow shadow-mapSize={[1024, 1024]} />
        <CinematicLightRig lights={cinematicLights} />
        <Physics gravity={[0, -9.81, 0]} paused>
          <Workcell />
          <RealRobotArm target={endEffector} gripperOpen={gripperOpen} jointPositions={jointPositions} />
          <PathRibbon path={plan?.path_preview || []} activeStepIndex={activeStepIndex} />
          {objects.filter((object) => isValidPosition(object.position)).map((object) => (
            <SceneObject key={object.id} object={object} selected={selectedObjectId === object.id} onSelectObject={onSelectObject} />
          ))}
        </Physics>
        {debugEnabled && <IkDebugOverlay debugState={debugState} activeStepIndex={activeStepIndex} />}
        <Grid
          position={[0.62, table.z - table.thickness / 2 - 0.004, 0]}
          args={[1.35, 1.05]}
          cellSize={0.05}
          cellThickness={0.35}
          cellColor="#2e4050"
          sectionSize={0.25}
          sectionThickness={0.8}
          sectionColor="#53697a"
          fadeDistance={2}
        />
        <ContactShadows position={[0, table.z - table.thickness / 2 + 0.005, 0]} opacity={0.38} scale={2.2} blur={2.4} />
        <Environment preset="city" />
      </Canvas>
      <div className="scene-toolbar">
        <button className={cameraView === "main" ? "active" : ""} onClick={() => onCameraView("main")}>Main</button>
        <button className={cameraView === "top" ? "active" : ""} onClick={() => onCameraView("top")}>Top</button>
        {debugEnabled && (
          <strong className={debugState?.collision_pairs?.length ? "debug-error" : ""}>
            IK {formatMeters(debugState?.ik_error)}
          </strong>
        )}
        <span>Drag orbit, right-drag pan, wheel zoom</span>
      </div>
    </div>
  );
}

function IkDebugOverlay({ debugState, activeStepIndex }) {
  const target = isValidPosition(debugState?.ik_target) ? worldToThree(debugState.ik_target) : null;
  const endEffector = isValidPosition(debugState?.robot?.end_effector_position) ? worldToThree(debugState.robot.end_effector_position) : null;
  const linePoints = target && endEffector ? [target, endEffector] : [];
  const hasCollision = Boolean(debugState?.collision_pairs?.length);
  return (
    <group>
      {target && (
        <mesh position={target}>
          <sphereGeometry args={[0.018, 20, 14]} />
          <meshBasicMaterial color="#2f80ff" toneMapped={false} />
        </mesh>
      )}
      {endEffector && (
        <mesh position={endEffector}>
          <sphereGeometry args={[0.016, 20, 14]} />
          <meshBasicMaterial color={hasCollision ? "#ff5a5f" : "#35c47d"} toneMapped={false} />
        </mesh>
      )}
      {linePoints.length === 2 && (
        <Line points={linePoints} color={hasCollision ? "#ff5a5f" : "#ffffff"} lineWidth={2} />
      )}
      <DebugHud debugState={debugState} activeStepIndex={activeStepIndex} />
    </group>
  );
}

function DebugHud({ debugState, activeStepIndex }) {
  return (
    <Html position={[0.06, 1.18, -0.58]} transform={false}>
      <div className={`ik-debug-hud ${debugState?.collision_pairs?.length ? "error" : ""}`}>
        <span>Step {activeStepIndex ?? "-"}</span>
        <span>IK {formatMeters(debugState?.ik_error)}</span>
        <span>{debugState?.collision_pairs?.length ? `Collision ${debugState.collision_pairs[0].join(" / ")}` : "Clear"}</span>
      </div>
    </Html>
  );
}

function formatMeters(value) {
  return Number.isFinite(Number(value)) ? `${(Number(value) * 100).toFixed(1)} cm` : "-";
}

function CinematicLightRig({ lights }) {
  return (
    <group>
      {lights.key && (
        <directionalLight
          position={[-0.24, 1.55, 0.86]}
          color="#ffd1a1"
          intensity={1.85}
          castShadow
          shadow-bias={-0.0001}
          shadow-mapSize={[1024, 1024]}
        />
      )}
      {lights.rim && (
        <directionalLight
          position={[1.28, 1.18, -0.82]}
          color="#8fd7ff"
          intensity={1.42}
          castShadow
          shadow-bias={-0.0001}
          shadow-mapSize={[1024, 1024]}
        />
      )}
      {lights.fill && (
        <pointLight position={[0.15, 0.74, -0.74]} color="#b49dff" intensity={1.18} distance={2.3} decay={1.85} />
      )}
      {lights.glow && (
        <>
          <pointLight position={[0.88, table.z + 0.045, 0.52]} color="#9df5d7" intensity={1.75} distance={1.18} decay={1.8} />
          <pointLight position={[0.2, table.z + 0.045, -0.5]} color="#ffd166" intensity={1.05} distance={1} decay={1.7} />
        </>
      )}
      <LightBeacon active={lights.key} position={[-0.24, 1.55, 0.86]} color="#ffd1a1" rotation={[0.75, 0.2, 0.3]} />
      <LightBeacon active={lights.rim} position={[1.28, 1.18, -0.82]} color="#8fd7ff" rotation={[0.9, -0.85, 0.2]} />
      <LightBeacon active={lights.fill} position={[0.15, 0.74, -0.74]} color="#b49dff" radius={0.018} />
      <LightBeacon active={lights.glow} position={[0.88, table.z + 0.055, 0.52]} color="#9df5d7" radius={0.014} />
      <LightBeacon active={lights.glow} position={[0.2, table.z + 0.055, -0.5]} color="#ffd166" radius={0.012} />
    </group>
  );
}

function LightBeacon({ active, position, color, radius = 0.022, rotation = [0, 0, 0] }) {
  if (!active) return null;
  return (
    <group position={position} rotation={rotation}>
      <mesh>
        <sphereGeometry args={[radius, 18, 12]} />
        <meshBasicMaterial color={color} toneMapped={false} />
      </mesh>
      <mesh>
        <ringGeometry args={[radius * 1.45, radius * 1.9, 28]} />
        <meshBasicMaterial color={color} transparent opacity={0.32} side={THREE.DoubleSide} toneMapped={false} />
      </mesh>
    </group>
  );
}

function CameraRig({ view }) {
  const controlsRef = useRef();
  const { camera } = useThree();
  useEffect(() => {
    const target = new THREE.Vector3(0.58, 0.72, 0);
    if (view === "top") {
      camera.position.set(0.62, 2.55, 0.001);
      camera.fov = 38;
    } else {
      camera.position.set(1.65, 1.42, 1.35);
      camera.fov = 48;
    }
    camera.lookAt(target);
    camera.updateProjectionMatrix();
    if (controlsRef.current) {
      controlsRef.current.target.copy(target);
      controlsRef.current.update();
    }
  }, [camera, view]);
  return (
    <OrbitControls
      ref={controlsRef}
      makeDefault
      target={[0.58, 0.72, 0]}
      enableDamping
      dampingFactor={0.08}
      minDistance={0.35}
      maxDistance={2.7}
      minPolarAngle={0.04}
      maxPolarAngle={Math.PI / 2.05}
      mouseButtons={{
        LEFT: THREE.MOUSE.ROTATE,
        MIDDLE: THREE.MOUSE.DOLLY,
        RIGHT: THREE.MOUSE.PAN,
      }}
    />
  );
}

function Workcell() {
  const width = table.xMax - table.xMin;
  const depth = table.yMax - table.yMin;
  const centerX = (table.xMin + table.xMax) / 2;
  const centerY = (table.yMin + table.yMax) / 2;
  return (
    <group>
      <RigidBody type="fixed">
        <mesh position={[centerX, table.z - table.thickness / 2, -centerY]} receiveShadow>
          <boxGeometry args={[width, table.thickness, depth]} />
          <meshStandardMaterial color="#263441" roughness={0.7} metalness={0.08} />
        </mesh>
        <CuboidCollider args={[width / 2, table.thickness / 2, depth / 2]} position={[centerX, table.z - table.thickness / 2, -centerY]} />
      </RigidBody>
      <mesh position={[0, table.z / 2 - 0.05, 0]} receiveShadow>
        <cylinderGeometry args={[0.12, 0.16, table.z - 0.1, 40]} />
        <meshStandardMaterial color="#151d25" metalness={0.35} roughness={0.5} />
      </mesh>
      <mesh position={[0.72, FLOOR_Y, 0]} receiveShadow>
        <boxGeometry args={[1.55, 0.018, 1.35]} />
        <meshStandardMaterial color="#111820" roughness={0.82} metalness={0.05} />
      </mesh>
    </group>
  );
}

function SceneObject({ object, selected, onSelectObject }) {
  const [x, y, z] = worldToThree(object.position);
  const color = objectColors[object.color] || "#cbd5e1";
  const scale = selected ? 1.08 : 1;
  return (
    <RigidBody type="kinematicPosition" position={[x, y, z]} colliders={false}>
      <group scale={scale} onClick={(event) => { event.stopPropagation(); onSelectObject(object.id); }}>
        {object.type === "cylinder" ? (
          <>
            <mesh castShadow receiveShadow>
              <cylinderGeometry args={[object.size[0] / 2, object.size[0] / 2, object.size[2], 48]} />
              <meshStandardMaterial color={color} roughness={0.5} metalness={0.08} />
            </mesh>
            <CylinderCollider args={[object.size[2] / 2, object.size[0] / 2]} />
          </>
        ) : object.type === "sphere" ? (
          <>
            <mesh castShadow receiveShadow>
              <sphereGeometry args={[object.size[0] / 2, 40, 24]} />
              <meshStandardMaterial color={color} roughness={0.48} metalness={0.08} />
            </mesh>
            <BallCollider args={[object.size[0] / 2]} />
          </>
        ) : (
          <>
            <mesh castShadow receiveShadow>
              <boxGeometry args={[object.size[0], object.size[2], object.size[1]]} />
              <meshStandardMaterial color={color} roughness={0.52} metalness={0.07} />
            </mesh>
            <CuboidCollider args={[object.size[0] / 2, object.size[2] / 2, object.size[1] / 2]} />
          </>
        )}
        {selected && (
          <mesh position={[0, object.size[2] / 2 + 0.012, 0]}>
            <torusGeometry args={[Math.max(object.size[0], object.size[1]) * 0.62, 0.004, 8, 48]} />
            <meshBasicMaterial color="#ffffff" />
          </mesh>
        )}
      </group>
    </RigidBody>
  );
}

function RealRobotArm({ target, gripperOpen, jointPositions }) {
  const [robot, setRobot] = useState(null);
  const [gripper, setGripper] = useState(null);
  const [gripperMounted, setGripperMounted] = useState(false);
  const [loadFailed, setLoadFailed] = useState(false);
  const pose = useMemo(() => solveUr5Pose(target), [target]);
  const eef = worldToThree(target);

  useEffect(() => {
    let cancelled = false;
    const loader = new URDFLoader();
    loader.packages = {
      ur_description: "/robotic_parts/ur_description",
      robotiq_2f_85_gripper_visualization: "/robotic_parts/robotiq_2f_85_gripper_visualization",
    };
    loader.parseCollision = false;
    loader.load(
      "/robotic_parts/ur_description/urdf/ur5.urdf",
      (model) => {
        if (cancelled) return;
        model.traverse((node) => {
          node.castShadow = true;
          node.receiveShadow = true;
        });
        setRobot(model);
      },
      undefined,
      () => {
        if (!cancelled) setLoadFailed(true);
      },
    );
    loader.load(
      "/robotic_parts/robotiq_2f_85_gripper_visualization/urdf/robotiq_arg2f_85_model.urdf",
      (model) => {
        if (cancelled) return;
        model.traverse((node) => {
          node.castShadow = true;
          node.receiveShadow = true;
        });
        setGripper(model);
      },
      undefined,
      () => {
        if (!cancelled) setGripperMounted(false);
      },
    );
    return () => {
      cancelled = true;
    };
  }, []);

  useEffect(() => {
    if (!robot || !gripper) {
      setGripperMounted(false);
      return;
    }
    const mount = findRobotLink(robot, "tool0") || findRobotLink(robot, "flange");
    if (!mount) {
      setGripperMounted(false);
      return;
    }

    mount.add(gripper);
    gripper.position.set(0, 0, 0);
    gripper.rotation.set(0, 0, 0);
    gripper.scale.set(1, 1, 1);
    setGripperMounted(true);

    return () => {
      mount.remove(gripper);
    };
  }, [gripper, robot]);

  useEffect(() => {
    if (!robot?.joints) return;
    if (jointPositions && Object.keys(jointPositions).length > 0) {
      for (const [jointName, value] of Object.entries(jointPositions)) {
        setJoint(robot, jointName, value);
      }
      return;
    }
    setJoint(robot, ur5JointNames.pan, pose.yaw);
    setJoint(robot, ur5JointNames.shoulder, pose.shoulder - 0.58);
    setJoint(robot, ur5JointNames.elbow, pose.elbow - 0.65);
    setJoint(robot, ur5JointNames.wrist1, pose.wrist + 1.95);
    setJoint(robot, ur5JointNames.wrist2, -Math.PI / 2);
    setJoint(robot, ur5JointNames.wrist3, 0);
  }, [jointPositions, pose, robot]);

  useEffect(() => {
    if (!gripper?.joints) return;
    setJoint(gripper, "finger_joint", gripperOpen ? 0.04 : 0.72);
  }, [gripper, gripperOpen]);

  if (loadFailed || !robot) {
    return <ProceduralRobotArm target={target} gripperOpen={gripperOpen} />;
  }

  return (
    <group>
      <primitive object={robot} position={[0, table.z, 0]} rotation={[-Math.PI / 2, 0, 0]} scale={1} />
      {!gripperMounted && (
        <Gripper position={eef} yaw={pose.yaw} open={gripperOpen} />
      )}
    </group>
  );
}

function findRobotLink(robot, name) {
  return robot.links?.[name] || robot.getObjectByName?.(name) || null;
}

function setJoint(robot, jointName, value) {
  const joint = robot.joints?.[jointName];
  if (joint?.setJointValue) {
    joint.setJointValue(value);
  }
}

function ProceduralRobotArm({ target, gripperOpen }) {
  const pose = useMemo(() => solveUr5Pose(target), [target]);
  const points = pose.points.map(worldToThree);
  const eef = worldToThree(target);
  return (
    <group>
      <JointSphere position={points[0]} radius={0.06} color="#536477" />
      <JointSphere position={points[1]} radius={0.045} color="#718096" />
      <ArmLink start={points[0]} end={points[1]} radius={0.035} />
      <ArmLink start={points[1]} end={points[2]} radius={0.028} />
      <JointSphere position={points[2]} radius={0.038} color="#718096" />
      <ArmLink start={points[2]} end={points[3]} radius={0.024} />
      <JointSphere position={points[3]} radius={0.032} color="#9aaabc" />
      <Gripper position={eef} yaw={pose.yaw} open={gripperOpen} />
    </group>
  );
}

function ArmLink({ start, end, radius }) {
  const ref = useRef();
  const data = useMemo(() => {
    const a = new THREE.Vector3(...start);
    const b = new THREE.Vector3(...end);
    const mid = a.clone().add(b).multiplyScalar(0.5);
    const length = a.distanceTo(b);
    const quat = new THREE.Quaternion().setFromUnitVectors(new THREE.Vector3(0, 1, 0), b.clone().sub(a).normalize());
    return { mid, length, quat };
  }, [start, end]);
  useFrame(() => {
    if (!ref.current) return;
    ref.current.position.copy(data.mid);
    ref.current.quaternion.copy(data.quat);
  });
  return (
    <mesh ref={ref} castShadow>
      <cylinderGeometry args={[radius, radius, data.length, 28]} />
      <meshStandardMaterial color="#d7e1ea" metalness={0.42} roughness={0.32} />
    </mesh>
  );
}

function JointSphere({ position, radius, color }) {
  return (
    <mesh position={position} castShadow>
      <sphereGeometry args={[radius, 32, 18]} />
      <meshStandardMaterial color={color} metalness={0.35} roughness={0.38} />
    </mesh>
  );
}

function Gripper({ position, yaw, open }) {
  const spread = open ? 0.04 : 0.018;
  return (
    <group position={position} rotation={[0, -yaw, 0]}>
      <mesh castShadow>
        <boxGeometry args={[0.08, 0.025, 0.035]} />
        <meshStandardMaterial color="#1f6feb" metalness={0.25} roughness={0.4} />
      </mesh>
      <mesh position={[spread, -0.055, 0]} castShadow>
        <boxGeometry args={[0.012, 0.09, 0.018]} />
        <meshStandardMaterial color="#dce7ef" metalness={0.3} roughness={0.32} />
      </mesh>
      <mesh position={[-spread, -0.055, 0]} castShadow>
        <boxGeometry args={[0.012, 0.09, 0.018]} />
        <meshStandardMaterial color="#dce7ef" metalness={0.3} roughness={0.32} />
      </mesh>
    </group>
  );
}

function PathRibbon({ path, activeStepIndex }) {
  const points = path.map((point) => worldToThree([point.x, point.y, point.z]));
  if (points.length < 2) return null;
  return (
    <group>
      <Line points={points} color="#ffd166" lineWidth={2} dashed dashSize={0.035} gapSize={0.035} />
      {points.map((point, index) => (
        <mesh key={`${point.join("-")}-${index}`} position={point}>
          <sphereGeometry args={[index === activeStepIndex ? 0.018 : 0.013, 16, 10]} />
          <meshBasicMaterial color={index === activeStepIndex ? "#ffffff" : "#ffd166"} />
        </mesh>
      ))}
    </group>
  );
}
