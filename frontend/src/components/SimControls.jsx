import { RefreshCcw, Shuffle, Video } from "lucide-react";

export function SimControls({ onReset, onRandomize, cameraView, setCameraView }) {
  return (
    <div className="panel controls-panel">
      <div className="panel-header">
        <div className="title-row">
          <Video size={18} />
          <h2>Simulation</h2>
        </div>
      </div>
      <div className="control-grid">
        <button onClick={onReset} title="Reset scene">
          <RefreshCcw size={16} />
          Reset
        </button>
        <button onClick={onRandomize} title="Randomize object positions">
          <Shuffle size={16} />
          Randomize
        </button>
        <select value={cameraView} onChange={(event) => setCameraView(event.target.value)} aria-label="Camera view">
          <option value="main">Main camera</option>
          <option value="top">Top camera</option>
        </select>
      </div>
    </div>
  );
}

