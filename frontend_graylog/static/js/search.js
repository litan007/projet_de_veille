(function () {
  "use strict";
  const GL = window.GL;
  let chart, allMessages = [], page = 1;
  const perPage = 6;

  function renderTable() {
    const st = GL.paginate(allMessages, page, perPage);
    page = st.page;
    document.getElementById("messagesBody").innerHTML = st.items.map(m => `<tr>
      <td class="gl-mono muted">${GL.esc(m.timestamp)}</td>
      <td>${GL.esc(m.source)}</td>
      <td>${GL.levelPill(m.level)}</td>
      <td>${GL.esc(m.message)}</td>
    </tr>`).join("") || '<tr><td colspan="4" class="gl-empty">Aucun message trouvé.</td></tr>';
    GL.renderPagination(document.getElementById("searchPagination"), st, p => { page = p; renderTable(); });
  }

  async function load() {
    const q = document.getElementById("searchQuery").value.trim();
    const range = document.getElementById("searchRange").value;
    try {
      const data = await GL.api(`/api/search?q=${encodeURIComponent(q)}&range=${encodeURIComponent(range)}`);
      document.getElementById("searchCount").textContent = `Found ${GL.fmtNum(data.total)} messages`;
      allMessages = data.messages || [];
      page = 1;
      renderTable();

      const ctx = document.getElementById("histogramChart");
      if (chart) chart.destroy();
      chart = new Chart(ctx, {
        type: "bar",
        data: {
          labels: data.histogram.labels,
          datasets: [
            { label: "INFO", data: data.histogram.info, backgroundColor: "rgba(55,214,92,.72)", hoverBackgroundColor: "#37D65C", stack: "m", barPercentage: 0.72, categoryPercentage: 0.78, borderRadius: 4, borderSkipped: false },
            { label: "WARN", data: data.histogram.warn, backgroundColor: "rgba(255,200,87,.78)", hoverBackgroundColor: "#FFC857", stack: "m", barPercentage: 0.72, categoryPercentage: 0.78, borderRadius: 4, borderSkipped: false },
            { label: "ERROR", data: data.histogram.error, backgroundColor: "rgba(255,92,92,.78)", hoverBackgroundColor: "#FF5C5C", stack: "m", barPercentage: 0.72, categoryPercentage: 0.78, borderRadius: 4, borderSkipped: false }
          ]
        },
        options: {
          responsive: true, maintainAspectRatio: false, animation: { duration: 600 },
          plugins: { legend: { align: "end", labels: { color: "#A6ADB4", boxWidth: 8, usePointStyle: true, padding: 16 } } },
          scales: {
            x: { stacked: true, ticks: { color: "#8291A0", maxRotation: 0, maxTicksLimit: 12, padding: 10 }, grid: { display: false }, border: { display: false } },
            y: { stacked: true, ticks: { color: "#8291A0", padding: 10 }, grid: { color: "rgba(148,163,184,.09)", drawTicks: false }, border: { display: false }, beginAtZero: true }
          }
        }
      });
    } catch (e) { GL.toast(e.message, "error"); }
  }

  document.getElementById("searchBtn").addEventListener("click", load);
  document.getElementById("searchQuery").addEventListener("keydown", e => { if (e.key === "Enter") load(); });
  document.getElementById("searchRange").addEventListener("change", load);
  load();
})();
