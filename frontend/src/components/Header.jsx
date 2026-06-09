import { useState } from "react";
import { Activity, Settings, RadioTower, X } from "lucide-react";

import { StatusPill } from "./StatusPill.jsx";
import { OllamaSettings } from "./OllamaSettings.jsx";

export function Header({ status, isConnected }) {
  const [settingsOpen, setSettingsOpen] = useState(false);

  return (
    <>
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
          <button className="nav-tool-button" onClick={() => setSettingsOpen(true)} title="Ollama settings">
            <Settings size={15} />
            Ollama
          </button>
          <StatusPill label={isConnected ? "Connected" : "Offline"} tone={isConnected ? "success" : "error"} icon={<RadioTower size={15} />} />
          <StatusPill label={status} tone={status.toLowerCase()} />
        </div>
      </header>
      {settingsOpen && (
        <div className="modal-backdrop" role="presentation" onMouseDown={() => setSettingsOpen(false)}>
          <div className="modal-panel" role="dialog" aria-modal="true" aria-label="Ollama settings" onMouseDown={(event) => event.stopPropagation()}>
            <button className="modal-close" onClick={() => setSettingsOpen(false)} title="Close Ollama settings">
              <X size={17} />
            </button>
            <OllamaSettings compact />
          </div>
        </div>
      )}
    </>
  );
}
