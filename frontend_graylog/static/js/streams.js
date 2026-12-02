(function () {
  "use strict";
  const GL = window.GL;
  const modal = new bootstrap.Modal(document.getElementById("streamModal"));

  async function load() {
    try {
      const data = await GL.api("/api/streams");
      const body = document.getElementById("streamsBody");
      body.innerHTML = (data.streams || []).map(s => `<tr>
        <td><strong>${GL.esc(s.title)}</strong></td>
        <td class="muted">${GL.esc(s.description || "")}</td>
        <td>${GL.esc(s.rules)}</td>
        <td>${GL.statusDot(s.status)}</td>
        <td>
          <button class="gl-btn gl-btn-outline gl-btn-sm" data-edit="${GL.esc(s.id)}">Edit</button>
          <button class="gl-btn gl-btn-outline gl-btn-sm" data-del="${GL.esc(s.id)}"><i class="bi bi-trash"></i></button>
        </td>
      </tr>`).join("") || '<tr><td colspan="5" class="gl-empty">No streams.</td></tr>';

      body.querySelectorAll("[data-edit]").forEach(btn => btn.addEventListener("click", () => openEdit(btn.dataset.edit, data.streams)));
      body.querySelectorAll("[data-del]").forEach(btn => btn.addEventListener("click", () => remove(btn.dataset.del)));
    } catch (e) { GL.toast(e.message, "error"); }
  }

  function openCreate() {
    document.getElementById("streamModalTitle").textContent = "Create stream";
    document.getElementById("streamId").value = "";
    document.getElementById("streamTitle").value = "";
    document.getElementById("streamDesc").value = "";
    document.getElementById("streamRules").value = "0";
    modal.show();
  }
  function openEdit(id, streams) {
    const s = streams.find(x => x.id === id);
    if (!s) return;
    document.getElementById("streamModalTitle").textContent = "Edit stream";
    document.getElementById("streamId").value = s.id;
    document.getElementById("streamTitle").value = s.title;
    document.getElementById("streamDesc").value = s.description || "";
    document.getElementById("streamRules").value = s.rules || 0;
    modal.show();
  }
  async function remove(id) {
    if (!GL.confirm("Delete this stream?")) return;
    try { await GL.api(`/api/streams/${id}`, { method: "DELETE" }); GL.toast("Stream deleted", "success"); load(); }
    catch (e) { GL.toast(e.message, "error"); }
  }

  document.getElementById("btnCreateStream").addEventListener("click", openCreate);
  document.getElementById("saveStreamBtn").addEventListener("click", async () => {
    const id = document.getElementById("streamId").value;
    const payload = { title: document.getElementById("streamTitle").value, description: document.getElementById("streamDesc").value, rules: Number(document.getElementById("streamRules").value || 0) };
    try {
      if (id) await GL.api(`/api/streams/${id}`, { method: "PUT", headers: {"Content-Type":"application/json"}, body: JSON.stringify(payload) });
      else await GL.api("/api/streams", { method: "POST", headers: {"Content-Type":"application/json"}, body: JSON.stringify(payload) });
      modal.hide(); GL.toast("Stream saved", "success"); load();
    } catch (e) { GL.toast(e.message, "error"); }
  });
  load();
})();
