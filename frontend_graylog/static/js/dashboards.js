(function () {
  "use strict";
  const GL = window.GL;
  let mpmChart, levelsChart;
  const modal = new bootstrap.Modal(document.getElementById("dashModal"));

  async function load() {
    try {
      const data = await GL.api("/api/dashboards");
      const cards = document.getElementById("dashCards");
      cards.innerHTML = (data.dashboards || []).map(d => `
        <div class="col-md-4"><div class="gl-card h-100"><div class="gl-card-body">
          <div style="display:flex;align-items:center;gap:10px;margin-bottom:8px;"><i class="bi bi-speedometer2" style="color:#FF8A00"></i><strong>${GL.esc(d.title)}</strong></div>
          <div class="gl-muted">${GL.esc(d.description || "")}</div>
        </div></div></div>`).join("");

      document.getElementById("dTotal").textContent = data.stats.total_messages;
      document.getElementById("dSources").textContent = GL.fmtNum(data.stats.sources);
      document.getElementById("dStreams").textContent = GL.fmtNum(data.stats.streams);

      if (mpmChart) mpmChart.destroy();
      const mpm = data.messages_per_minute;
      const primary = mpm.primary || mpm.values || [];
      const secondary = mpm.secondary || primary.map(v => Math.max(0, Math.round(v * 0.7)));
      const c = document.getElementById("mpmChart").getContext("2d");
      const g1 = c.createLinearGradient(0,0,0,280); g1.addColorStop(0,"rgba(61,183,255,.28)"); g1.addColorStop(1,"rgba(61,183,255,.01)");
      const g2 = c.createLinearGradient(0,0,0,280); g2.addColorStop(0,"rgba(55,214,92,.24)"); g2.addColorStop(1,"rgba(55,214,92,.01)");
      mpmChart = new Chart(c, {
        type: "line",
        data: {
          labels: mpm.labels,
          datasets: [
            { label: "Ingested", data: primary, borderColor: "#3DB7FF", backgroundColor: g1, fill: true, tension: .4, pointRadius: 0, pointHitRadius: 12, pointHoverRadius: 5, pointBackgroundColor: "#141A20", pointHoverBorderWidth: 3, pointHoverBorderColor: "#F5F7FA", borderWidth: 2.5 },
            { label: "Processed", data: secondary, borderColor: "#37D65C", backgroundColor: g2, fill: "-1", tension: .4, pointRadius: 0, pointHitRadius: 12, pointHoverRadius: 5, pointBackgroundColor: "#141A20", pointHoverBorderWidth: 3, pointHoverBorderColor: "#F5F7FA", borderWidth: 2.5 }
          ]
        },
        options: {
          responsive: true, maintainAspectRatio: false, animation: { duration: 700 },
          interaction: { mode: "nearest", axis: "x", intersect: false },
          plugins: { legend: { align: "end", labels: { color: "#A6ADB4", boxWidth: 8, usePointStyle: true, padding: 16 } } },
          scales: {
            x: { ticks: { color: "#8291A0", padding: 10 }, grid: { display: false }, border: { display: false } },
            y: { ticks: { color: "#8291A0", padding: 10 }, grid: { color: "rgba(148,163,184,.09)", drawTicks: false }, border: { display: false }, beginAtZero: true }
          }
        }
      });

      if (levelsChart) levelsChart.destroy();
      levelsChart = new Chart(document.getElementById("levelsChart"), {
        type: "doughnut",
        data: {
          labels: data.log_levels.labels,
          datasets: [{ data: data.log_levels.values, backgroundColor: ["#3DB7FF", "#FFC857", "#FF5C5C"], borderColor: "#11171d", borderWidth: 3, hoverOffset: 8, spacing: 2, borderRadius: 5 }]
        },
        options: {
          responsive: true, maintainAspectRatio: false, cutout: "74%", rotation: -90, animation: { animateRotate: true, duration: 750 },
          plugins: {
            legend: { position: "bottom", labels: { color: "#A6ADB4", boxWidth: 8, usePointStyle: true, padding: 14 } },
            glChartCenter: { value: GL.fmtNum(data.log_levels.values.reduce((sum, value) => sum + Number(value || 0), 0)), label: "messages" }
          }
        }
      });
    } catch (e) { GL.toast(e.message, "error"); }
  }

  document.getElementById("btnCreateDash").addEventListener("click", () => { document.getElementById("dashTitle").value = ""; document.getElementById("dashDesc").value = ""; modal.show(); });
  document.getElementById("saveDashBtn").addEventListener("click", async () => {
    try {
      await GL.api("/api/dashboards", { method: "POST", headers: {"Content-Type":"application/json"}, body: JSON.stringify({ title: document.getElementById("dashTitle").value, description: document.getElementById("dashDesc").value }) });
      modal.hide(); GL.toast("Dashboard created", "success"); load();
    } catch (e) { GL.toast(e.message, "error"); }
  });
  load();
})();
