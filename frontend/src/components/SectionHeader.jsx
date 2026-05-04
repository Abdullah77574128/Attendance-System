export default function SectionHeader({ eyebrow, title, detail, aside }) {
  return (
    <div className="section-header section-header-row">
      <div>
        <span className="eyebrow">{eyebrow}</span>
        <h2>{title}</h2>
        <p>{detail}</p>
      </div>
      {aside ? <div className="section-aside">{aside}</div> : null}
    </div>
  );
}
