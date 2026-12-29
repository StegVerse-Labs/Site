(function () {
  "use strict";
  var link = document.getElementById("skap-vault-entry");
  var status = document.getElementById("kv-entry-launch-status");
  if (!link || !status) return;

  function fail(error) {
    status.textContent = "SKAP Vault could not open: " + (error && error.message || error);
    status.dataset.state = "blocked";
  }

  function readLocalContinuity() {
    return new Promise(function (resolve, reject) {
      if (!window.indexedDB) {
        reject(new Error("Local Node continuity is unavailable"));
        return;
      }
      var request = indexedDB.open("stegos-web-bootstrap-v1");
      request.onupgradeneeded = function () {
        try { request.transaction.abort(); } catch (error) {}
        reject(new Error("Establish a NodeID before opening the vault"));
      };
      request.onerror = function () { reject(request.error || new Error("Local Node continuity is unavailable")); };
      request.onsuccess = function () {
        var db = request.result;
        if (!db.objectStoreNames.contains("meta") || !db.objectStoreNames.contains("receipts")) {
          db.close();
          reject(new Error("Established Node continuity is incomplete"));
          return;
        }
        var tx = db.transaction(["meta", "receipts"], "readonly");
        var node = tx.objectStore("meta").get("node");
        var device = tx.objectStore("meta").get("device-continuity-root");
        var receipts = tx.objectStore("receipts").getAll();
        tx.oncomplete = function () {
          db.close();
          var evidence = {
            node: node.result && node.result.value,
            device: device.result && device.result.value,
            receipts: (receipts.result || []).sort(function (a, b) { return a.sequence - b.sequence; })
          };
          if (!evidence.node || evidence.node.schema !== "stegos.web_node.v1" ||
              !evidence.device || evidence.device.schema !== "stegos.web_device_continuity_root.v1" ||
              !evidence.receipts.length) {
            reject(new Error("Established NodeID and device continuity are required"));
            return;
          }
          resolve(evidence);
        };
        tx.onerror = function () { db.close(); reject(tx.error || new Error("Local Node continuity read failed")); };
      };
    });
  }

  function encode(value) {
    var bytes = new TextEncoder().encode(JSON.stringify(value));
    if (bytes.length > 400000) throw new Error("Continuity evidence is too large for the local handoff");
    var binary = "";
    bytes.forEach(function (byte) { binary += String.fromCharCode(byte); });
    return btoa(binary).replace(/\+/g, "-").replace(/\//g, "_").replace(/=+$/, "");
  }

  link.addEventListener("click", function (event) {
    event.preventDefault();
    link.setAttribute("aria-busy", "true");
    status.textContent = "Opening the NodeID page on stegverse.me…";
    status.dataset.state = "checking";
    readLocalContinuity().then(function (evidence) {
      var transfer = encode({
        schema: "stegverse.site.local-node-continuity-handoff.v1",
        evidence: evidence
      });
      location.assign("https://stegverse.me/#stegverse-node-continuity=" + transfer);
    }).catch(fail).finally(function () { link.removeAttribute("aria-busy"); });
  });
}());
