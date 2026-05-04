export default function StatCard({ label, value, tone = "default", detail }) {
  return (
    <div className={`stat-card stat-card-${tone}`}>
      <span className="stat-label">{label}</span>
      <strong className="stat-value">{value}</strong>
      {detail ? <div className="stat-detail">{detail}</div> : null}
    </div>
  );
}
