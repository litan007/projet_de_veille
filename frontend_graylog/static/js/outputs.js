(function () {
  "use strict";
  const GL = window.GL;
  const modal = new bootstrap.Modal(document.getElementById("outputModal"));

  async function load() {
    try {
      const data = await GL.api("/api/outputs");
      document.getElementById("outputsBody").innerHTML = (data.outputs || []).map(o => `<tr>
        <td><strong>${GL.esc(o.title)}</strong></td>
        <td class="muted">${GL.esc(o.type)}</td>
        <td class="gl-mono muted">${GL.esc(o.destination)}</td>
        <td>${GL.statusDot(o.status)}</td>
        <td><button class="gl-btn gl-btn-outline gl-btn-sm" data-edit="${GL.esc(o.id)}">Edit</button></td>
      </tr>`).join("") || '<tr><td colspan="5" class="gl-empty">No outputs.</td></tr>';

      document.querySelectorAll("[data-edit]").forEach(btn => btn.addEventListener("click", () => {
        const o = (data.outputs || []).find(x => x.id === btn.dataset.edit);
        if (!o) return;
        document.getElementById("outputModalTitle").textContent = "Edit output";
        document.getElementById("outputId").value = o.id;
        document.getElementById("outputTitle").value = o.title;
        document.getElementById("outputType").value = o.type;
        document.getElementById("outputDest").value = o.destination || "";
        document.getElementById("outputStatus").value = o.status || "Running";
        modal.show();
      }));
    } catch (e) { GL.toast(e.message, "error"); }
  }

  document.getElementById("btnAddOutput").addEventListener("click", () => {
    document.getElementById("outputModalTitle").textContent = "Add output";
    document.getElementById("outputId").value = "";
    document.getElementById("outputTitle").value = "";
    document.getElementById("outputType").value = "Syslog";
    document.getElementById("outputDest").value = "";
    document.getElementById("outputStatus").value = "Running";
    modal.show();
  });

  document.getElementById("saveOutputBtn").addEventListener("click", async () => {
    const id = document.getElementById("outputId").value;
    const payload = { title: document.getElementById("outputTitle").value, type: document.getElementById("outputType").value, destination: document.getElementById("outputDest").value, status: document.getElementById("outputStatus").value };
    try {
      if (id) await GL.api(`/api/outputs/${id}`, { method: "PUT", headers: {"Content-Type":"application/json"}, body: JSON.stringify(payload) });
      else await GL.api("/api/outputs", { method: "POST", headers: {"Content-Type":"application/json"}, body: JSON.stringify(payload) });
      modal.hide(); GL.toast("Output saved", "success"); load();
    } catch (e) { GL.toast(e.message, "error"); }
  });
  load();
})();
