import { Boxes, Hand } from "lucide-react";

export function ObjectPanel({ objects, robot }) {
  return (
    <div className="panel object-panel">
      <div className="panel-header">
        <div className="title-row">
          <Boxes size={18} />
          <h2>Scene Objects</h2>
        </div>
      </div>
      <div className="robot-readout">
        <Hand size={16} />
        <span>EE {formatPosition(robot?.end_effector_position)}</span>
        <strong>{robot?.holding_object_id || "empty"}</strong>
      </div>
      <div className="object-list">
        {objects.map((object) => (
          <div key={object.id} className="object-row">
            <span className={`swatch ${object.color}`} />
            <div>
              <strong>{object.label}</strong>
              <p>
                {object.type} · {formatPosition(object.position)}
              </p>
            </div>
          </div>
        ))}
      </div>
    </div>
  );
}

function formatPosition(position) {
  if (!position) return "-";
  return position.map((value) => Number(value).toFixed(2)).join(", ");
}

