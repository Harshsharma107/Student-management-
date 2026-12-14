/**
 * Chart.js rendering helpers for Dashboard analytics.
 */

let attendanceChartInstance = null;
let courseChartInstance = null;

function renderDashboardCharts(summary) {
  const trendCanvas = document.getElementById("attendanceTrendChart");
  const courseCanvas = document.getElementById("courseDistributionChart");
  if (!trendCanvas || !courseCanvas || typeof Chart === "undefined") return;

  // 1. Attendance Trend Chart (Grouped Bar)
  const labels = (summary.attendance_trend || []).map((p) => p.date);
  const presentData = (summary.attendance_trend || []).map((p) => p.present);
  const absentData = (summary.attendance_trend || []).map((p) => p.absent);

  if (attendanceChartInstance) {
    attendanceChartInstance.destroy();
  }
  attendanceChartInstance = new Chart(trendCanvas, {
    type: "bar",
    data: {
      labels,
      datasets: [
        {
          label: "Present",
          data: presentData,
          backgroundColor: "#2563eb",
          borderRadius: 6,
          barPercentage: 0.65,
        },
        {
          label: "Absent",
          data: absentData,
          backgroundColor: "#cbd5e1",
          borderRadius: 6,
          barPercentage: 0.65,
        },
      ],
    },
    options: {
      responsive: true,
      maintainAspectRatio: false,
      plugins: {
        legend: { position: "top", align: "end" },
      },
      scales: {
        y: {
          beginAtZero: true,
          ticks: { precision: 0 },
          grid: { color: "#f1f5f9" },
        },
        x: {
          grid: { display: false },
        },
      },
    },
  });

  // 2. Course Enrollment Doughnut Chart
  const courseLabels = (summary.course_enrollment || []).map(
    (c) => `${c.course_code}`
  );
  const courseCounts = (summary.course_enrollment || []).map(
    (c) => c.student_count
  );
  const palette = ["#2563eb", "#0ea5e9", "#6366f1", "#10b981", "#f59e0b", "#64748b"];

  if (courseChartInstance) {
    courseChartInstance.destroy();
  }
  courseChartInstance = new Chart(courseCanvas, {
    type: "doughnut",
    data: {
      labels: courseLabels,
      datasets: [
        {
          data: courseCounts,
          backgroundColor: palette.slice(0, Math.max(1, courseLabels.length)),
          borderWidth: 2,
          borderColor: "#ffffff",
        },
      ],
    },
    options: {
      responsive: true,
      maintainAspectRatio: false,
      cutout: "66%",
      plugins: {
        legend: {
          position: "bottom",
          labels: { usePointStyle: true, padding: 14 },
        },
      },
    },
  });
}
