import { useEffect, useState } from "react";

export default function AttendanceImagePreview({ file, detections = [] }) {
  const [imageUrl, setImageUrl] = useState("");

  useEffect(() => {
    if (!file) {
      setImageUrl("");
      return;
    }

    const nextUrl = URL.createObjectURL(file);
    setImageUrl(nextUrl);

    return () => URL.revokeObjectURL(nextUrl);
  }, [file]);

  if (!file || !imageUrl) {
    return null;
  }

  return (
    <div className="attendance-preview">
      <div className="attendance-preview-header">
        <strong>Attendance image</strong>
        <span>{file.name}</span>
      </div>
      <div className="attendance-preview-stage">
        <img src={imageUrl} alt={file.name} className="attendance-preview-image" />
        {detections.map((detection, index) => {
          const box = detection.bbox_normalized || {};
          const statusClass = detection.matched
            ? "attendance-box-matched"
            : detection.quality_ok
              ? "attendance-box-unknown"
              : "attendance-box-ignored";

          return (
            <div
              key={`${detection.title}-${index}`}
              className={`attendance-box ${statusClass}`}
              style={{
                left: `${(box.x || 0) * 100}%`,
                top: `${(box.y || 0) * 100}%`,
                width: `${(box.width || 0) * 100}%`,
                height: `${(box.height || 0) * 100}%`
              }}
            >
              <span className="attendance-box-label">{detection.title}</span>
            </div>
          );
        })}
      </div>
    </div>
  );
}
