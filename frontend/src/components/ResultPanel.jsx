import { buildErrorMessage } from "../lib/formatters";

export default function ResultPanel({ title, data, error }) {
  if (!data && !error) {
    return null;
  }

  return (
    <div className={`result-panel ${error ? "result-panel-error" : "result-panel-success"}`}>
      <div className="result-title">{title}</div>
      <pre>{error ? buildErrorMessage(error) : JSON.stringify(data, null, 2)}</pre>
    </div>
  );
}
