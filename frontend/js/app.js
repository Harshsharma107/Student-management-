/**
 * Main EduPulse Student Management SPA controller.
 */

const state = {
  user: null,
  courses: [],
  teachers: [],
  allStudents: [],
  studentsById: {},
  coursesById: {},
  teachersById: {},
  marksById: {},
  studentPage: 1,
  currentSection: "dashboard",
  activeProfileStudentId: null,
};

// Bootstrap modal instances cache
const modals = {};
function getModal(id) {
  if (!modals[id]) {
    modals[id] = new bootstrap.Modal(document.getElementById(id));
  }
  return modals[id];
}

function escapeHtml(value) {
  if (value === null || value === undefined) return "";
  return String(value)
    .replaceAll("&", "&amp;")
    .replaceAll("<", "&lt;")
    .replaceAll(">", "&gt;")
    .replaceAll('"', "&quot;")
    .replaceAll("'", "&#39;");
}

function showToast(message, type = "success") {
  const container = document.getElementById("toastContainer");
  const bg = type === "danger" ? "text-bg-danger" : type === "warning" ? "text-bg-warning" : "text-bg-primary";
  const el = document.createElement("div");
  el.className = `toast align-items-center ${bg} border-0`;
  el.setAttribute("role", "alert");
  el.innerHTML = `
    <div class="d-flex">
      <div class="toast-body">${escapeHtml(message)}</div>
      <button type="button" class="btn-close btn-close-white me-2 m-auto" data-bs-dismiss="toast"></button>
    </div>`;
  container.appendChild(el);
  const toast = new bootstrap.Toast(el, { delay: 3200 });
  toast.show();
  el.addEventListener("hidden.bs.toast", () => el.remove());
}

function initials(name) {
  return (name || "U")
    .split(" ")
    .filter(Boolean)
    .slice(0, 2)
    .map((p) => p[0].toUpperCase())
    .join("");
}

function statusBadge(status) {
  const map = {
    Active: "bg-success-subtle text-success",
    Inactive: "bg-secondary-subtle text-secondary",
    Graduated: "bg-info-subtle text-info",
    Present: "bg-success-subtle text-success",
    Absent: "bg-danger-subtle text-danger",
    Pass: "bg-success-subtle text-success",
    Pending: "bg-warning-subtle text-warning",
    "Needs Improvement": "bg-danger-subtle text-danger",
  };
  const cls = map[status] || "bg-light text-dark";
  return `<span class="badge ${cls} fw-semibold">${escapeHtml(status)}</span>`;
}

// ---------------------------------------------------------------------------
// Auth & App Boot
// ---------------------------------------------------------------------------

async function initApp() {
  bindEvents();
  window.addEventListener("auth:expired", () => {
    showLoginScreen("Your session expired. Please sign in again.");
  });

  const token = ApiClient.getToken();
  if (!token) {
    showLoginScreen();
    return;
  }

  try {
    const me = await ApiClient.get("/api/v1/auth/me");
    state.user = me;
    showDashboardShell();
  } catch {
    ApiClient.clearSession();
    showLoginScreen();
  }
}

function showLoginScreen(errorMsg = "") {
  document.getElementById("appShell").classList.add("d-none");
  document.getElementById("loginView").classList.remove("d-none");
  const alertEl = document.getElementById("loginAlert");
  if (errorMsg) {
    alertEl.textContent = errorMsg;
    alertEl.classList.remove("d-none");
  } else {
    alertEl.classList.add("d-none");
  }
}

async function showDashboardShell() {
  document.getElementById("loginView").classList.add("d-none");
  document.getElementById("appShell").classList.remove("d-none");

  const u = state.user;
  document.getElementById("navUserName").textContent = u.full_name;
  document.getElementById("navUserRole").textContent = u.role;
  document.getElementById("navUserInitials").textContent = initials(u.full_name);
  document.getElementById("dropdownUsername").textContent = u.username;

  // Set default date inputs to today
  const todayStr = new Date().toISOString().split("T")[0];
  document.getElementById("attDateInput").value = todayStr;
  document.getElementById("markDate").value = todayStr;

  await preloadDropdownData();
  await navigateTo("dashboard");
  checkHealthStatus();
}

async function preloadDropdownData() {
  const [coursesRes, teachersRes, studentsRes] = await Promise.all([
    ApiClient.get("/api/v1/courses?page=1&page_size=100"),
    ApiClient.get("/api/v1/teachers?page=1&page_size=100"),
    ApiClient.get("/api/v1/students?page=1&page_size=100"),
  ]);
  state.courses = coursesRes.items;
  state.teachers = teachersRes.items;
  state.allStudents = studentsRes.items;
  populateSelects();
}

function populateSelects() {
  const courseOpts = state.courses
    .map((c) => `<option value="${c.id}">${escapeHtml(c.code)} — ${escapeHtml(c.name)}</option>`)
    .join("");

  document.getElementById("studentCourseFilter").innerHTML = `<option value="">All Courses</option>${courseOpts}`;
  document.getElementById("stuCourseId").innerHTML = `<option value="">-- Unassigned --</option>${courseOpts}`;
  document.getElementById("attCourseSelect").innerHTML = courseOpts;
  document.getElementById("attHistoryCourseFilter").innerHTML = `<option value="">All Courses</option>${courseOpts}`;
  document.getElementById("marksCourseFilter").innerHTML = `<option value="">All Courses</option>${courseOpts}`;
  document.getElementById("markCourseId").innerHTML = courseOpts;
  document.getElementById("assignCourseSelect").innerHTML = courseOpts;

  const teacherOpts = state.teachers
    .map((t) => `<option value="${t.id}">${escapeHtml(t.full_name)} (${escapeHtml(t.department)})</option>`)
    .join("");
  document.getElementById("courseTeacherId").innerHTML = `<option value="">-- Unassigned --</option>${teacherOpts}`;

  const studentOpts = state.allStudents
    .map((s) => `<option value="${s.id}">${escapeHtml(s.student_id)} — ${escapeHtml(s.full_name)}</option>`)
    .join("");
  document.getElementById("marksStudentFilter").innerHTML = `<option value="">All Students</option>${studentOpts}`;
  document.getElementById("markStudentId").innerHTML = studentOpts;
  document.getElementById("reportStudentSelect").innerHTML = studentOpts;
}

// ---------------------------------------------------------------------------
// Navigation
// ---------------------------------------------------------------------------

const SECTION_META = {
  dashboard: ["Dashboard", "Academic KPIs, charts & recent registrations"],
  students: ["Students", "Manage student profiles, admissions & filtering"],
  courses: ["Courses", "Manage courses & assign student enrollments"],
  teachers: ["Teachers", "Faculty directory & department assignments"],
  attendance: ["Attendance", "Daily roll call, history & attendance percentages"],
  marks: ["Marks & Reports", "Exam scores, percentages & student report cards"],
  sre: ["SRE & System Health", "Liveness, readiness probes & Prometheus observability"],
};

async function navigateTo(section) {
  state.currentSection = section;
  document.querySelectorAll(".page-section").forEach((el) => el.classList.add("d-none"));
  document.getElementById(`section-${section}`).classList.remove("d-none");

  document.querySelectorAll(".sidebar-nav .nav-item").forEach((el) => {
    el.classList.toggle("active", el.dataset.section === section);
  });

  const [title, subtitle] = SECTION_META[section] || ["Dashboard", ""];
  document.getElementById("pageTitle").textContent = title;
  document.getElementById("pageSubtitle").textContent = subtitle;

  closeMobileSidebar();

  if (section === "dashboard") await loadDashboard();
  if (section === "students") await loadStudents();
  if (section === "courses") await loadCourses();
  if (section === "teachers") await loadTeachers();
  if (section === "attendance") await loadAttendanceRoster();
  if (section === "marks") await loadMarks();
  if (section === "sre") await loadSreDiagnostics();
}

// ---------------------------------------------------------------------------
// Dashboard
// ---------------------------------------------------------------------------

async function loadDashboard() {
  try {
    const data = await ApiClient.get("/api/v1/dashboard/summary");
    document.getElementById("kpiTotalStudents").textContent = data.total_students;
    document.getElementById("kpiActiveStudents").textContent = data.active_students;
    document.getElementById("kpiTotalCourses").textContent = data.total_courses;
    document.getElementById("kpiTotalTeachers").textContent = data.total_teachers;
    document.getElementById("kpiTotalAttendance").textContent = data.total_attendance_records;
    document.getElementById("kpiAttendanceRate").textContent = `${data.overall_attendance_rate}%`;
    document.getElementById("kpiAvgMarks").textContent = `${data.average_marks_percentage}%`;

    const tbody = document.getElementById("recentRegistrationsBody");
    if (!data.recent_registrations.length) {
      tbody.innerHTML = `<tr><td colspan="5" class="text-center text-muted py-4">No registrations yet.</td></tr>`;
    } else {
      tbody.innerHTML = data.recent_registrations
        .map(
          (r) => `
          <tr>
            <td><code>${escapeHtml(r.student_id)}</code></td>
            <td>
              <div class="fw-semibold">${escapeHtml(r.full_name)}</div>
              <small class="text-muted">${escapeHtml(r.email)}</small>
            </td>
            <td>${escapeHtml(r.course_name || "Unassigned")}</td>
            <td>${escapeHtml(r.admission_date)}</td>
            <td>${statusBadge(r.status)}</td>
          </tr>`
        )
        .join("");
    }
    renderDashboardCharts(data);
  } catch (err) {
    showToast(err.message, "danger");
  }
}

// ---------------------------------------------------------------------------
// Students CRUD & Profile
// ---------------------------------------------------------------------------

async function loadStudents() {
  const search = document.getElementById("studentSearchInput").value.trim();
  const courseId = document.getElementById("studentCourseFilter").value;
  const statusVal = document.getElementById("studentStatusFilter").value;
  const gender = document.getElementById("studentGenderFilter").value;

  const params = new URLSearchParams({ page: state.studentPage, page_size: 8 });
  if (search) params.set("search", search);
  if (courseId) params.set("course_id", courseId);
  if (statusVal) params.set("status", statusVal);
  if (gender) params.set("gender", gender);

  try {
    const res = await ApiClient.get(`/api/v1/students?${params.toString()}`);
    const tbody = document.getElementById("studentsTableBody");
    const isAdmin = state.user?.role === "admin";

    if (!res.items.length) {
      tbody.innerHTML = `<tr><td colspan="7" class="text-center text-muted py-4">No matching students found.</td></tr>`;
    } else {
      res.items.forEach((s) => {
        state.studentsById[s.id] = s;
      });
      tbody.innerHTML = res.items
        .map(
          (s) => `
          <tr>
            <td><code>${escapeHtml(s.student_id)}</code></td>
            <td>
              <div class="d-flex align-items-center gap-2">
                <span class="avatar-circle-md">${initials(s.full_name)}</span>
                <div>
                  <div class="fw-semibold">${escapeHtml(s.full_name)}</div>
                  <small class="text-muted">${escapeHtml(s.email)}</small>
                </div>
              </div>
            </td>
            <td class="small">${escapeHtml(s.phone_number)}</td>
            <td>${s.course_code ? `<span class="badge bg-primary-subtle text-primary">${escapeHtml(s.course_code)}</span>` : `<span class="text-muted small">Unassigned</span>`}</td>
            <td class="small">${escapeHtml(s.admission_date)}</td>
            <td>${statusBadge(s.status)}</td>
            <td class="text-end">
              <div class="btn-group btn-group-sm">
                <button class="btn btn-outline-secondary" title="View Profile" onclick="viewStudentProfile(${s.id})"><i class="bi bi-eye"></i></button>
                <button class="btn btn-outline-primary" title="Edit" onclick="openEditStudent(${s.id})"><i class="bi bi-pencil"></i></button>
                ${isAdmin ? `<button class="btn btn-outline-danger" title="Delete" onclick="deleteStudent(${s.id})"><i class="bi bi-trash"></i></button>` : ""}
              </div>
            </td>
          </tr>`
        )
        .join("");
    }

    document.getElementById("studentsPaginationInfo").textContent =
      `Page ${res.page} of ${res.total_pages} (${res.total} total students)`;
    const pagEl = document.getElementById("studentsPaginationControls");
    pagEl.innerHTML = `
      <button class="btn btn-outline-secondary" ${res.page <= 1 ? "disabled" : ""} onclick="changeStudentPage(${res.page - 1})">Prev</button>
      <button class="btn btn-outline-secondary" ${res.page >= res.total_pages ? "disabled" : ""} onclick="changeStudentPage(${res.page + 1})">Next</button>
    `;
  } catch (err) {
    showToast(err.message, "danger");
  }
}

window.changeStudentPage = function (p) {
  state.studentPage = p;
  loadStudents();
};

window.viewStudentProfile = async function (id) {
  try {
    const p = await ApiClient.get(`/api/v1/students/${id}`);
    state.activeProfileStudentId = p.id;
    document.getElementById("studentProfileBody").innerHTML = `
      <div class="d-flex align-items-center gap-3 pb-3 mb-3 border-bottom">
        <span class="avatar-circle-md" style="width:54px;height:54px;font-size:1.1rem;">${initials(p.full_name)}</span>
        <div>
          <h5 class="fw-bold mb-0">${escapeHtml(p.full_name)}</h5>
          <div class="text-muted small">${escapeHtml(p.student_id)} • ${escapeHtml(p.email)}</div>
        </div>
        <div class="ms-auto">${statusBadge(p.status)}</div>
      </div>
      <div class="row g-3 small mb-3">
        <div class="col-md-6"><strong>Phone:</strong> ${escapeHtml(p.phone_number)}</div>
        <div class="col-md-6"><strong>Gender:</strong> ${escapeHtml(p.gender)}</div>
        <div class="col-md-6"><strong>Date of Birth:</strong> ${escapeHtml(p.date_of_birth)}</div>
        <div class="col-md-6"><strong>Admission Date:</strong> ${escapeHtml(p.admission_date)}</div>
        <div class="col-md-6"><strong>Course:</strong> ${escapeHtml(p.course_name || "Unassigned")}</div>
        <div class="col-md-6"><strong>Address:</strong> ${escapeHtml(p.address)}</div>
      </div>
      <div class="row g-3">
        <div class="col-md-6">
          <div class="p-3 rounded bg-light border">
            <div class="small text-muted">Attendance Summary</div>
            <div class="fs-4 fw-bold text-primary">${p.attendance_percentage}%</div>
            <div class="small">${p.attendance_present} present out of ${p.attendance_total} classes</div>
          </div>
        </div>
        <div class="col-md-6">
          <div class="p-3 rounded bg-light border">
            <div class="small text-muted">Academic Performance</div>
            <div class="fs-4 fw-bold text-success">${p.marks_percentage}% (Grade: ${escapeHtml(p.grade)})</div>
            <div class="small">${p.marks_obtained_total} / ${p.marks_max_total} total marks</div>
          </div>
        </div>
      </div>
    `;
    getModal("studentProfileModal").show();
  } catch (err) {
    showToast(err.message, "danger");
  }
};

window.openEditStudent = async function (id) {
  try {
    const s = await ApiClient.get(`/api/v1/students/${id}`);
    document.getElementById("studentModalTitle").textContent = "Edit Student";
    document.getElementById("studentPk").value = s.id;
    document.getElementById("stuCode").value = s.student_id;
    document.getElementById("stuName").value = s.full_name;
    document.getElementById("stuEmail").value = s.email;
    document.getElementById("stuPhone").value = s.phone_number;
    document.getElementById("stuDob").value = s.date_of_birth;
    document.getElementById("stuGender").value = s.gender;
    document.getElementById("stuAdmission").value = s.admission_date;
    document.getElementById("stuCourseId").value = s.course_id || "";
    document.getElementById("stuStatus").value = s.status;
    document.getElementById("stuAddress").value = s.address;
    getModal("studentModal").show();
  } catch (err) {
    showToast(err.message, "danger");
  }
};

window.deleteStudent = async function (id) {
  const stu = state.studentsById[id];
  const label = stu ? stu.full_name : `#${id}`;
  if (!confirm(`Delete student "${label}"? This also removes their attendance and marks.`)) return;
  try {
    const res = await ApiClient.delete(`/api/v1/students/${id}`);
    showToast(res.message);
    await preloadDropdownData();
    await loadStudents();
  } catch (err) {
    showToast(err.message, "danger");
  }
};

// ---------------------------------------------------------------------------
// Courses & Teachers
// ---------------------------------------------------------------------------

async function loadCourses() {
  const search = document.getElementById("courseSearchInput").value.trim();
  const params = new URLSearchParams({ page: 1, page_size: 100 });
  if (search) params.set("search", search);

  try {
    const res = await ApiClient.get(`/api/v1/courses?${params.toString()}`);
    const isAdmin = state.user?.role === "admin";
    const tbody = document.getElementById("coursesTableBody");
    if (!res.items.length) {
      tbody.innerHTML = `<tr><td colspan="7" class="text-center text-muted py-4">No courses found.</td></tr>`;
      return;
    }
    res.items.forEach((c) => {
      state.coursesById[c.id] = c;
    });
    tbody.innerHTML = res.items
      .map(
        (c) => `
        <tr>
          <td><span class="badge bg-primary-subtle text-primary fw-semibold">${escapeHtml(c.code)}</span></td>
          <td>
            <div class="fw-semibold">${escapeHtml(c.name)}</div>
            <small class="text-muted">${escapeHtml(c.description || "")}</small>
          </td>
          <td>${escapeHtml(c.department)}</td>
          <td>${c.credits}</td>
          <td>${escapeHtml(c.teacher_name || "Unassigned")}</td>
          <td><span class="badge bg-light text-dark border">${c.student_count} ${c.student_count === 1 ? "student" : "students"}</span></td>
          <td class="text-end">
            <div class="btn-group btn-group-sm">
              <button class="btn btn-outline-primary" onclick="openEditCourse(${c.id})"><i class="bi bi-pencil"></i></button>
              ${isAdmin ? `<button class="btn btn-outline-danger" onclick="deleteCourse(${c.id})"><i class="bi bi-trash"></i></button>` : ""}
            </div>
          </td>
        </tr>`
      )
      .join("");
  } catch (err) {
    showToast(err.message, "danger");
  }
}

window.openEditCourse = async function (id) {
  try {
    const c = await ApiClient.get(`/api/v1/courses/${id}`);
    document.getElementById("courseModalTitle").textContent = "Edit Course";
    document.getElementById("coursePk").value = c.id;
    document.getElementById("courseCode").value = c.code;
    document.getElementById("courseName").value = c.name;
    document.getElementById("courseDept").value = c.department;
    document.getElementById("courseCredits").value = c.credits;
    document.getElementById("courseTeacherId").value = c.teacher_id || "";
    document.getElementById("courseDesc").value = c.description || "";
    getModal("courseModal").show();
  } catch (err) {
    showToast(err.message, "danger");
  }
};

window.deleteCourse = async function (id) {
  const c = state.coursesById[id];
  const label = c ? c.name : `#${id}`;
  if (!confirm(`Delete course "${label}"?`)) return;
  try {
    const res = await ApiClient.delete(`/api/v1/courses/${id}`);
    showToast(res.message);
    await preloadDropdownData();
    await loadCourses();
  } catch (err) {
    showToast(err.message, "danger");
  }
};

async function loadTeachers() {
  const search = document.getElementById("teacherSearchInput").value.trim();
  const params = new URLSearchParams({ page: 1, page_size: 100 });
  if (search) params.set("search", search);

  try {
    const res = await ApiClient.get(`/api/v1/teachers?${params.toString()}`);
    const isAdmin = state.user?.role === "admin";
    const tbody = document.getElementById("teachersTableBody");
    if (!res.items.length) {
      tbody.innerHTML = `<tr><td colspan="7" class="text-center text-muted py-4">No teachers found.</td></tr>`;
      return;
    }
    res.items.forEach((t) => {
      state.teachersById[t.id] = t;
    });
    tbody.innerHTML = res.items
      .map(
        (t) => `
        <tr>
          <td><code>${escapeHtml(t.employee_id)}</code></td>
          <td>
            <div class="fw-semibold">${escapeHtml(t.full_name)}</div>
            <small class="text-muted">${escapeHtml(t.email)} • ${escapeHtml(t.phone)}</small>
          </td>
          <td>${escapeHtml(t.department)}</td>
          <td class="small">${escapeHtml(t.specialization || "-")}</td>
          <td><span class="badge bg-light text-dark border">${t.course_count}</span></td>
          <td>${t.is_active ? statusBadge("Active") : statusBadge("Inactive")}</td>
          <td class="text-end">
            <div class="btn-group btn-group-sm">
              <button class="btn btn-outline-primary" onclick="openEditTeacher(${t.id})"><i class="bi bi-pencil"></i></button>
              ${isAdmin ? `<button class="btn btn-outline-danger" onclick="deleteTeacher(${t.id})"><i class="bi bi-trash"></i></button>` : ""}
            </div>
          </td>
        </tr>`
      )
      .join("");
  } catch (err) {
    showToast(err.message, "danger");
  }
}

window.openEditTeacher = function (id) {
  const t = state.teachers.find((item) => item.id === id);
  if (!t) return;
  document.getElementById("teacherModalTitle").textContent = "Edit Teacher";
  document.getElementById("teacherPk").value = t.id;
  document.getElementById("teaEmpId").value = t.employee_id;
  document.getElementById("teaName").value = t.full_name;
  document.getElementById("teaEmail").value = t.email;
  document.getElementById("teaPhone").value = t.phone;
  document.getElementById("teaDept").value = t.department;
  document.getElementById("teaHireDate").value = t.hire_date;
  document.getElementById("teaSpec").value = t.specialization || "";
  getModal("teacherModal").show();
};

window.deleteTeacher = async function (id) {
  const t = state.teachersById[id];
  const label = t ? t.full_name : `#${id}`;
  if (!confirm(`Delete teacher "${label}"?`)) return;
  try {
    const res = await ApiClient.delete(`/api/v1/teachers/${id}`);
    showToast(res.message);
    await preloadDropdownData();
    await loadTeachers();
  } catch (err) {
    showToast(err.message, "danger");
  }
};

// ---------------------------------------------------------------------------
// Attendance
// ---------------------------------------------------------------------------

async function loadAttendanceRoster() {
  const courseId = document.getElementById("attCourseSelect").value;
  const tbody = document.getElementById("attRosterBody");
  if (!courseId) {
    tbody.innerHTML = `<tr><td colspan="4" class="text-center text-muted py-4">Please create a course first.</td></tr>`;
    return;
  }

  try {
    const res = await ApiClient.get(`/api/v1/students?course_id=${courseId}&page=1&page_size=100`);
    if (!res.items.length) {
      tbody.innerHTML = `<tr><td colspan="4" class="text-center text-muted py-4">No students enrolled in this course.</td></tr>`;
      return;
    }

    tbody.innerHTML = res.items
      .map(
        (s) => `
        <tr data-student-id="${s.id}">
          <td><code>${escapeHtml(s.student_id)}</code></td>
          <td class="fw-semibold">${escapeHtml(s.full_name)}</td>
          <td>
            <div class="btn-group btn-group-sm" role="group">
              <input type="radio" class="btn-check" name="att_${s.id}" id="att_p_${s.id}" value="Present" checked />
              <label class="btn btn-outline-success" for="att_p_${s.id}">Present</label>
              <input type="radio" class="btn-check" name="att_${s.id}" id="att_a_${s.id}" value="Absent" />
              <label class="btn btn-outline-danger" for="att_a_${s.id}">Absent</label>
            </div>
          </td>
          <td><input type="text" class="form-control form-control-sm att-remark" placeholder="Optional note" /></td>
        </tr>`
      )
      .join("");
  } catch (err) {
    showToast(err.message, "danger");
  }
}

async function loadAttendanceHistory() {
  const courseId = document.getElementById("attHistoryCourseFilter").value;
  const statusVal = document.getElementById("attHistoryStatusFilter").value;
  const attDate = document.getElementById("attHistoryDateFilter").value;

  const params = new URLSearchParams({ page: 1, page_size: 50 });
  if (courseId) params.set("course_id", courseId);
  if (statusVal) params.set("status", statusVal);
  if (attDate) params.set("attendance_date", attDate);

  try {
    const res = await ApiClient.get(`/api/v1/attendance?${params.toString()}`);
    const tbody = document.getElementById("attHistoryBody");
    if (!res.items.length) {
      tbody.innerHTML = `<tr><td colspan="5" class="text-center text-muted py-4">No attendance records found.</td></tr>`;
      return;
    }
    tbody.innerHTML = res.items
      .map(
        (a) => `
        <tr>
          <td>${escapeHtml(a.attendance_date)}</td>
          <td><strong>${escapeHtml(a.student_name)}</strong> <small class="text-muted">(${escapeHtml(a.student_code)})</small></td>
          <td>${escapeHtml(a.course_code)} — ${escapeHtml(a.course_name)}</td>
          <td>${statusBadge(a.status)}</td>
          <td class="small text-muted">${escapeHtml(a.remarks || "-")}</td>
        </tr>`
      )
      .join("");
  } catch (err) {
    showToast(err.message, "danger");
  }
}

async function loadAttendanceSummary() {
  try {
    const rows = await ApiClient.get("/api/v1/attendance/summary");
    const tbody = document.getElementById("attSummaryBody");
    if (!rows.length) {
      tbody.innerHTML = `<tr><td colspan="5" class="text-center text-muted py-4">No summary data available.</td></tr>`;
      return;
    }
    tbody.innerHTML = rows
      .map((r) => {
        const barColor = r.attendance_percentage >= 75 ? "bg-success" : r.attendance_percentage >= 50 ? "bg-warning" : "bg-danger";
        return `
          <tr>
            <td><code>${escapeHtml(r.student_code)}</code></td>
            <td class="fw-semibold">${escapeHtml(r.student_name)}</td>
            <td>${escapeHtml(r.course_name || "Unassigned")}</td>
            <td>${r.present_count} / ${r.total_classes}</td>
            <td>
              <div class="d-flex align-items-center gap-2">
                <div class="progress flex-grow-1" style="height: 8px;">
                  <div class="progress-bar ${barColor}" style="width: ${r.attendance_percentage}%"></div>
                </div>
                <span class="small fw-bold" style="width: 48px;">${r.attendance_percentage}%</span>
              </div>
            </td>
          </tr>`;
      })
      .join("");
  } catch (err) {
    showToast(err.message, "danger");
  }
}

// ---------------------------------------------------------------------------
// Marks & Student Reports
// ---------------------------------------------------------------------------

async function loadMarks() {
  const studentId = document.getElementById("marksStudentFilter").value;
  const courseId = document.getElementById("marksCourseFilter").value;
  const params = new URLSearchParams({ page: 1, page_size: 50 });
  if (studentId) params.set("student_id", studentId);
  if (courseId) params.set("course_id", courseId);

  try {
    const res = await ApiClient.get(`/api/v1/marks?${params.toString()}`);
    const isAdmin = state.user?.role === "admin";
    const tbody = document.getElementById("marksTableBody");
    if (!res.items.length) {
      tbody.innerHTML = `<tr><td colspan="8" class="text-center text-muted py-4">No marks recorded yet.</td></tr>`;
      return;
    }
    res.items.forEach((m) => {
      state.marksById[m.id] = m;
    });
    tbody.innerHTML = res.items
      .map(
        (m) => `
        <tr>
          <td><strong>${escapeHtml(m.student_name)}</strong> <small class="text-muted">(${escapeHtml(m.student_code)})</small></td>
          <td><span class="badge bg-primary-subtle text-primary">${escapeHtml(m.course_code)}</span></td>
          <td>${escapeHtml(m.subject_name)}</td>
          <td class="small">${escapeHtml(m.exam_type)}</td>
          <td class="fw-semibold">${m.marks_obtained} / ${m.max_marks}</td>
          <td>${m.percentage}%</td>
          <td><span class="badge bg-light text-dark border fw-bold">${escapeHtml(m.grade)}</span></td>
          <td class="text-end">
            <div class="btn-group btn-group-sm">
              <button class="btn btn-outline-primary" onclick="openEditMark(${m.id})"><i class="bi bi-pencil"></i></button>
              ${isAdmin ? `<button class="btn btn-outline-danger" onclick="deleteMark(${m.id})"><i class="bi bi-trash"></i></button>` : ""}
            </div>
          </td>
        </tr>`
      )
      .join("");
  } catch (err) {
    showToast(err.message, "danger");
  }
}

window.openEditMark = function (id) {
  const m = state.marksById[id];
  if (!m) return;
  document.getElementById("markModalTitle").textContent = "Update Marks";
  document.getElementById("markPk").value = m.id;
  document.getElementById("markStudentId").value = m.student_id;
  document.getElementById("markStudentId").disabled = true;
  document.getElementById("markCourseId").value = m.course_id;
  document.getElementById("markCourseId").disabled = true;
  document.getElementById("markSubject").value = m.subject_name;
  document.getElementById("markExamType").value = m.exam_type;
  document.getElementById("markObtained").value = m.marks_obtained;
  document.getElementById("markMax").value = m.max_marks;
  document.getElementById("markDate").value = m.exam_date;
  document.getElementById("markRemarks").value = m.remarks || "";
  getModal("markModal").show();
};

window.deleteMark = async function (id) {
  if (!confirm("Delete this marks record?")) return;
  try {
    const res = await ApiClient.delete(`/api/v1/marks/${id}`);
    showToast(res.message);
    await loadMarks();
  } catch (err) {
    showToast(err.message, "danger");
  }
};

async function generateStudentReport(studentId) {
  if (!studentId) return;
  try {
    const r = await ApiClient.get(`/api/v1/marks/report/${studentId}`);
    const rowsHtml = r.marks_breakdown.length
      ? r.marks_breakdown
          .map(
            (m) => `
          <tr>
            <td>${escapeHtml(m.subject_name)}</td>
            <td>${escapeHtml(m.exam_type)}</td>
            <td>${escapeHtml(m.exam_date)}</td>
            <td>${m.marks_obtained} / ${m.max_marks}</td>
            <td>${m.percentage}%</td>
            <td><strong>${escapeHtml(m.grade)}</strong></td>
          </tr>`
          )
          .join("")
      : `<tr><td colspan="6" class="text-center text-muted py-3">No exam records available.</td></tr>`;

    document.getElementById("studentReportCardContainer").innerHTML = `
      <div class="card border-0 shadow-sm">
        <div class="card-body p-4">
          <div class="d-flex flex-wrap justify-content-between align-items-start border-bottom pb-3 mb-4">
            <div>
              <span class="badge bg-primary mb-2">OFFICIAL ACADEMIC REPORT</span>
              <h4 class="fw-bold mb-1">${escapeHtml(r.full_name)}</h4>
              <div class="text-muted small">${escapeHtml(r.student_code)} • ${escapeHtml(r.email)} • Course: ${escapeHtml(r.course_code || "")} ${escapeHtml(r.course_name || "Unassigned")}</div>
            </div>
            <div class="text-md-end mt-2 mt-md-0">
              <div class="small text-muted">Result Status</div>
              <div class="fs-5">${statusBadge(r.result_status)}</div>
            </div>
          </div>

          <div class="row g-3 mb-4">
            <div class="col-6 col-md-3">
              <div class="p-3 bg-light rounded border">
                <div class="small text-muted">Total Marks</div>
                <div class="fs-5 fw-bold">${r.total_marks_obtained} / ${r.total_max_marks}</div>
              </div>
            </div>
            <div class="col-6 col-md-3">
              <div class="p-3 bg-light rounded border">
                <div class="small text-muted">Percentage</div>
                <div class="fs-5 fw-bold text-primary">${r.overall_percentage}%</div>
              </div>
            </div>
            <div class="col-6 col-md-3">
              <div class="p-3 bg-light rounded border">
                <div class="small text-muted">Overall Grade</div>
                <div class="fs-5 fw-bold text-success">${escapeHtml(r.overall_grade)}</div>
              </div>
            </div>
            <div class="col-6 col-md-3">
              <div class="p-3 bg-light rounded border">
                <div class="small text-muted">Attendance</div>
                <div class="fs-5 fw-bold">${r.attendance_percentage}% (${r.present_classes}/${r.total_classes})</div>
              </div>
            </div>
          </div>

          <h6 class="fw-bold mb-2">Subject-Wise Marks Breakdown</h6>
          <div class="table-responsive">
            <table class="table table-bordered align-middle mb-0">
              <thead class="table-light">
                <tr>
                  <th>Subject</th>
                  <th>Exam Type</th>
                  <th>Date</th>
                  <th>Marks</th>
                  <th>Percentage</th>
                  <th>Grade</th>
                </tr>
              </thead>
              <tbody>${rowsHtml}</tbody>
            </table>
          </div>
        </div>
      </div>
    `;
  } catch (err) {
    showToast(err.message, "danger");
  }
}

// ---------------------------------------------------------------------------
// SRE Health & Readiness Probes
// ---------------------------------------------------------------------------

async function checkHealthStatus() {
  try {
    const ready = await fetch(ApiClient.resolveUrl("/ready"));
    const ok = ready.ok;
    const dot = document.getElementById("sidebarHealthDot");
    const txt = document.getElementById("sidebarHealthText");
    dot.className = `status-dot ${ok ? "bg-success" : "bg-danger"}`;
    txt.textContent = ok ? "API & DB Ready" : "DB Degraded";
  } catch {
    document.getElementById("sidebarHealthDot").className = "status-dot bg-danger";
    document.getElementById("sidebarHealthText").textContent = "API Unreachable";
  }
}

async function loadSreDiagnostics() {
  try {
    const [hRes, rRes] = await Promise.all([
      fetch(ApiClient.resolveUrl("/health")),
      fetch(ApiClient.resolveUrl("/ready")),
    ]);
    document.getElementById("sreHealthJson").textContent = JSON.stringify(await hRes.json(), null, 2);
    document.getElementById("sreReadyJson").textContent = JSON.stringify(await rRes.json(), null, 2);
  } catch (err) {
    showToast(err.message, "danger");
  }
}

// ---------------------------------------------------------------------------
// Event Wiring
// ---------------------------------------------------------------------------

function closeMobileSidebar() {
  document.getElementById("sidebar").classList.remove("open");
  document.getElementById("sidebarBackdrop").classList.add("d-none");
}

function bindEvents() {
  // Login Form
  document.getElementById("loginForm").addEventListener("submit", async (e) => {
    e.preventDefault();
    const btn = document.getElementById("loginSubmitBtn");
    const spinner = document.getElementById("loginSpinner");
    const alertEl = document.getElementById("loginAlert");
    alertEl.classList.add("d-none");
    btn.disabled = true;
    spinner.classList.remove("d-none");

    try {
      const username = document.getElementById("loginUsername").value.trim();
      const password = document.getElementById("loginPassword").value;
      const res = await ApiClient.post("/api/v1/auth/login", { username, password }, { skipAuth: true });
      ApiClient.setSession(res.access_token, res.user);
      state.user = res.user;
      await showDashboardShell();
      showToast(`Welcome back, ${res.user.full_name}!`);
    } catch (err) {
      alertEl.textContent = err.message;
      alertEl.classList.remove("d-none");
    } finally {
      btn.disabled = false;
      spinner.classList.add("d-none");
    }
  });

  // Logout
  document.getElementById("logoutBtn").addEventListener("click", async (e) => {
    e.preventDefault();
    try {
      await ApiClient.post("/api/v1/auth/logout", {});
    } catch {
      // ignore if token already expired
    }
    ApiClient.clearSession();
    state.user = null;
    showLoginScreen();
  });

  // Sidebar Navigation
  document.querySelectorAll(".sidebar-nav .nav-item").forEach((item) => {
    item.addEventListener("click", (e) => {
      e.preventDefault();
      navigateTo(item.dataset.section);
    });
  });

  document.querySelectorAll("[data-jump]").forEach((btn) => {
    btn.addEventListener("click", () => navigateTo(btn.dataset.jump));
  });

  document.getElementById("openSidebarBtn").addEventListener("click", () => {
    document.getElementById("sidebar").classList.add("open");
    document.getElementById("sidebarBackdrop").classList.remove("d-none");
  });
  document.getElementById("closeSidebarBtn").addEventListener("click", closeMobileSidebar);
  document.getElementById("sidebarBackdrop").addEventListener("click", closeMobileSidebar);

  document.getElementById("refreshAllBtn").addEventListener("click", async (e) => {
    e.preventDefault();
    await preloadDropdownData();
    await navigateTo(state.currentSection);
    showToast("Data refreshed");
  });

  // Students Filters & Modal
  ["studentSearchInput", "studentCourseFilter", "studentStatusFilter", "studentGenderFilter"].forEach((id) => {
    document.getElementById(id).addEventListener("input", () => {
      state.studentPage = 1;
      loadStudents();
    });
  });

  document.getElementById("addStudentBtn").addEventListener("click", () => {
    document.getElementById("studentForm").reset();
    document.getElementById("studentPk").value = "";
    document.getElementById("studentModalTitle").textContent = "Add Student";
    document.getElementById("stuAdmission").value = new Date().toISOString().split("T")[0];
    getModal("studentModal").show();
  });

  document.getElementById("studentForm").addEventListener("submit", async (e) => {
    e.preventDefault();
    const pk = document.getElementById("studentPk").value;
    const courseVal = document.getElementById("stuCourseId").value;
    const payload = {
      student_id: document.getElementById("stuCode").value.trim(),
      full_name: document.getElementById("stuName").value.trim(),
      email: document.getElementById("stuEmail").value.trim(),
      phone_number: document.getElementById("stuPhone").value.trim(),
      date_of_birth: document.getElementById("stuDob").value,
      gender: document.getElementById("stuGender").value,
      admission_date: document.getElementById("stuAdmission").value,
      course_id: courseVal ? Number(courseVal) : null,
      status: document.getElementById("stuStatus").value,
      address: document.getElementById("stuAddress").value.trim(),
    };
    try {
      if (pk) {
        await ApiClient.put(`/api/v1/students/${pk}`, payload);
        showToast("Student updated successfully");
      } else {
        await ApiClient.post("/api/v1/students", payload);
        showToast("Student added successfully");
      }
      getModal("studentModal").hide();
      await preloadDropdownData();
      await loadStudents();
    } catch (err) {
      showToast(err.message, "danger");
    }
  });

  document.getElementById("profileOpenReportBtn").addEventListener("click", async () => {
    const sid = state.activeProfileStudentId;
    getModal("studentProfileModal").hide();
    await navigateTo("marks");
    document.getElementById("reportTabBtn").click();
    document.getElementById("reportStudentSelect").value = String(sid);
    await generateStudentReport(sid);
  });

  // Courses
  document.getElementById("courseSearchInput").addEventListener("input", loadCourses);
  document.getElementById("addCourseBtn").addEventListener("click", () => {
    document.getElementById("courseForm").reset();
    document.getElementById("coursePk").value = "";
    document.getElementById("courseModalTitle").textContent = "Add Course";
    getModal("courseModal").show();
  });

  document.getElementById("courseForm").addEventListener("submit", async (e) => {
    e.preventDefault();
    const pk = document.getElementById("coursePk").value;
    const teacherVal = document.getElementById("courseTeacherId").value;
    const payload = {
      code: document.getElementById("courseCode").value.trim(),
      name: document.getElementById("courseName").value.trim(),
      department: document.getElementById("courseDept").value.trim(),
      credits: Number(document.getElementById("courseCredits").value),
      teacher_id: teacherVal ? Number(teacherVal) : null,
      description: document.getElementById("courseDesc").value.trim() || null,
    };
    try {
      if (pk) {
        await ApiClient.put(`/api/v1/courses/${pk}`, payload);
        showToast("Course updated");
      } else {
        await ApiClient.post("/api/v1/courses", payload);
        showToast("Course created");
      }
      getModal("courseModal").hide();
      await preloadDropdownData();
      await loadCourses();
    } catch (err) {
      showToast(err.message, "danger");
    }
  });

  document.getElementById("openAssignStudentsBtn").addEventListener("click", () => {
    const listEl = document.getElementById("assignStudentsChecklist");
    listEl.innerHTML = state.allStudents
      .map(
        (s) => `
        <div class="form-check">
          <input class="form-check-input assign-stu-cb" type="checkbox" value="${s.id}" id="assign_stu_${s.id}" />
          <label class="form-check-label small" for="assign_stu_${s.id}">
            <strong>${escapeHtml(s.student_id)}</strong> — ${escapeHtml(s.full_name)}
            <span class="text-muted">(${escapeHtml(s.course_code || "Unassigned")})</span>
          </label>
        </div>`
      )
      .join("");
    getModal("assignStudentsModal").show();
  });

  document.getElementById("assignStudentsForm").addEventListener("submit", async (e) => {
    e.preventDefault();
    const courseId = document.getElementById("assignCourseSelect").value;
    const ids = Array.from(document.querySelectorAll(".assign-stu-cb:checked")).map((cb) => Number(cb.value));
    if (!ids.length) {
      showToast("Select at least one student", "warning");
      return;
    }
    try {
      const res = await ApiClient.post(`/api/v1/courses/${courseId}/assign-students`, { student_ids: ids });
      showToast(res.message);
      getModal("assignStudentsModal").hide();
      await preloadDropdownData();
      await loadCourses();
    } catch (err) {
      showToast(err.message, "danger");
    }
  });

  // Teachers
  document.getElementById("teacherSearchInput").addEventListener("input", loadTeachers);
  document.getElementById("addTeacherBtn").addEventListener("click", () => {
    document.getElementById("teacherForm").reset();
    document.getElementById("teacherPk").value = "";
    document.getElementById("teacherModalTitle").textContent = "Add Teacher";
    document.getElementById("teaHireDate").value = new Date().toISOString().split("T")[0];
    getModal("teacherModal").show();
  });

  document.getElementById("teacherForm").addEventListener("submit", async (e) => {
    e.preventDefault();
    const pk = document.getElementById("teacherPk").value;
    const payload = {
      employee_id: document.getElementById("teaEmpId").value.trim(),
      full_name: document.getElementById("teaName").value.trim(),
      email: document.getElementById("teaEmail").value.trim(),
      phone: document.getElementById("teaPhone").value.trim(),
      department: document.getElementById("teaDept").value.trim(),
      hire_date: document.getElementById("teaHireDate").value,
      specialization: document.getElementById("teaSpec").value.trim() || null,
    };
    try {
      if (pk) {
        await ApiClient.put(`/api/v1/teachers/${pk}`, payload);
        showToast("Teacher updated");
      } else {
        await ApiClient.post("/api/v1/teachers", payload);
        showToast("Teacher added");
      }
      getModal("teacherModal").hide();
      await preloadDropdownData();
      await loadTeachers();
    } catch (err) {
      showToast(err.message, "danger");
    }
  });

  // Attendance
  document.getElementById("loadRosterBtn").addEventListener("click", loadAttendanceRoster);
  document.getElementById("attCourseSelect").addEventListener("change", loadAttendanceRoster);

  document.getElementById("markAllPresentBtn").addEventListener("click", () => {
    document.querySelectorAll("#attRosterBody tr[data-student-id]").forEach((row) => {
      const sid = row.dataset.studentId;
      const presentRadio = document.getElementById(`att_p_${sid}`);
      if (presentRadio) presentRadio.checked = true;
    });
  });

  document.getElementById("saveBulkAttendanceBtn").addEventListener("click", async () => {
    const courseId = Number(document.getElementById("attCourseSelect").value);
    const attDate = document.getElementById("attDateInput").value;
    const rows = Array.from(document.querySelectorAll("#attRosterBody tr[data-student-id]"));
    if (!rows.length) {
      showToast("No students loaded in roster", "warning");
      return;
    }
    const records = rows.map((row) => {
      const sid = Number(row.dataset.studentId);
      const checked = row.querySelector(`input[name="att_${sid}"]:checked`);
      const remarks = row.querySelector(".att-remark").value.trim() || null;
      return {
        student_id: sid,
        status: checked ? checked.value : "Present",
        remarks,
      };
    });

    try {
      const res = await ApiClient.post("/api/v1/attendance/bulk", {
        course_id: courseId,
        attendance_date: attDate,
        records,
      });
      showToast(res.message);
    } catch (err) {
      showToast(err.message, "danger");
    }
  });

  document.getElementById("attHistoryTabBtn").addEventListener("click", loadAttendanceHistory);
  document.getElementById("attSummaryTabBtn").addEventListener("click", loadAttendanceSummary);
  ["attHistoryCourseFilter", "attHistoryStatusFilter", "attHistoryDateFilter"].forEach((id) => {
    document.getElementById(id).addEventListener("change", loadAttendanceHistory);
  });
  document.getElementById("attHistoryClearBtn").addEventListener("click", () => {
    document.getElementById("attHistoryCourseFilter").value = "";
    document.getElementById("attHistoryStatusFilter").value = "";
    document.getElementById("attHistoryDateFilter").value = "";
    loadAttendanceHistory();
  });

  // Marks & Reports
  ["marksStudentFilter", "marksCourseFilter"].forEach((id) => {
    document.getElementById(id).addEventListener("change", loadMarks);
  });

  document.getElementById("addMarkBtn").addEventListener("click", () => {
    document.getElementById("markForm").reset();
    document.getElementById("markPk").value = "";
    document.getElementById("markStudentId").disabled = false;
    document.getElementById("markCourseId").disabled = false;
    document.getElementById("markMax").value = "100";
    document.getElementById("markDate").value = new Date().toISOString().split("T")[0];
    document.getElementById("markModalTitle").textContent = "Add Marks";
    getModal("markModal").show();
  });

  document.getElementById("markForm").addEventListener("submit", async (e) => {
    e.preventDefault();
    const pk = document.getElementById("markPk").value;
    try {
      if (pk) {
        await ApiClient.put(`/api/v1/marks/${pk}`, {
          subject_name: document.getElementById("markSubject").value.trim(),
          exam_type: document.getElementById("markExamType").value,
          marks_obtained: Number(document.getElementById("markObtained").value),
          max_marks: Number(document.getElementById("markMax").value),
          exam_date: document.getElementById("markDate").value,
          remarks: document.getElementById("markRemarks").value.trim() || null,
        });
        showToast("Marks updated");
      } else {
        await ApiClient.post("/api/v1/marks", {
          student_id: Number(document.getElementById("markStudentId").value),
          course_id: Number(document.getElementById("markCourseId").value),
          subject_name: document.getElementById("markSubject").value.trim(),
          exam_type: document.getElementById("markExamType").value,
          marks_obtained: Number(document.getElementById("markObtained").value),
          max_marks: Number(document.getElementById("markMax").value),
          exam_date: document.getElementById("markDate").value,
          remarks: document.getElementById("markRemarks").value.trim() || null,
        });
        showToast("Marks added");
      }
      getModal("markModal").hide();
      await loadMarks();
    } catch (err) {
      showToast(err.message, "danger");
    }
  });

  document.getElementById("generateReportBtn").addEventListener("click", () => {
    generateStudentReport(document.getElementById("reportStudentSelect").value);
  });

  document.getElementById("reportTabBtn").addEventListener("click", () => {
    const sid = document.getElementById("reportStudentSelect").value;
    if (sid) generateStudentReport(sid);
  });

  document.getElementById("refreshSreBtn").addEventListener("click", loadSreDiagnostics);
}

document.addEventListener("DOMContentLoaded", initApp);
