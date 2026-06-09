import { Bug, Lightbulb, RefreshCcw, Shuffle, Video } from "lucide-react";

const lightControls = [
  { id: "key", label: "Key", color: "#ffd1a1" },
  { id: "rim", label: "Rim", color: "#8fd7ff" },
  { id: "fill", label: "Fill", color: "#b49dff" },
  { id: "glow", label: "Glow", color: "#9df5d7" },
];

export function SimControls({
  onReset,
  onRandomize,
  cameraView,
  setCameraView,
  cinematicLights,
  onToggleLight,
  ikDebugEnabled,
  onToggleIkDebug,
}) {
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
        <button
          type="button"
          className={`debug-toggle ${ikDebugEnabled ? "active" : ""}`}
          onClick={onToggleIkDebug}
          aria-pressed={Boolean(ikDebugEnabled)}
          title="Toggle IK debug overlay"
        >
          <Bug size={15} />
          IK Debug
        </button>
        <div className="light-grid" aria-label="Cinematic lights">
          {lightControls.map((light) => (
            <button
              key={light.id}
              type="button"
              className={`light-toggle ${cinematicLights?.[light.id] ? "active" : ""}`}
              onClick={() => onToggleLight(light.id)}
              aria-pressed={Boolean(cinematicLights?.[light.id])}
              title={`${light.label} light`}
            >
              <Lightbulb size={15} />
              <span className="light-swatch" style={{ backgroundColor: light.color }} />
              {light.label}
            </button>
          ))}
        </div>
      </div>
    </div>
  );
}
