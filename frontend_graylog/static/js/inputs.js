(function () {
  "use strict";
  const GL = window.GL;
  const modal = new bootstrap.Modal(document.getElementById("inputModal"));

  async function load() {
    const q = document.getElementById("inputSearch").value.trim();
    const status = document.getElementById("inputStatusFilter").value;
    try {
      const data = await GL.api(`/api/inputs?q=${encodeURIComponent(q)}&status=${encodeURIComponent(status)}`);
      const typeSel = document.getElementById("inputTypeSelect");
      const modalType = document.getElementById("inputType");
      const types = data.types || [];
      if (typeSel.options.length <= 1) {
        types.forEach(t => { typeSel.add(new Option(t, t)); modalType.add(new Option(t, t)); });
      }
      document.getElementById("inputsBody").innerHTML = (data.inputs || []).map(i => `<tr>
        <td><strong>${GL.esc(i.title)}</strong></td><td class="muted">${GL.esc(i.type)}</td><td>${GL.esc(i.node)}</td>
        <td>${GL.statusDot(i.status)}</td><td>${GL.esc(i.throughput)}</td>
        <td><button class="gl-btn gl-btn-outline gl-btn-sm" data-del="${GL.esc(i.id)}"><i class="bi bi-trash"></i></button></td>
      </tr>`).join("") || '<tr><td colspan="6" class="gl-empty">No inputs found.</td></tr>';
      document.querySelectorAll("[data-del]").forEach(btn => btn.addEventListener("click", async () => {
        if (!GL.confirm("Delete this input?")) return;
        try { await GL.api(`/api/inputs/${btn.dataset.del}`, { method: "DELETE" }); GL.toast("Input deleted", "success"); load(); } catch (e) { GL.toast(e.message, "error"); }
      }));
    } catch (e) { GL.toast(e.message, "error"); }
  }

  document.getElementById("btnLaunchInput").addEventListener("click", () => {
    const sel = document.getElementById("inputTypeSelect").value;
    if (sel) document.getElementById("inputType").value = sel;
    document.getElementById("inputTitle").value = "";
    modal.show();
  });
  document.getElementById("saveInputBtn").addEventListener("click", async () => {
    try {
      await GL.api("/api/inputs", { method: "POST", headers: {"Content-Type":"application/json"}, body: JSON.stringify({ title: document.getElementById("inputTitle").value, type: document.getElementById("inputType").value, node: document.getElementById("inputNode").value }) });
      modal.hide(); GL.toast("Input launched", "success"); load();
    } catch (e) { GL.toast(e.message, "error"); }
  });
  document.getElementById("inputSearch").addEventListener("input", load);
  document.getElementById("inputStatusFilter").addEventListener("change", load);
  load();
})();
