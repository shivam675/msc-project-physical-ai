import { ListChecks } from "lucide-react";

export function PlanPanel({ parsed, plan, activeStepIndex }) {
  return (
    <div className="panel plan-panel">
      <div className="panel-header">
        <div className="title-row">
          <ListChecks size={18} />
          <h2>Generated Plan</h2>
        </div>
      </div>
      {parsed ? (
        <div className="parsed-grid">
          <span>Intent</span>
          <strong>{parsed.intent}</strong>
          <span>Source</span>
          <strong>{parsed.source_object_id || "-"}</strong>
          <span>Target</span>
          <strong>{parsed.target_object_id || "-"}</strong>
        </div>
      ) : (
        <p className="muted">Plan appears here after command parsing.</p>
      )}
      <ol className="step-list">
        {(plan?.steps || []).map((step, index) => (
          <li key={`${step.name}-${index}`} className={activeStepIndex === index ? "active" : ""}>
            <span>{index + 1}</span>
            <div>
              <strong>{step.name.replaceAll("_", " ")}</strong>
              <p>{step.description}</p>
            </div>
          </li>
        ))}
      </ol>
      {plan?.planner_notes?.length > 0 && (
        <div className="plan-notes">
          {plan.planner_notes.map((note, index) => (
            <p key={`${note}-${index}`}>{note}</p>
          ))}
        </div>
      )}
    </div>
  );
}
