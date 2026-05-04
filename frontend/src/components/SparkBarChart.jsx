export default function SparkBarChart({ title, data }) {
  const maxValue = Math.max(...data.map((item) => item.value), 1);

  return (
    <div className="chart-card">
      <div className="chart-title">{title}</div>
      <div className="chart-bars">
        {data.map((item) => (
          <div className="chart-bar-group" key={item.label}>
            <div
              className="chart-bar"
              style={{ height: `${Math.max((item.value / maxValue) * 100, item.value > 0 ? 12 : 4)}%` }}
              title={`${item.label}: ${item.value}`}
            />
            <span>{item.label}</span>
          </div>
        ))}
      </div>
    </div>
  );
}
