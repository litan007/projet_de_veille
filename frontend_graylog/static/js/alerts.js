(function () {
  "use strict";
  const GL = window.GL;
  const modal = new bootstrap.Modal(document.getElementById("defModal"));

  async function load() {
    try {
      const data = await GL.api("/api/alerts");
      document.getElementById("defsBody").innerHTML = (data.event_definitions || []).map(d => `<tr>
        <td><strong>${GL.esc(d.title)}</strong></td>
        <td class="muted">${GL.esc(d.description || "")}</td>
        <td>${GL.statusDot(d.status)}</td>
        <td><button class="gl-btn gl-btn-outline gl-btn-sm" data-edit="${GL.esc(d.id)}">Edit</button></td>
      </tr>`).join("") || '<tr><td colspan="4" class="gl-empty">No event definitions.</td></tr>';
      document.getElementById("notifsBody").innerHTML = (data.notifications || []).map(n => `<tr>
        <td><strong>${GL.esc(n.title)}</strong></td>
        <td class="muted">${GL.esc(n.type || "")}</td>
        <td>${GL.statusDot(n.status)}</td>
      </tr>`).join("") || '<tr><td colspan="3" class="gl-empty">No notifications.</td></tr>';

      document.querySelectorAll("[data-edit]").forEach(btn => btn.addEventListener("click", () => {
        const d = (data.event_definitions || []).find(x => x.id === btn.dataset.edit);
        if (!d) return;
        document.getElementById("defModalTitle").textContent = "Edit event definition";
        document.getElementById("defId").value = d.id;
        document.getElementById("defTitle").value = d.title;
        document.getElementById("defDesc").value = d.description || "";
        document.getElementById("defStatus").value = d.status || "Enabled";
        modal.show();
      }));
    } catch (e) { GL.toast(e.message, "error"); }
  }

  document.getElementById("btnCreateDef").addEventListener("click", () => {
    document.getElementById("defModalTitle").textContent = "Create event definition";
    document.getElementById("defId").value = "";
    document.getElementById("defTitle").value = "";
    document.getElementById("defDesc").value = "";
    document.getElementById("defStatus").value = "Enabled";
    modal.show();
  });

  document.getElementById("saveDefBtn").addEventListener("click", async () => {
    const id = document.getElementById("defId").value;
    const payload = { title: document.getElementById("defTitle").value, description: document.getElementById("defDesc").value, status: document.getElementById("defStatus").value };
    try {
      if (id) await GL.api(`/api/alerts/definitions/${id}`, { method: "PUT", headers: {"Content-Type":"application/json"}, body: JSON.stringify(payload) });
      else await GL.api("/api/alerts/definitions", { method: "POST", headers: {"Content-Type":"application/json"}, body: JSON.stringify(payload) });
      modal.hide(); GL.toast("Saved", "success"); load();
    } catch (e) { GL.toast(e.message, "error"); }
  });

  load();
})();
