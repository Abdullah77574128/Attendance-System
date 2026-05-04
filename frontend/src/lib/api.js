const API_BASE = "/api/v1";

async function request(path, options = {}) {
  const response = await fetch(`${API_BASE}${path}`, options);
  const contentType = response.headers.get("content-type") || "";
  const payload = contentType.includes("application/json")
    ? await response.json()
    : await response.text();

  if (!response.ok) {
    throw payload;
  }
  return payload;
}

export function registerStudent({ studentId, studentName, files }) {
  const formData = new FormData();
  formData.append("student_id", studentId);
  if (studentName.trim()) {
    formData.append("student_name", studentName.trim());
  }
  files.forEach((file) => formData.append("images", file));
  return request("/register/student", {
    method: "POST",
    body: formData
  });
}

export function runGroupAttendance({ file, classId, note }) {
  const formData = new FormData();
  formData.append("file", file);
  if (classId.trim()) {
    formData.append("class_id", classId.trim());
  }
  if (note.trim()) {
    formData.append("note", note.trim());
  }
  return request("/attendance/group", {
    method: "POST",
    body: formData
  });
}

export function getMatcherSettings() {
  return request("/matcher/settings");
}

export function updateMatcherSettings({ threshold, margin }) {
  return request("/matcher/settings", {
    method: "PUT",
    headers: {
      "Content-Type": "application/json"
    },
    body: JSON.stringify({ threshold, margin })
  });
}
