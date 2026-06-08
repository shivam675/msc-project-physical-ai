import { GitBranch } from "lucide-react";

import { projectObject, projectPoint } from "../utils/tableProjection.js";

const WIDTH = 620;
const HEIGHT = 360;

export function PathPreview({ worldState, path, activeStepIndex }) {
  const points = path.map((point) => projectPoint(point, WIDTH, HEIGHT));
  const d = points.map((point, index) => `${index === 0 ? "M" : "L"} ${point.x.toFixed(1)} ${point.y.toFixed(1)}`).join(" ");

  return (
    <div className="panel path-panel">
      <div className="panel-header">
        <div className="title-row">
          <GitBranch size={18} />
          <h2>End-Effector Path</h2>
        </div>
      </div>
      <svg className="path-map" viewBox={`0 0 ${WIDTH} ${HEIGHT}`} role="img" aria-label="Top-down table and dotted path preview">
        <rect x="1" y="1" width={WIDTH - 2} height={HEIGHT - 2} rx="8" />
        <g className="grid-lines">
          {[0.2, 0.4, 0.6, 0.8].map((n) => (
            <line key={`v-${n}`} x1={WIDTH * n} y1="0" x2={WIDTH * n} y2={HEIGHT} />
          ))}
          {[0.25, 0.5, 0.75].map((n) => (
            <line key={`h-${n}`} x1="0" y1={HEIGHT * n} x2={WIDTH} y2={HEIGHT * n} />
          ))}
        </g>
        {d && <path d={d} className="dotted-path" />}
        {(worldState?.objects || []).map((object) => {
          const projected = projectObject(object, WIDTH, HEIGHT);
          return (
            <g key={object.id} className={`object-mark ${object.color}`} transform={`translate(${projected.x},${projected.y})`}>
              {object.type === "cylinder" || object.type === "sphere" ? <circle r="15" /> : <rect x="-15" y="-15" width="30" height="30" rx="4" />}
              <text y="31">{object.label}</text>
            </g>
          );
        })}
        {points.map((point, index) => (
          <g key={`${point.x}-${point.y}-${index}`} className={index === activeStepIndex ? "waypoint active" : "waypoint"} transform={`translate(${point.x},${point.y})`}>
            <circle r="10" />
            <text y="4">{index + 1}</text>
          </g>
        ))}
      </svg>
    </div>
  );
}

