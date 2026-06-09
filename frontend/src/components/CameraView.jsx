import { ArrowDown, ArrowLeft, ArrowRight, ArrowUp, Camera, RotateCcw, View, ZoomIn, ZoomOut } from "lucide-react";

export function CameraView({ cameraView, setCameraView, cameraPose, setCameraPose }) {
  const streamUrl = `/api/camera/stream?${new URLSearchParams({
    view: cameraView,
    yaw: cameraPose.yaw,
    pitch: cameraPose.pitch,
    distance: cameraPose.distance,
    target_x: cameraPose.targetX,
    target_y: cameraPose.targetY,
    target_z: cameraPose.targetZ,
    fov: cameraPose.fov,
  }).toString()}`;

  function updatePose(patch) {
    setCameraPose((pose) => ({ ...pose, ...patch }));
  }

  function nudge(dx, dy, dz = 0) {
    setCameraPose((pose) => ({
      ...pose,
      targetX: clamp(pose.targetX + dx, 0.1, 1.1),
      targetY: clamp(pose.targetY + dy, -0.7, 0.7),
      targetZ: clamp(pose.targetZ + dz, 0.45, 1.2),
    }));
  }

  return (
    <div className="panel camera-panel">
      <div className="panel-header">
        <div className="title-row">
          <Camera size={18} />
          <h2>Robot Camera</h2>
        </div>
        <div className="segmented" aria-label="Camera view">
          <button className={cameraView === "main" ? "active" : ""} onClick={() => setCameraView("main")} title="Main angled view">
            <View size={15} />
            Main
          </button>
          <button className={cameraView === "top" ? "active" : ""} onClick={() => setCameraView("top")} title="Top view">
            <View size={15} />
            Top
          </button>
        </div>
      </div>
      <div className="camera-frame">
        <img src={streamUrl} alt={`${cameraView} PyBullet camera stream`} />
        <div className="camera-hud">
          <button onClick={() => updatePose({ yaw: -58, pitch: 24, distance: 1.12, targetX: 0.62, targetY: 0, targetZ: 0.72, fov: 55 })} title="Reset camera">
            <RotateCcw size={15} />
          </button>
          <button onClick={() => updatePose({ distance: clamp(cameraPose.distance - 0.08, 0.45, 2.2) })} title="Zoom in">
            <ZoomIn size={15} />
          </button>
          <button onClick={() => updatePose({ distance: clamp(cameraPose.distance + 0.08, 0.45, 2.2) })} title="Zoom out">
            <ZoomOut size={15} />
          </button>
          <button onClick={() => nudge(0.04, 0)} title="Pan right">
            <ArrowRight size={15} />
          </button>
          <button onClick={() => nudge(-0.04, 0)} title="Pan left">
            <ArrowLeft size={15} />
          </button>
          <button onClick={() => nudge(0, 0.04)} title="Pan up">
            <ArrowUp size={15} />
          </button>
          <button onClick={() => nudge(0, -0.04)} title="Pan down">
            <ArrowDown size={15} />
          </button>
        </div>
      </div>
      <div className="camera-controls">
        <label>
          <span>Yaw</span>
          <input type="range" min="-180" max="180" value={cameraPose.yaw} onChange={(event) => updatePose({ yaw: Number(event.target.value) })} />
          <strong>{Math.round(cameraPose.yaw)}°</strong>
        </label>
        <label>
          <span>Tilt</span>
          <input type="range" min="-5" max="88" value={cameraPose.pitch} onChange={(event) => updatePose({ pitch: Number(event.target.value) })} />
          <strong>{Math.round(cameraPose.pitch)}°</strong>
        </label>
        <label>
          <span>Zoom</span>
          <input type="range" min="0.45" max="2.2" step="0.01" value={cameraPose.distance} onChange={(event) => updatePose({ distance: Number(event.target.value) })} />
          <strong>{cameraPose.distance.toFixed(2)}m</strong>
        </label>
      </div>
    </div>
  );
}

function clamp(value, min, max) {
  return Math.min(Math.max(value, min), max);
}
