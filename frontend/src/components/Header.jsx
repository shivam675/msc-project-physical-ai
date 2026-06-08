import { Activity, RadioTower } from "lucide-react";

import { StatusPill } from "./StatusPill.jsx";

export function Header({ status, isConnected }) {
  return (
    <header className="header">
      <div className="brand">
        <div className="brand-mark">
          <Activity size={20} />
        </div>
        <div>
          <h1>Voice-to-Kinematics UR5 Demo</h1>
          <p>Natural language tabletop manipulation</p>
        </div>
      </div>
      <div className="header-status">
        <StatusPill label={isConnected ? "Connected" : "Offline"} tone={isConnected ? "success" : "error"} icon={<RadioTower size={15} />} />
        <StatusPill label={status} tone={status.toLowerCase()} />
      </div>
    </header>
  );
}

