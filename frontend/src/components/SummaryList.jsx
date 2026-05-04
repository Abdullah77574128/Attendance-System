export default function SummaryList({ items }) {
  if (!items.length) {
    return null;
  }

  return (
    <div className="summary-list">
      {items.map((item) => (
        <div className="summary-item" key={item.label}>
          <span>{item.label}</span>
          <strong>{item.value}</strong>
        </div>
      ))}
    </div>
  );
}
