import { useEffect, useRef, useState } from "react";

function createCapturedFile(video, prefix) {
  const canvas = document.createElement("canvas");
  canvas.width = video.videoWidth;
  canvas.height = video.videoHeight;
  const ctx = canvas.getContext("2d");
  ctx.drawImage(video, 0, 0, canvas.width, canvas.height);

  return new Promise((resolve, reject) => {
    canvas.toBlob((blob) => {
      if (!blob) {
        reject(new Error("Unable to capture frame."));
        return;
      }
      const file = new File([blob], `${prefix}-${Date.now()}.jpg`, { type: "image/jpeg" });
      resolve(file);
    }, "image/jpeg", 0.92);
  });
}

export default function WebcamCapture({
  title,
  detail,
  captureLabel,
  filePrefix,
  onCapture,
  multiCapture = false
}) {
  const videoRef = useRef(null);
  const streamRef = useRef(null);
  const [isRunning, setIsRunning] = useState(false);
  const [error, setError] = useState("");

  async function requestCameraStream() {
    const preferredConstraints = {
      video: {
        width: { ideal: 1280 },
        height: { ideal: 720 },
        facingMode: "user"
      },
      audio: false
    };

    try {
      return await navigator.mediaDevices.getUserMedia(preferredConstraints);
    } catch (preferredError) {
      const fallbackConstraints = {
        video: true,
        audio: false
      };
      try {
        return await navigator.mediaDevices.getUserMedia(fallbackConstraints);
      } catch {
        throw preferredError;
      }
    }
  }

  function formatCameraError(err) {
    if (!window.isSecureContext) {
      return "Camera access needs a secure page. Open the app on localhost or HTTPS.";
    }
    if (err?.name === "NotAllowedError" || err?.name === "PermissionDeniedError") {
      return "Camera permission was blocked. Allow camera access in the browser and try again.";
    }
    if (err?.name === "NotFoundError" || err?.name === "DevicesNotFoundError") {
      return "No camera was found on this device.";
    }
    if (err?.name === "NotReadableError" || err?.name === "TrackStartError") {
      return "The camera is busy in another app. Close the other app and try again.";
    }
    if (err?.name === "OverconstrainedError") {
      return "The requested camera settings were not available. Retry with the default camera.";
    }
    return err?.message || "Camera access failed.";
  }

  async function startCamera() {
    try {
      setError("");
      if (!navigator.mediaDevices?.getUserMedia) {
        setError("Camera is not available in this browser. Use Chrome or Edge on localhost.");
        return;
      }
      const stream = await requestCameraStream();
      streamRef.current = stream;
      setIsRunning(true);
    } catch (err) {
      setError(formatCameraError(err));
    }
  }

  function stopCamera() {
    if (streamRef.current) {
      streamRef.current.getTracks().forEach((track) => track.stop());
      streamRef.current = null;
    }
    if (videoRef.current) {
      videoRef.current.srcObject = null;
    }
    setIsRunning(false);
  }

  async function handleCapture() {
    try {
      if (!videoRef.current || !videoRef.current.videoWidth) {
        setError("Camera is not ready yet.");
        return;
      }
      const file = await createCapturedFile(videoRef.current, filePrefix);
      onCapture(file);
    } catch (err) {
      setError(err.message || "Capture failed.");
    }
  }

  useEffect(() => {
    if (videoRef.current && streamRef.current) {
      videoRef.current.srcObject = streamRef.current;
    }
  }, [isRunning]);

  useEffect(() => stopCamera, []);

  return (
    <div className="webcam-panel">
      <div className="webcam-header">
        <strong>{title}</strong>
        <span>{detail}</span>
      </div>
      <div className="webcam-stage">
        <video ref={videoRef} autoPlay playsInline muted className={`webcam-video ${isRunning ? "" : "webcam-video-hidden"}`} />
        {!isRunning ? <div className="webcam-placeholder">Camera offline</div> : null}
      </div>
      <div className="webcam-actions">
        {!isRunning ? (
          <button className="button button-ghost" type="button" onClick={startCamera}>
            Start camera
          </button>
        ) : (
          <>
            <button className="button button-primary" type="button" onClick={handleCapture}>
              {captureLabel}
            </button>
            <button className="button button-ghost" type="button" onClick={stopCamera}>
              Stop camera
            </button>
          </>
        )}
      </div>
      <div className="webcam-footnote">
        {multiCapture ? "Capture multiple frames if you want a denser sequence." : "Capture a single frame and send it to the existing backend flow."}
      </div>
      {error ? <div className="webcam-error">{error}</div> : null}
    </div>
  );
}
