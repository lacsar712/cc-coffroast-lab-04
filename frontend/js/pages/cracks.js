/* 咖啡烘焙曲线台 · 一爆标记 */
(function () {
  const api = "/api/cracks";
  const title = "一爆标记";
  async function refresh() {
    const formal = await CF.get(api + "/formal");
    CF.renderTable(document.getElementById("data-table"), formal.items || [], ["id", "batch_no", "crack_no", "status", "note"]);
    const blocked = await CF.get(api + "/blocked");
    const blockedRows = blocked.items || [];
    const blockedEl = document.getElementById("blocked-table");
    if (!blockedRows.length) {
      blockedEl.innerHTML = '<p class="muted">无未闭旁路记录</p>';
    } else {
      blockedEl.innerHTML = "<table><thead><tr><th>id</th><th>batch_no</th><th>crack_no</th><th>status</th><th>gate_reason（拒因）</th></tr></thead><tbody>" +
        blockedRows.map(r => "<tr><td>" + (r.id ?? "") + "</td><td>" + (r.batch_no ?? "") + "</td><td>" +
          (r.crack_no ?? "") + "</td><td>" + (r.status ?? "") + "</td><td>" + (r.gate_reason ?? "") + "</td></tr>").join("") +
        "</tbody></table>";
    }
    const sum = await CF.get(api + "/summary");
    document.getElementById("summary-box").textContent = JSON.stringify(sum, null, 2);
  }
  function bind() {
    CF.wireChrome();
    document.getElementById("btn-refresh").onclick = () => refresh().catch((e) => CF.flash(e, true));
    document.getElementById("action-form").onsubmit = async (e) => {
      e.preventDefault();
      try {
        const fd = new FormData(e.target);
        const body = {};
        fd.forEach((v, k) => { body[k] = v; });
        await CF.post(api, body);
        CF.flash(title + "已写入", false);
        e.target.reset();
        await refresh();
      } catch (ex) { CF.flash(ex, true); }
    };
    document.getElementById("btn-cross").onclick = async () => {
      try {
        const ref = document.getElementById("cross-ref").value.trim();
        const out = await CF.get("/api/gate/snapshot?ref=" + encodeURIComponent(ref));
        document.getElementById("cross-out").textContent = JSON.stringify(out, null, 2);
        CF.renderReadiness(document.getElementById("readiness-box"), out.readiness);
      } catch (ex) { CF.flash(ex, true); }
    };
  }
  function start() {
    bind();
    setTimeout(async () => {
      try { await CF.boot(title); await refresh(); }
      catch (e) { CF.flash(e, true); }
    }, 50);
  }
  if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", start);
  else start();
})();
