import { Camera, View } from "lucide-react";

export function CameraView({ cameraView, setCameraView }) {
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
        <img src={`/api/camera/stream?view=${cameraView}`} alt={`${cameraView} PyBullet camera stream`} />
      </div>
    </div>
  );
}

