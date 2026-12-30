/* StegVerse hash-confirmed intake widget (HIL Gate, v2).
 *
 * Embed on any page:
 *   <script src="https://hub.stegverse.org/eos/widget.js" async></script>
 * Optional attributes on the script tag:
 *   data-base="https://hub.stegverse.org"  (intake API base)
 *   data-chamber="<slug>"                  (customer chamber;
 *                                           default is the public
 *                                           SV-011 house chamber)
 *   data-title="Submit for governed review"
 *
 * The widget renders a submission form at its own location in the
 * host page. On submit it computes the SHA-256 of the exact message
 * bytes in the browser and sends both to the receiver; the receiver
 * recomputes the hash locally and fails closed on mismatch before
 * anything is filed. Acceptance is immediate (HTTP 202 with the
 * item id); the completed receipt — item id, receiver-confirmed
 * hash, filed artifact's Drive id / bytes / MD5, the filing fee
 * block, and the continuation surfaces — lands as a state
 * transition, and the widget polls for it and renders it in place.
 * Submission itself is never gated on payment: ingress is
 * unconditional; on paid chamber plans the $0.10 filing fee binds
 * the receipted filing and accrues to the chamber account.
 */
(function () {
  var script = document.currentScript;
  var base = (script && script.getAttribute("data-base")) ||
    "https://hub.stegverse.org";
  var chamber = (script && script.getAttribute("data-chamber")) || "";
  var title = (script && script.getAttribute("data-title")) ||
    "Hash-confirmed intake — SV-011 Sandbox";

  var host = document.createElement("div");
  host.className = "sv-hilgate";
  if (script && script.parentNode) {
    script.parentNode.insertBefore(host, script.nextSibling);
  } else {
    document.body.appendChild(host);
  }

  var style = document.createElement("style");
  style.textContent = [
    ".sv-hilgate{font:14px/1.5 system-ui,-apple-system,'Segoe UI',sans-serif;",
    "color-scheme:light dark;max-width:560px;border:1px solid #8884;",
    "border-radius:10px;padding:16px 18px;margin:12px 0}",
    ".sv-hilgate h3{margin:0 0 4px;font-size:16px}",
    ".sv-hilgate .sv-ready{font-size:12.5px;opacity:.75;margin-bottom:10px}",
    ".sv-hilgate textarea{width:100%;box-sizing:border-box;min-height:110px;",
    "padding:8px;border-radius:6px;border:1px solid #8886;font:inherit;",
    "background:transparent;color:inherit}",
    ".sv-hilgate button{margin-top:10px;padding:8px 18px;border-radius:6px;",
    "border:1px solid #8886;background:#8882;color:inherit;font:inherit;",
    "cursor:pointer}",
    ".sv-hilgate button:disabled{opacity:.45;cursor:default}",
    ".sv-hilgate .sv-receipt{margin-top:12px;font-size:13px;",
    "border-top:1px solid #8884;padding-top:10px;word-break:break-all}",
    ".sv-hilgate .sv-receipt b{font-weight:600}",
    ".sv-hilgate .sv-err{margin-top:12px;font-size:13px;color:#c0392b}",
    ".sv-hilgate .sv-fence{opacity:.7;font-size:12.5px;margin-top:6px}",
    ".sv-hilgate .sv-cont{margin-top:8px;font-size:13px}"
  ].join("");
  host.appendChild(style);

  var h = document.createElement("h3");
  h.textContent = title;
  host.appendChild(h);

  var ready = document.createElement("div");
  ready.className = "sv-ready";
  ready.textContent = "Checking receiver readiness…";
  host.appendChild(ready);

  var ta = document.createElement("textarea");
  ta.setAttribute("aria-label", "Message to file");
  ta.placeholder = "The work, question, or record to file…";
  host.appendChild(ta);

  var btn = document.createElement("button");
  btn.textContent = "File it — hash-confirmed";
  btn.disabled = true;
  host.appendChild(btn);

  var out = document.createElement("div");
  host.appendChild(out);

  function esc(s) {
    var d = document.createElement("div");
    d.textContent = s == null ? "" : String(s);
    return d.innerHTML;
  }

  function checkReady() {
    fetch(base + "/eos/readiness", { method: "GET" })
      .then(function (r) { return r.json(); })
      .then(function (d) {
        if (d && d.ready) {
          ready.textContent = "Receiver ready — " +
            (d.receiver ? d.receiver.name : "SV-011") +
            ". Your message is hashed in this browser; the receiver " +
            "must confirm the same hash before anything is filed.";
          btn.disabled = false;
        } else {
          ready.textContent = "Receiver not ready — submissions are " +
            "held by the gate until the receiver path answers. " +
            "Nothing is lost; retry shortly.";
          btn.disabled = true;
        }
      })
      .catch(function () {
        ready.textContent = "Receiver readiness could not be read — " +
          "submissions are held until it answers.";
        btn.disabled = true;
      });
  }
  checkReady();

  function sha256Hex(text) {
    var bytes = new TextEncoder().encode(text);
    return crypto.subtle.digest("SHA-256", bytes).then(function (buf) {
      return Array.prototype.map.call(new Uint8Array(buf), function (b) {
        return ("0" + b.toString(16)).slice(-2);
      }).join("");
    });
  }

  function renderReceipt(itemId, row) {
    var rc = row.receipt || {};
    var fee = row.fee || {};
    var html = '<div class="sv-receipt"><b>Filed — ' + esc(itemId) +
      "</b> · state " + esc(row.stage || "INGRESS_ACCEPTED") +
      "<br>message_sha256: " + esc(rc.message_sha256 || "") +
      "<br>artifact: " + esc(rc.artifact || "") + " (" +
      esc(rc.artifact_bytes) + " bytes, MD5 " +
      esc(rc.artifact_md5) + ")" +
      "<br>artifact Drive id: " + esc(rc.artifact_drive_id);
    if (fee.status) {
      html += "<br>filing fee: $" + esc(fee.amount_usd || "0.00") +
        " — " + esc(fee.status);
    }
    if (row.continuations && row.continuations.length) {
      html += '<div class="sv-cont">Continue this work: ' +
        row.continuations.map(function (c) {
          return '<a href="' + esc(c.url) + '">' + esc(c.name) +
            "</a> (" + esc(c.terms) + ")";
        }).join(" · ") + "</div>";
    }
    html += '<div class="sv-fence">Ingress accepted proves filing ' +
      "only — not review and not a determination.</div></div>";
    out.innerHTML = html;
  }

  function pollState(itemId, tries) {
    fetch(base + "/eos/state?ids=" + encodeURIComponent(itemId))
      .then(function (r) { return r.json(); })
      .then(function (d) {
        var row = (d.items || [])[0] || {};
        if (row.stage === "INGRESS_ACCEPTED" ||
            row.stage === "CLAIMED" || row.stage === "DELIBERATED") {
          btn.disabled = false;
          btn.textContent = "File it — hash-confirmed";
          renderReceipt(itemId, row);
          ta.value = "";
        } else if (row.stage === "FAILED_CLOSED") {
          btn.disabled = false;
          btn.textContent = "File it — hash-confirmed";
          var f = row.failure || {};
          out.innerHTML = '<div class="sv-err">The filing carriage ' +
            "failed closed (" + esc(f.failure_code || "ERROR") +
            "). Nothing was charged; resubmitting the same message " +
            "is safe — its hash identifies it.</div>";
        } else if (tries > 0) {
          out.innerHTML = '<div class="sv-receipt">Accepted — ' +
            esc(itemId) + ". Hash confirmed at the receiver; the " +
            "filing is being carried to the chamber record…</div>";
          setTimeout(function () { pollState(itemId, tries - 1); },
                     8000);
        } else {
          btn.disabled = false;
          btn.textContent = "File it — hash-confirmed";
          out.innerHTML = '<div class="sv-receipt">Accepted — ' +
            esc(itemId) + ". The receipt is still in carriage; " +
            "read it any time at " + esc(base) + "/eos/state?ids=" +
            esc(itemId) + "</div>";
        }
      })
      .catch(function () {
        if (tries > 0) {
          setTimeout(function () { pollState(itemId, tries - 1); },
                     8000);
        }
      });
  }

  btn.addEventListener("click", function () {
    var message = ta.value.replace(/^\s+|\s+$/g, "");
    out.innerHTML = "";
    if (!message) {
      out.innerHTML = '<div class="sv-err">The message is empty — ' +
        "nothing was filed.</div>";
      return;
    }
    btn.disabled = true;
    btn.textContent = "Hashing…";
    sha256Hex(message).then(function (sha) {
      var payload = { message: message, sha256: sha };
      if (chamber) payload.chamber = chamber;
      return fetch(base + "/eos/submit", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(payload)
      }).then(function (r) {
        return r.json().then(function (body) {
          return { status: r.status, body: body };
        });
      });
    }).then(function (res) {
      if (res.status === 422) {
        btn.disabled = false;
        btn.textContent = "File it — hash-confirmed";
        out.innerHTML = '<div class="sv-err">Hash mismatch — the ' +
          "receiver computed a different SHA-256 than this browser " +
          "sent, so nothing was filed. Resubmit the exact message." +
          "</div>";
      } else if ((res.status === 202 || res.status === 200) &&
                 res.body.item_id) {
        btn.textContent = "Filing…";
        pollState(res.body.item_id, 40);
      } else {
        btn.disabled = false;
        btn.textContent = "File it — hash-confirmed";
        out.innerHTML = '<div class="sv-err">The filing was not ' +
          "accepted (" + res.status + ": " +
          esc((res.body && (res.body.failure_code || res.body.error)) ||
              "unknown") + "). Nothing was charged.</div>";
      }
    }).catch(function () {
      btn.disabled = false;
      btn.textContent = "File it — hash-confirmed";
      out.innerHTML = '<div class="sv-err">The receiver could not ' +
        "be reached — nothing was filed.</div>";
    });
  });
})();
