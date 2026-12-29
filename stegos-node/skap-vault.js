(function (root, factory) {
  "use strict";
  var api = factory(root);
  if (typeof module === "object" && module.exports) module.exports = api;
  else root.StegVerseSkapVault = api;
}(typeof globalThis !== "undefined" ? globalThis : this, function (root) {
  "use strict";

  var SCHEMA = "stegverse.skap.vault-record.v1";
  var GENESIS = "0".repeat(64);
  var MAX_LABEL_LENGTH = 100;
  var MAX_VALUE_BYTES = 65536;

  function canonical(value) {
    if (value === null || typeof value !== "object") return JSON.stringify(value);
    if (Array.isArray(value)) return "[" + value.map(canonical).join(",") + "]";
    return "{" + Object.keys(value).sort().map(function (key) {
      return JSON.stringify(key) + ":" + canonical(value[key]);
    }).join(",") + "}";
  }

  function webCrypto() {
    if (!root.crypto || !root.crypto.subtle) throw new Error("WebCrypto is required for the SKAP Vault");
    return root.crypto;
  }

  function bytesToHex(bytes) {
    return Array.prototype.map.call(bytes, function (value) {
      return value.toString(16).padStart(2, "0");
    }).join("");
  }

  function bytesToBase64Url(bytes) {
    var binary = "";
    new Uint8Array(bytes).forEach(function (value) { binary += String.fromCharCode(value); });
    return btoa(binary).replace(/\+/g, "-").replace(/\//g, "_").replace(/=+$/, "");
  }

  function base64UrlToBytes(value) {
    var padded = value.replace(/-/g, "+").replace(/_/g, "/");
    while (padded.length % 4) padded += "=";
    var binary = atob(padded);
    var bytes = new Uint8Array(binary.length);
    for (var i = 0; i < binary.length; i++) bytes[i] = binary.charCodeAt(i);
    return bytes;
  }

  function sha256(value) {
    var bytes = new TextEncoder().encode(typeof value === "string" ? value : canonical(value));
    return webCrypto().subtle.digest("SHA-256", bytes).then(function (digest) {
      return bytesToHex(new Uint8Array(digest));
    });
  }

  function sha256Bytes(bytes) {
    return webCrypto().subtle.digest("SHA-256", bytes).then(function (digest) {
      return bytesToHex(new Uint8Array(digest));
    });
  }

  function storageFor(provided) {
    if (provided) return provided;
    if (root.localStorage) return root.localStorage;
    throw new Error("Browser-local storage is unavailable");
  }

  function storageKey(nodeId) {
    if (typeof nodeId !== "string" || !nodeId) throw new Error("A verified NodeID is required");
    return "stegverse.skap.vault.v1:" + nodeId;
  }

  function readState(nodeId, storage) {
    var raw = storageFor(storage).getItem(storageKey(nodeId));
    if (!raw) return Promise.resolve(null);
    var state;
    try { state = JSON.parse(raw); }
    catch (error) { throw new Error("Vault state is unreadable; no data was changed"); }
    return sha256(nodeId).then(function (nodeDigest) {
      if (!state || !state.record || state.record.schema !== SCHEMA ||
          state.record.node_id_sha256 !== nodeDigest || !state.keys ||
          !state.keys.private_key_jwk || !state.keys.public_key_jwk ||
          !state.keys.sealing_key_b64url) {
        throw new Error("Vault state does not match this NodeID");
      }
      return state;
    });
  }

  function writeState(nodeId, state, storage) {
    storageFor(storage).setItem(storageKey(nodeId), JSON.stringify(state));
    return state;
  }

  function sign(body, privateKey) {
    return webCrypto().subtle.importKey(
      "jwk", privateKey, { name: "ECDSA", namedCurve: "P-256" }, true, ["sign"]
    ).then(function (key) {
      return webCrypto().subtle.sign(
        { name: "ECDSA", hash: "SHA-256" }, key, new TextEncoder().encode(canonical(body))
      );
    }).then(function (signature) {
      return bytesToBase64Url(new Uint8Array(signature));
    });
  }

  function verify(body, signature, publicKey) {
    return webCrypto().subtle.importKey(
      "jwk", publicKey, { name: "ECDSA", namedCurve: "P-256" }, true, ["verify"]
    ).then(function (key) {
      return webCrypto().subtle.verify(
        { name: "ECDSA", hash: "SHA-256" }, key, base64UrlToBytes(signature),
        new TextEncoder().encode(canonical(body))
      );
    });
  }

  function entryDigest(entry) {
    return sha256({
      body: Object.keys(entry).reduce(function (body, key) {
        if (key !== "signature" && key !== "digest") body[key] = entry[key];
        return body;
      }, {}),
      signature: entry.signature
    });
  }

  function sealGenesis(nodeId, keys) {
    return Promise.all([
      sha256(nodeId),
      webCrypto().subtle.importKey(
        "jwk", keys.public_key_jwk, { name: "ECDSA", namedCurve: "P-256" }, true, ["verify"]
      )
    ]).then(function (values) {
      return webCrypto().subtle.exportKey("raw", values[1]).then(function (publicBytes) {
        return sha256Bytes(publicBytes).then(function (fingerprint) {
          return {
            schema: "stegverse.skap.vault-entry.v1",
            sequence: 1,
            action: "GENESIS",
            receipt: "StegVerse-Labs/Site#1",
            previous_digest: null,
            created_at: new Date().toISOString(),
            node_id_sha256: values[0],
            public_key_jwk: keys.public_key_jwk,
            public_key_fingerprint: fingerprint
          };
        });
      });
    }).then(function (body) {
      return sign(body, keys.private_key_jwk).then(function (signature) {
        var entry = Object.assign({}, body, { signature: signature });
        return entryDigest(entry).then(function (digest) {
          entry.digest = digest;
          return entry;
        });
      });
    });
  }

  function create(nodeId, storage) {
    var crypto = webCrypto();
    return Promise.all([
      crypto.subtle.generateKey({ name: "ECDSA", namedCurve: "P-256" }, true, ["sign", "verify"]),
      crypto.subtle.generateKey({ name: "AES-GCM", length: 256 }, true, ["encrypt", "decrypt"])
    ]).then(function (generated) {
      return Promise.all([
        crypto.subtle.exportKey("jwk", generated[0].privateKey),
        crypto.subtle.exportKey("jwk", generated[0].publicKey),
        crypto.subtle.exportKey("raw", generated[1])
      ]);
    }).then(function (exported) {
      var keys = {
        private_key_jwk: exported[0],
        public_key_jwk: exported[1],
        sealing_key_b64url: bytesToBase64Url(new Uint8Array(exported[2]))
      };
      return sealGenesis(nodeId, keys).then(function (genesis) {
        return sha256(nodeId).then(function (nodeDigest) {
          var state = {
            schema: SCHEMA,
            keys: keys,
            record: { schema: SCHEMA, node_id_sha256: nodeDigest, entries: [genesis] }
          };
          return replay(state.record).then(function () {
            writeState(nodeId, state, storage);
            return { state: state, created: true };
          });
        });
      });
    });
  }

  function withLock(nodeId, work) {
    var locks = root.navigator && root.navigator.locks;
    if (locks && typeof locks.request === "function") {
      return locks.request("stegverse-skap-vault:" + nodeId, work);
    }
    return work();
  }

  function initialize(nodeId, storage) {
    return readState(nodeId, storage).then(function (state) {
      if (state) return { state: state, created: false };
      return withLock(nodeId, function () {
        return readState(nodeId, storage).then(function (existing) {
          return existing ? { state: existing, created: false } : create(nodeId, storage);
        });
      });
    });
  }

  function append(state, body) {
    var prior = state.record.entries[state.record.entries.length - 1];
    body.sequence = prior.sequence + 1;
    body.previous_digest = prior.digest;
    return sign(body, state.keys.private_key_jwk).then(function (signature) {
      var entry = Object.assign({}, body, { signature: signature });
      return entryDigest(entry).then(function (digest) {
        entry.digest = digest;
        state.record.entries.push(entry);
        return state;
      });
    });
  }

  function replay(record) {
    if (!record || record.schema !== SCHEMA || !Array.isArray(record.entries) || !record.entries.length) {
      return Promise.reject(new Error("Vault record is missing or invalid"));
    }
    var first = record.entries[0];
    if (!first || first.sequence !== 1 || first.action !== "GENESIS" ||
        first.receipt !== "StegVerse-Labs/Site#1" || first.previous_digest !== null ||
        first.schema !== "stegverse.skap.vault-entry.v1" ||
        first.node_id_sha256 !== record.node_id_sha256) {
      return Promise.reject(new Error("Vault genesis receipt is invalid"));
    }
    var publicKey = null;
    var active = Object.create(null);
    var priorDigest = null;
    var chain = Promise.resolve();
    record.entries.forEach(function (entry, index) {
      chain = chain.then(function () {
        if (!entry || entry.schema !== "stegverse.skap.vault-entry.v1" ||
            entry.sequence !== index + 1 || entry.previous_digest !== priorDigest ||
            typeof entry.signature !== "string") {
          throw new Error("Vault record sequence mismatch at entry " + (index + 1));
        }
        if (index === 0) {
          publicKey = entry.public_key_jwk;
          if (!publicKey) throw new Error("Vault public key missing from genesis");
        }
        var body = Object.keys(entry).reduce(function (value, key) {
          if (key !== "signature" && key !== "digest") value[key] = entry[key];
          return value;
        }, {});
        return Promise.all([verify(body, entry.signature, publicKey), entryDigest(entry)]).then(function (checks) {
          if (!checks[0] || checks[1] !== entry.digest) throw new Error("Vault entry signature or digest mismatch at entry " + (index + 1));
          if (entry.action === "GENESIS") {
            if (index !== 0) throw new Error("Vault genesis receipt is not first");
          } else if (entry.action === "SEAL") {
            if (!entry.entry_id || typeof entry.label !== "string" || !entry.label ||
                typeof entry.iv !== "string" || typeof entry.ciphertext !== "string" || active[entry.entry_id]) {
              throw new Error("Invalid seal entry");
            }
            active[entry.entry_id] = entry;
          } else if (entry.action === "DELETE") {
            if (!active[entry.entry_id]) throw new Error("Delete entry does not name a live seal");
            delete active[entry.entry_id];
          } else {
            throw new Error("Unknown vault action");
          }
          priorDigest = entry.digest;
        });
      });
    });
    return chain.then(function () {
      return {
        ok: true,
        checked: record.entries.length,
        head: priorDigest,
        active_entries: Object.keys(active).map(function (id) { return active[id]; })
      };
    });
  }

  function seal(nodeId, label, value, storage) {
    label = String(label || "").trim();
    value = String(value == null ? "" : value);
    if (!label || label.length > MAX_LABEL_LENGTH) return Promise.reject(new Error("Enter a label of 1–100 characters"));
    if (!value || new TextEncoder().encode(value).length > MAX_VALUE_BYTES) {
      return Promise.reject(new Error("Enter a value of 1–65,536 bytes"));
    }
    return withLock(nodeId, function () {
      return readState(nodeId, storage).then(function (state) {
        if (!state) throw new Error("Vault genesis is not available");
        return replay(state.record).then(function (standing) {
          var iv = webCrypto().getRandomValues(new Uint8Array(12));
          var entryId = bytesToBase64Url(webCrypto().getRandomValues(new Uint8Array(16)));
          var key = base64UrlToBytes(state.keys.sealing_key_b64url);
          return webCrypto().subtle.importKey("raw", key, "AES-GCM", false, ["encrypt"]).then(function (aesKey) {
            return webCrypto().subtle.encrypt({ name: "AES-GCM", iv: iv }, aesKey, new TextEncoder().encode(value));
          }).then(function (ciphertext) {
            var body = {
              schema: "stegverse.skap.vault-entry.v1",
              action: "SEAL",
              entry_id: entryId,
              label: label,
              cipher: "AES-GCM-256",
              iv: bytesToBase64Url(iv),
              ciphertext: bytesToBase64Url(new Uint8Array(ciphertext)),
              created_at: new Date().toISOString()
            };
            return append(state, body).then(function () {
              writeState(nodeId, state, storage);
              return { entry_id: entryId, label: label };
            });
          });
        });
      });
    });
  }

  function unseal(nodeId, entryId, storage) {
    return readState(nodeId, storage).then(function (state) {
      if (!state) throw new Error("Vault genesis is not available");
      return replay(state.record).then(function (standing) {
        var entry = standing.active_entries.filter(function (item) { return item.entry_id === entryId; })[0];
        if (!entry) throw new Error("Entry is not standing in this vault");
        return webCrypto().subtle.importKey(
          "raw", base64UrlToBytes(state.keys.sealing_key_b64url), "AES-GCM", false, ["decrypt"]
        ).then(function (key) {
          return webCrypto().subtle.decrypt(
            { name: "AES-GCM", iv: base64UrlToBytes(entry.iv) }, key,
            base64UrlToBytes(entry.ciphertext)
          );
        }).then(function (plaintext) {
          return new TextDecoder().decode(plaintext);
        });
      });
    });
  }

  function deleteEntry(nodeId, entryId, storage) {
    return withLock(nodeId, function () {
      return readState(nodeId, storage).then(function (state) {
        if (!state) throw new Error("Vault genesis is not available");
        return replay(state.record).then(function (standing) {
          if (!standing.active_entries.some(function (entry) { return entry.entry_id === entryId; })) {
            throw new Error("Entry is not standing in this vault");
          }
          return append(state, {
            schema: "stegverse.skap.vault-entry.v1",
            action: "DELETE",
            entry_id: entryId,
            created_at: new Date().toISOString()
          }).then(function () {
            writeState(nodeId, state, storage);
            return replay(state.record);
          });
        });
      });
    });
  }

  function exportCustody(nodeId, storage) {
    return readState(nodeId, storage).then(function (state) {
      if (!state) throw new Error("Vault genesis is not available");
      return replay(state.record).then(function () {
        return {
          schema: "stegverse.skap.vault-custody-export.v1",
          record: state.record,
          keys: state.keys,
          private_key_included: true,
          authority_effect: "NONE"
        };
      });
    });
  }

  function kvProjection(nodeId, storage) {
    var raw;
    try { raw = storageFor(storage).getItem("sl-kv-" + nodeId); }
    catch (error) { return Promise.resolve({ installed: false, grade: "UNAVAILABLE", head: null }); }
    if (!raw) return Promise.resolve({ installed: false, grade: "NOT_INSTALLED", head: null });
    var kv;
    try { kv = JSON.parse(raw); }
    catch (error) { return Promise.resolve({ installed: true, grade: "REVIEW", head: null }); }
    if (!kv || kv.node !== nodeId || !Array.isArray(kv.chain) || !kv.chain.length) {
      return Promise.resolve({ installed: true, grade: "REVIEW", head: null });
    }
    var previous = GENESIS;
    var work = Promise.resolve();
    kv.chain.forEach(function (entry, index) {
      work = work.then(function () {
        if (!entry || entry.seq !== index + 1 || entry.prev !== previous || typeof entry.hash !== "string") {
          throw new Error("KV replay sequence mismatch");
        }
        var body = Object.keys(entry).reduce(function (value, key) {
          if (key !== "hash") value[key] = entry[key];
          return value;
        }, {});
        return sha256(previous + "\n" + canonical(body)).then(function (digest) {
          if (digest !== entry.hash) throw new Error("KV replay digest mismatch");
          previous = entry.hash;
        });
      });
    });
    return work.then(function () {
      return { installed: true, grade: "REPLAY MATCH", head: previous, entries: kv.chain.length };
    }).catch(function () {
      return { installed: true, grade: "REPLAY FAIL", head: kv.chain[kv.chain.length - 1].hash, verified_head: previous, entries: kv.chain.length };
    });
  }

  function download(exported) {
    var blob = new Blob([JSON.stringify(exported, null, 2) + "\n"], { type: "application/json" });
    var url = URL.createObjectURL(blob);
    var link = document.createElement("a");
    link.href = url;
    link.download = "skap-vault-custody.json";
    document.body.appendChild(link);
    link.click();
    link.remove();
    setTimeout(function () { URL.revokeObjectURL(url); }, 0);
  }

  function mount(nodeId) {
    var storage = storageFor();
    var status = document.getElementById("vault-state");
    var projection = document.getElementById("kv-projection");
    var vaultView = document.getElementById("vault-view");
    var kvView = document.getElementById("kv-view");
    var landingChoice = document.getElementById("kv-landing-choice");
    var entries = document.getElementById("vault-entries");
    var valueOutput = document.getElementById("unsealed-value");
    var sealForm = document.getElementById("seal-form");
    var tabVault = document.getElementById("show-vault");
    var tabKv = document.getElementById("show-kv");
    var activeProjection = null;

    function setStatus(text, error) {
      status.textContent = text;
      status.dataset.state = error ? "error" : "ok";
    }

    function renderProjection(value) {
      activeProjection = value;
      projection.textContent = value.installed
        ? "KV projection · head " + value.head + " · grade " + value.grade
        : "KV projection · head not installed · grade NOT_INSTALLED";
      document.getElementById("kv-entries").textContent = value.entries == null ? "No KV is installed under this NodeID." : value.entries + " entries";
      document.getElementById("kv-head").textContent = value.head || "—";
      document.getElementById("kv-grade").textContent = value.grade;
      document.getElementById("kv-landing-control").hidden = !value.installed;
      landingChoice.hidden = !value.installed;
      if (value.installed) {
        var choice = storage.getItem("stegverse.skap.landing.v1:" + nodeId) || "vault";
        landingChoice.value = choice === "kv" ? "kv" : "vault";
        showPage(landingChoice.value);
      } else {
        showPage("vault");
      }
    }

    function showPage(which) {
      var showKv = which === "kv" && activeProjection && activeProjection.installed;
      vaultView.hidden = !!showKv;
      kvView.hidden = !showKv;
      tabVault.setAttribute("aria-pressed", String(!showKv));
      tabKv.setAttribute("aria-pressed", String(!!showKv));
    }

    function renderEntries() {
      return readState(nodeId, storage).then(function (state) {
        return replay(state.record).then(function (standing) {
          entries.replaceChildren();
          if (!standing.active_entries.length) {
            var empty = document.createElement("li");
            empty.textContent = "No sealed entries.";
            entries.appendChild(empty);
          }
          standing.active_entries.forEach(function (entry) {
            var item = document.createElement("li");
            var label = document.createElement("strong");
            label.textContent = entry.label;
            var unsealButton = document.createElement("button");
            unsealButton.type = "button";
            unsealButton.textContent = "Unseal";
            unsealButton.addEventListener("click", function () {
              valueOutput.hidden = false;
              valueOutput.textContent = "Unsealing…";
              unseal(nodeId, entry.entry_id, storage).then(function (value) {
                valueOutput.textContent = value;
              }).catch(function (error) { setStatus(error.message, true); });
            });
            var deleteButton = document.createElement("button");
            deleteButton.type = "button";
            deleteButton.textContent = "Delete";
            deleteButton.addEventListener("click", function () {
              deleteEntry(nodeId, entry.entry_id, storage).then(renderEntries)
                .then(function () { valueOutput.hidden = true; setStatus("Entry deleted from the active vault view."); })
                .catch(function (error) { setStatus(error.message, true); });
            });
            item.append(label, document.createTextNode(" · sealed value hidden · "), unsealButton, deleteButton);
            entries.appendChild(item);
          });
          document.getElementById("vault-head").textContent = standing.head;
          document.getElementById("vault-grade").textContent = "REPLAY MATCH";
        });
      });
    }

    document.getElementById("export-vault").addEventListener("click", function () {
      exportCustody(nodeId, storage).then(download).then(function () {
        setStatus("Custody file downloaded. It contains your private key; keep it in your custody.");
      }).catch(function (error) { setStatus(error.message, true); });
    });
    tabVault.addEventListener("click", function () { showPage("vault"); });
    tabKv.addEventListener("click", function () { showPage("kv"); });
    landingChoice.addEventListener("change", function () {
      var value = landingChoice.value === "kv" ? "kv" : "vault";
      storage.setItem("stegverse.skap.landing.v1:" + nodeId, value);
      showPage(value);
    });
    sealForm.addEventListener("submit", function (event) {
      event.preventDefault();
      var label = document.getElementById("seal-label").value;
      var value = document.getElementById("seal-value").value;
      seal(nodeId, label, value, storage).then(function () {
        sealForm.reset();
        valueOutput.hidden = true;
        return renderEntries();
      }).then(function () { setStatus("Value sealed. Its plaintext is not listed."); })
        .catch(function (error) { setStatus(error.message, true); });
    });

    status.textContent = "Checking this NodeID’s local vault…";
    initialize(nodeId, storage).then(function (result) {
      document.getElementById("vault-app").hidden = false;
      return Promise.all([renderEntries(), kvProjection(nodeId, storage)]).then(function (values) {
        renderProjection(values[1]);
        setStatus(result.created ? "Vault created on this device. Download the custody file to keep a copy." : "Vault record replayed: MATCH.");
      });
    }).catch(function (error) {
      setStatus(error.message, true);
    });
  }

  return {
    SCHEMA: SCHEMA,
    GENESIS: GENESIS,
    canonical: canonical,
    sha256: sha256,
    storageKey: storageKey,
    create: create,
    initialize: initialize,
    replay: replay,
    seal: seal,
    unseal: unseal,
    deleteEntry: deleteEntry,
    exportCustody: exportCustody,
    kvProjection: kvProjection,
    mount: mount
  };
}));
