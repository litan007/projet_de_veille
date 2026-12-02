(function () {
  "use strict";
  window.GL = window.GL || {};

  GL.toast = function (msg, type) {
    const wrap = document.getElementById("glToast");
    if (!wrap) return;
    const el = document.createElement("div");
    el.className = "gl-toast " + (type || "info");
    el.textContent = msg;
    wrap.appendChild(el);
    setTimeout(() => { el.style.opacity = "0"; setTimeout(() => el.remove(), 250); }, 2800);
  };

  GL.api = async function (url, opts) {
    const res = await fetch(url, Object.assign({ headers: { "Accept": "application/json" } }, opts || {}));
    const ct = res.headers.get("content-type") || "";
    const data = ct.includes("application/json") ? await res.json() : null;
    if (!res.ok) {
      const err = (data && (data.error || data.message)) || ("Erreur HTTP " + res.status);
      throw new Error(err);
    }
    return data;
  };

  GL.esc = function (s) {
    return String(s == null ? "" : s)
      .replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;")
      .replace(/"/g, "&quot;").replace(/'/g, "&#39;");
  };

  GL.fmtNum = function (n) {
    if (n == null || n === "") return "-";
    const num = Number(n);
    return Number.isFinite(num) ? num.toLocaleString("fr-FR") : String(n);
  };

  GL.statusDot = function (status) {
    const s = String(status || "").toLowerCase();
    const cls = (s === "running" || s === "enabled" || s === "healthy") ? "running" : (s === "stopped" || s === "disabled" || s === "error") ? "stopped" : "running";
    return '<span class="gl-status ' + GL.esc(cls) + '"><span class="dot"></span>' + GL.esc(status) + '</span>';
  };

  GL.levelPill = function (level) {
    const l = String(level || "").toUpperCase();
    const cls = l === "ERROR" ? "error" : l === "WARN" || l === "WARNING" ? "warn" : "info";
    return '<span class="gl-pill ' + cls + '">' + GL.esc(l) + '</span>';
  };

  GL.confirm = function (msg) { return window.confirm(msg); };

  GL.paginate = function (items, page, perPage) {
    const total = items.length;
    const pages = Math.max(1, Math.ceil(total / perPage));
    const p = Math.min(Math.max(1, page), pages);
    return { page: p, pages, total, items: items.slice((p - 1) * perPage, p * perPage) };
  };

  GL.renderPagination = function (container, state, onPage) {
    if (!container) return;
    if (state.pages <= 1) { container.innerHTML = ""; return; }
    let html = '<button class="gl-page-btn" data-p="' + (state.page - 1) + '" ' + (state.page <= 1 ? "disabled" : "") + '>Prev</button>';
    for (let i = 1; i <= state.pages; i++) {
      html += '<button class="gl-page-btn ' + (i === state.page ? "active" : "") + '" data-p="' + i + '">' + i + '</button>';
    }
    html += '<button class="gl-page-btn" data-p="' + (state.page + 1) + '" ' + (state.page >= state.pages ? "disabled" : "") + '>Next</button>';
    container.innerHTML = html;
    container.querySelectorAll("[data-p]").forEach(btn => {
      btn.addEventListener("click", () => { const p = Number(btn.getAttribute("data-p")); if (p >= 1 && p <= state.pages) onPage(p); });
    });
  };

  if (window.Chart) {
    Chart.defaults.color = "#94A3B2";
    Chart.defaults.font.family = '"DM Sans", "Segoe UI", system-ui, sans-serif';
    Chart.defaults.font.size = 11;
    Chart.defaults.animation.duration = 650;
    Chart.defaults.animation.easing = "easeOutQuart";
    Chart.defaults.plugins.legend.labels.usePointStyle = true;
    Chart.defaults.plugins.legend.labels.boxWidth = 7;
    Chart.defaults.plugins.legend.labels.boxHeight = 7;
    Chart.defaults.plugins.legend.labels.padding = 18;
    Chart.defaults.plugins.legend.labels.color = "#9AA8B6";
    Chart.defaults.plugins.legend.labels.font = { size: 11, weight: 600 };
    Chart.defaults.plugins.tooltip.backgroundColor = "rgba(11,16,22,.96)";
    Chart.defaults.plugins.tooltip.borderColor = "rgba(148,163,184,.18)";
    Chart.defaults.plugins.tooltip.borderWidth = 1;
    Chart.defaults.plugins.tooltip.padding = 12;
    Chart.defaults.plugins.tooltip.cornerRadius = 10;
    Chart.defaults.plugins.tooltip.titleColor = "#F8FAFC";
    Chart.defaults.plugins.tooltip.bodyColor = "#CBD5E1";
    Chart.defaults.plugins.tooltip.titleFont = { size: 12, weight: 700 };
    Chart.defaults.plugins.tooltip.bodyFont = { size: 11, weight: 500 };
    Chart.defaults.plugins.tooltip.displayColors = true;
    Chart.defaults.plugins.tooltip.usePointStyle = true;
    Chart.defaults.plugins.tooltip.caretSize = 0;
    Chart.defaults.elements.line.borderCapStyle = "round";
    Chart.defaults.elements.line.borderJoinStyle = "round";
    Chart.defaults.scale = Chart.defaults.scale || {};

    Chart.register({
      id: "glChartCenter",
      afterDraw(chart) {
        const config = chart.config.options.plugins && chart.config.options.plugins.glChartCenter;
        if (!config || chart.config.type !== "doughnut") return;
        const { ctx, chartArea } = chart;
        const x = (chartArea.left + chartArea.right) / 2;
        const y = (chartArea.top + chartArea.bottom) / 2;
        ctx.save();
        ctx.textAlign = "center";
        ctx.textBaseline = "middle";
        ctx.fillStyle = "#F5F7FA";
        ctx.font = `700 ${Math.max(18, Math.min(26, chartArea.width * .12))}px "DM Sans", sans-serif`;
        ctx.fillText(config.value, x, y - 5);
        ctx.fillStyle = "#98A4AF";
        ctx.font = '700 10px "DM Sans", sans-serif';
        ctx.fillText((config.label || "TOTAL").toUpperCase(), x, y + 18);
        ctx.restore();
      }
    });
  }
})();
