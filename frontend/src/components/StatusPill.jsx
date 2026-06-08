export function StatusPill({ label, tone = "idle", icon }) {
  return (
    <span className={`status-pill ${tone}`}>
      {icon}
      {label}
    </span>
  );
}

