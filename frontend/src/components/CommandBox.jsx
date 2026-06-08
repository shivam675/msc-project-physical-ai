import { Play, Route, Send } from "lucide-react";

export function CommandBox({ commandText, setCommandText, examples, onPlan, onExecute, canExecute, isPlanning, isExecuting, error }) {
  return (
    <div className="panel command-panel">
      <div className="panel-header">
        <div className="title-row">
          <Send size={18} />
          <h2>Command</h2>
        </div>
      </div>
      <textarea value={commandText} onChange={(event) => setCommandText(event.target.value)} rows={3} />
      <div className="button-row">
        <button className="primary" onClick={onPlan} disabled={isPlanning || !commandText.trim()}>
          <Route size={16} />
          {isPlanning ? "Planning" : "Plan"}
        </button>
        <button className="execute" onClick={onExecute} disabled={!canExecute || isExecuting}>
          <Play size={16} />
          {isExecuting ? "Executing" : "Execute"}
        </button>
      </div>
      <div className="chips">
        {examples.map((example) => (
          <button key={example} onClick={() => setCommandText(example)}>
            {example}
          </button>
        ))}
      </div>
      {error && <div className="error-box">{error}</div>}
    </div>
  );
}

