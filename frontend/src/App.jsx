import { useEffect, useState } from "react";
import { getMatcherSettings, registerStudent, runGroupAttendance, updateMatcherSettings } from "./lib/api";
import AttendanceImagePreview from "./components/AttendanceImagePreview";
import FilePreviewStrip from "./components/FilePreviewStrip";
import ResultPanel from "./components/ResultPanel";
import WebcamCapture from "./components/WebcamCapture";

export default function App() {
  const [studentId, setStudentId] = useState("");
  const [studentName, setStudentName] = useState("");
  const [studentFiles, setStudentFiles] = useState([]);
  const [registerState, setRegisterState] = useState({ loading: false, data: null, error: null });

  const [attendanceImage, setAttendanceImage] = useState(null);
  const [attendanceState, setAttendanceState] = useState({ loading: false, data: null, error: null });
  const [matcherSettings, setMatcherSettings] = useState({ threshold: 0.5, margin: 0.1 });
  const [threshold, setThreshold] = useState(0.5);
  const [thresholdState, setThresholdState] = useState({ loading: false, data: null, error: null });

  useEffect(() => {
    async function loadThreshold() {
      try {
        const data = await getMatcherSettings();
        setMatcherSettings(data);
        setThreshold(data.threshold);
      } catch (error) {
        setThresholdState({ loading: false, data: null, error });
      }
    }

    loadThreshold();
  }, []);

  function removeStudentFile(index) {
    setStudentFiles((current) => current.filter((_, currentIndex) => currentIndex !== index));
  }

  async function handleRegisterSubmit(event) {
    event.preventDefault();
    setRegisterState({ loading: true, data: null, error: null });

    try {
      const data = await registerStudent({
        studentId,
        studentName,
        files: studentFiles
      });
      setRegisterState({ loading: false, data, error: null });
      setStudentId("");
      setStudentName("");
      setStudentFiles([]);
    } catch (error) {
      setRegisterState({ loading: false, data: null, error });
    }
  }

  async function handleAttendanceSubmit(event) {
    event.preventDefault();
    await submitAttendance(attendanceImage);
  }

  async function submitAttendance(file) {
    if (!file) {
      return;
    }

    setAttendanceState({ loading: true, data: null, error: null });

    try {
      const data = await runGroupAttendance({
        file,
        classId: "",
        note: ""
      });
      setAttendanceState({ loading: false, data, error: null });
    } catch (error) {
      setAttendanceState({ loading: false, data: null, error });
    }
  }

  async function handleCameraCapture(file) {
    setAttendanceImage(file);
    await submitAttendance(file);
  }

  async function handleThresholdSave() {
    setThresholdState({ loading: true, data: null, error: null });

    try {
      const data = await updateMatcherSettings({
        threshold: Number(threshold),
        margin: Number(matcherSettings.margin)
      });
      setMatcherSettings(data);
      setThreshold(data.threshold);
      setThresholdState({ loading: false, data, error: null });
    } catch (error) {
      setThresholdState({ loading: false, data: null, error });
    }
  }

  const presentStudents = attendanceState.data?.present_students || [];

  return (
    <main className="simple-shell">
      <header className="simple-header">
        <div>
          <h1>Attendance System</h1>
        </div>      </header>

      <section className="simple-grid">
        <article className="simple-card">
          <div className="card-heading">
            <span>1</span>
            <div>
              <h2>Student Registration</h2>
              <p>Add one student with at least 5 clear face photos.</p>
            </div>
          </div>

          <form className="stack" onSubmit={handleRegisterSubmit}>
            <label className="field">
              <span>Student ID</span>
              <input value={studentId} onChange={(event) => setStudentId(event.target.value)} required />
            </label>

            <label className="field">
              <span>Student name</span>
              <input value={studentName} onChange={(event) => setStudentName(event.target.value)} />
            </label>

            <label className="field">
              <span>Face photos</span>
              <input
                type="file"
                multiple
                accept="image/*"
                onChange={(event) => setStudentFiles(Array.from(event.target.files || []))}
                required
              />
            </label>

            <FilePreviewStrip files={studentFiles} tone="warm" onRemove={removeStudentFile} />

            <button className="button button-primary" type="submit" disabled={registerState.loading}>
              {registerState.loading ? "Registering..." : "Register student"}
            </button>
          </form>

          <ResultPanel title="Registration result" data={registerState.data} error={registerState.error} />
        </article>

        <article className="simple-card">
          <div className="card-heading">
            <span>2</span>
            <div>
              <h2>Photo Attendance</h2>
              <p>Upload photo or capture one frame from the camera.</p>
            </div>
          </div>

          <form className="stack" onSubmit={handleAttendanceSubmit}>
            <label className="field">
              <span>Attendance photo</span>
              <input
                type="file"
                accept="image/*"
                onChange={(event) => setAttendanceImage(event.target.files?.[0] || null)}
              />
            </label>

            <AttendanceImagePreview file={attendanceImage} detections={attendanceState.data?.detections || []} />

            <WebcamCapture
              title="Live camera"
              detail="Start the camera and capture one frame for attendance."
              captureLabel="Use this frame"
              filePrefix="attendance"
              onCapture={handleCameraCapture}
            />

            <button className="button button-secondary" type="submit" disabled={attendanceState.loading || !attendanceImage}>
              {attendanceState.loading ? "Checking attendance..." : "Mark attendance"}
            </button>
          </form>

          {attendanceState.data ? (
            <div className="attendance-result">
              <strong>Present students</strong>
              {presentStudents.length > 0 ? (
                <div className="student-tags">
                  {presentStudents.map((studentId) => (
                    <span key={studentId}>{studentId}</span>
                  ))}
                </div>
              ) : (
                <p>No registered students were recognized.</p>
              )}
              <small>Faces detected: {attendanceState.data.face_count}</small>
            </div>
          ) : null}

          <ResultPanel title="Attendance error" error={attendanceState.error} />
        </article>

        <article className="simple-card threshold-card">
          <div className="card-heading">
            <span>3</span>
            <div>
              <h2>Recognition Threshold</h2>
              <p>Lower is easier to match. Higher is stricter.</p>
            </div>
          </div>

          <div className="threshold-value">{Number(threshold).toFixed(2)}</div>
          <label className="field">
            <span>Threshold</span>
            <input
              type="range"
              min="0.2"
              max="0.95"
              step="0.01"
              value={threshold}
              onChange={(event) => setThreshold(Number(event.target.value))}
            />
          </label>

          <button className="button button-primary" type="button" onClick={handleThresholdSave} disabled={thresholdState.loading}>
            {thresholdState.loading ? "Saving..." : "Save threshold"}
          </button>

          <ResultPanel title="Threshold saved" data={thresholdState.data} error={thresholdState.error} />
        </article>
      </section>
    </main>
  );
}
