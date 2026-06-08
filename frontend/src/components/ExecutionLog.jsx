import { TerminalSquare } from "lucide-react";

export function ExecutionLog({ logs }) {
  return (
    <div className="panel log-panel">
      <div className="panel-header">
        <div className="title-row">
          <TerminalSquare size={18} />
          <h2>Execution Log</h2>
        </div>
      </div>
      <div className="logs">
        {logs.length === 0 ? (
          <p className="muted">Execution events stream here.</p>
        ) : (
          logs.map((log, index) => (
            <div key={`${log.type}-${index}`} className="log-row">
              <span>{log.at || "--:--:--"}</span>
              <strong>{log.type.replaceAll("_", " ")}</strong>
              <p>{log.message || log.step_name || ""}</p>
            </div>
          ))
        )}
      </div>
    </div>
  );
}

