(function () {
  "use strict";
  const GL = window.GL;
  let chart;
  async function load() {
    try {
      const data = await GL.api("/api/overview");
      document.getElementById("statTotal").textContent = data.stats.total_messages;
      document.getElementById("statWarnings").textContent = GL.fmtNum(data.stats.warnings);
      document.getElementById("statErrors").textContent = GL.fmtNum(data.stats.errors);

      const ctx = document.getElementById("activityChart");
      if (chart) chart.destroy();
      const mkGrad = (color, a1, a2) => {
        const g = ctx.getContext("2d").createLinearGradient(0, 0, 0, 260);
        g.addColorStop(0, `rgba(${color},${a1})`); g.addColorStop(1, `rgba(${color},${a2})`);
        return g;
      };
      chart = new Chart(ctx, {
        type: "line",
        data: {
          labels: data.activity.labels,
          datasets: [
            { label: "Messages", data: data.activity.messages, borderColor: "#37D65C", backgroundColor: mkGrad("55,214,92", .24, .005), tension: .4, fill: true, pointRadius: 0, pointHoverRadius: 5, pointHoverBorderWidth: 3, pointBackgroundColor: "#141A20", pointHoverBackgroundColor: "#37D65C", pointHoverBorderColor: "#F5F7FA", borderWidth: 2.5 },
            { label: "Errors", data: data.activity.errors, borderColor: "#FF5C5C", backgroundColor: mkGrad("255,92,92", .18, .005), tension: .4, fill: "-1", pointRadius: 0, pointHoverRadius: 5, pointHoverBorderWidth: 3, pointBackgroundColor: "#141A20", pointHoverBackgroundColor: "#FF5C5C", pointHoverBorderColor: "#F5F7FA", borderWidth: 2.5 }
          ]
        },
        options: {
          responsive: true, maintainAspectRatio: false, animation: { duration: 700 },
          interaction: { mode: "nearest", axis: "x", intersect: false },
          plugins: { legend: { align: "end", labels: { color: "#A6ADB4", boxWidth: 8, usePointStyle: true, padding: 16 } }, tooltip: { padding: 12, cornerRadius: 10 } },
          scales: {
            x: { ticks: { color: "#8291A0", maxTicksLimit: 12, padding: 10 }, grid: { display: false }, border: { display: false } },
            y: { ticks: { color: "#8291A0", padding: 10 }, grid: { color: "rgba(148,163,184,.09)", drawTicks: false }, border: { display: false }, beginAtZero: true }
          }
        }
      });

      const body = document.getElementById("recentBody");
      body.innerHTML = data.recent.map(m => `<tr>
        <td class="gl-mono muted">${GL.esc(m.timestamp)}</td>
        <td>${GL.esc(m.source)}</td>
        <td>${GL.levelPill(m.level)}</td>
        <td>${GL.esc(m.message)}</td>
      </tr>`).join("") || '<tr><td colspan="4" class="gl-empty">Aucune activité récente.</td></tr>';
    } catch (e) { GL.toast(e.message, "error"); }
  }
  document.querySelectorAll(".gl-range-switch button").forEach(button => {
    button.addEventListener("click", () => {
      document.querySelectorAll(".gl-range-switch button").forEach(item => item.classList.remove("active"));
      button.classList.add("active");
    });
  });
  load();
})();
