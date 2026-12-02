(function () {
  "use strict";
  const GL = window.GL;
  async function load() {
    try {
      const data = await GL.api("/api/nodes");
      document.getElementById("nodesBody").innerHTML = (data.nodes || []).map(n => `<tr>
        <td class="gl-mono muted">${GL.esc(n.node_id)}</td>
        <td><strong>${GL.esc(n.node)}</strong></td>
        <td>${GL.statusDot(n.status)}</td>
        <td>${GL.esc(n.throughput)}</td>
        <td>${GL.esc(n.uptime)}</td>
      </tr>`).join("") || '<tr><td colspan="5" class="gl-empty">No nodes.</td></tr>';

      const h = data.cluster_health || {};
      document.getElementById("clusterHealth").innerHTML = `
        <div class="gl-kv"><span class="k">Status</span><span class="v">${GL.statusDot(h.status || "Healthy")}</span></div>
        <div class="gl-kv"><span class="k">Nodes</span><span class="v">${GL.esc(h.nodes)}</span></div>
        <div class="gl-kv"><span class="k">Active Inputs</span><span class="v">${GL.esc(h.active_inputs)}</span></div>
        <div class="gl-kv"><span class="k">Total Throughput</span><span class="v">${GL.esc(h.total_throughput)}</span></div>`;
    } catch (e) { GL.toast(e.message, "error"); }
  }
  load();
})();
