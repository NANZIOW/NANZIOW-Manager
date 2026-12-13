// Remote-assistance panel: remote control, installs from repositories and on-demand screenshots.
(function () {
  const sel = $("assistDevice");
  const sleep = ms => new Promise(r => setTimeout(r, ms));
  let shotUrl = null, live = false;

  function say(text, bad = false) { $("assistMsg").textContent = text; $("assistMsg").className = bad ? "error" : "status"; }

  window.updateAssistDevices = function (devices) {
    const keep = sel.value;
    sel.replaceChildren();
    for (const d of devices) {
      const o = document.createElement("option");
      o.value = d.id; o.textContent = d.name + " · " + d.agent_status;
      sel.append(o);
    }
    if (keep && devices.some(d => d.id === keep)) sel.value = keep;
  };

  async function enqueue(command, payload = {}) {
    if (!sel.value) throw Error("Seleziona un dispositivo.");
    return api("/api/v1/admin/devices/" + sel.value + "/commands", { method: "POST", body: JSON.stringify({ command, payload }) });
  }

  async function waitFor(commandId, timeoutMs) {
    const end = Date.now() + timeoutMs;
    while (Date.now() < end) {
      const c = await api("/api/v1/admin/commands/" + commandId);
      if (c.status === "completed" || c.status === "failed") return c;
      await sleep(1000);
    }
    throw Error("Tempo scaduto: il dispositivo non ha risposto (è online?).");
  }

  // Fire-and-forget: remote-control keys.
  async function press(action) {
    try { await enqueue("input", { action }); say("Inviato: " + action); } catch (e) { say(e.message, true); }
  }

  // Wait for the device and show what it answered.
  async function run(command, payload, working, timeoutMs = 30000) {
    try {
      say(working);
      const queued = await enqueue(command, payload);
      const done = await waitFor(queued.id, timeoutMs);
      if (done.status === "failed") throw Error(done.error || "Comando non riuscito");
      let result = {};
      try { result = JSON.parse(done.result || "{}"); } catch (e) { /* keep empty */ }
      say(result.message || "Fatto.");
      return result;
    } catch (e) { say(e.message, true); return null; }
  }

  async function screenshot() {
    const queued = await enqueue("screenshot");
    const done = await waitFor(queued.id, 30000);
    if (done.status !== "completed") throw Error(done.error || "Screenshot non riuscito");
    const resp = await fetch((window.NANZIOW_API || "") + "/api/v1/admin/commands/" + queued.id + "/screenshot",
      { headers: { Authorization: "Bearer " + adminToken } });
    if (!resp.ok) throw Error("Screenshot non disponibile");
    const blob = await resp.blob();
    if (shotUrl) URL.revokeObjectURL(shotUrl);
    shotUrl = URL.createObjectURL(blob);
    $("shot").src = shotUrl; $("shot").hidden = false;
    $("shotTime").textContent = "Aggiornato alle " + new Date().toLocaleTimeString();
  }

  for (const b of document.querySelectorAll("[data-key]")) b.onclick = () => press(b.dataset.key);

  // Keyboard control while the remote pad has focus.
  const keymap = { ArrowUp: "up", ArrowDown: "down", ArrowLeft: "left", ArrowRight: "right", Enter: "select", Escape: "back", Backspace: "back" };
  $("pad").addEventListener("keydown", ev => { const a = keymap[ev.key]; if (a) { ev.preventDefault(); press(a); } });

  async function sendText(done) {
    const text = $("textValue").value;
    if (!text) return say("Scrivi un testo.", true);
    try { await enqueue("send_text", { text, done }); say("Testo inviato."); $("textValue").value = ""; } catch (e) { say(e.message, true); }
  }
  $("sendText").onclick = () => sendText(false);
  $("sendTextDone").onclick = () => sendText(true);
  $("openAddonBtn").onclick = () => run("open_addon", { addonid: $("openAddon").value.trim() }, "Apertura in corso…").then(r => r && say("Aperto " + (r.name || r.opened)));
  $("playBtn").onclick = () => run("play", { file: $("playFile").value.trim() }, "Avvio in corso…").then(r => r && say("Riproduzione avviata."));
  $("installBtn").onclick = () => run("install_addon", { addonid: $("installId").value.trim() }, "Installazione in corso (può richiedere un minuto)…", 150000);
  $("repoBtn").onclick = () => {
    if (!confirm("Installare questa repository sul dispositivo?\n" + $("repoUrl").value)) return;
    run("add_repository", { url: $("repoUrl").value.trim() }, "Download e installazione della repository…", 120000);
  };
  $("shotBtn").onclick = () => screenshot().then(() => say("Screenshot aggiornato.")).catch(e => say(e.message, true));

  $("live").onchange = async () => {
    if (!$("live").checked || live) return;
    live = true;
    while ($("live").checked) {
      if (document.hidden) { await sleep(1000); continue; }
      try { await screenshot(); } catch (e) { say(e.message, true); $("live").checked = false; break; }
      await sleep(2000);
    }
    live = false;
  };
})();
