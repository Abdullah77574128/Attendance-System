import { useEffect, useState } from "react";

export default function FilePreviewStrip({ files, tone = "warm", onRemove }) {
  const [items, setItems] = useState([]);

  useEffect(() => {
    const nextItems = files.slice(0, 6).map((file) => ({
      file,
      url: file.type.startsWith("image/") ? URL.createObjectURL(file) : null
    }));
    setItems(nextItems);

    return () => {
      nextItems.forEach((item) => {
        if (item.url) {
          URL.revokeObjectURL(item.url);
        }
      });
    };
  }, [files]);

  if (files.length === 0) {
    return null;
  }

  return (
    <div className={`preview-strip preview-strip-${tone}`}>
      {items.map((item, index) => (
        <div className="preview-card" key={`${item.file.name}-${index}`}>
          {item.url ? <img src={item.url} alt={item.file.name} /> : <div className="preview-fallback">FILE</div>}
          <div className="preview-meta">
            <strong>{item.file.name}</strong>
            <span>{Math.round(item.file.size / 1024)} KB</span>
            {onRemove ? (
              <button className="mini-button" type="button" onClick={() => onRemove(index)}>
                Remove
              </button>
            ) : null}
          </div>
        </div>
      ))}
      {files.length > items.length ? (
        <div className="preview-more">+{files.length - items.length} more</div>
      ) : null}
    </div>
  );
}
