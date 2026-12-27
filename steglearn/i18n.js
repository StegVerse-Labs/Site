/* StegLearn language layer.
 *
 * One instrument per lesson; the words are data. This script swaps the
 * display words of a page for the language named in the address
 * (?lang=mr), in place, on the visitor's device. It never touches the
 * page's machinery: hashes, chains, verdicts and exhibit data are
 * computed values and record content, and they are never translated.
 * Only strings present in the dictionaries below are replaced, so any
 * text not in a dictionary (a hash, a record line, a student's own
 * typing) passes through unchanged by construction.
 *
 * The choice rides in the address. Internal links are rewritten to
 * carry it, so it reaches every lesson from any page. Nothing is
 * stored and nothing is fetched.
 */
(function () {
  var LANGS = [
    { code: "en", label: "English" },
    { code: "mr", label: "Marathi" },
    { code: "es", label: "Español" },
    { code: "fr", label: "Français" },
    { code: "it", label: "Italiano" },
    { code: "nl", label: "Nederlands" },
    { code: "ja", label: "日本語" },
    { code: "ko", label: "한국어" }
  ];

  /* Strings shared by every page (copy buttons and their feedback). */
  var BASE = {
    mr: {
      strings: {
        "Some entries are not yet translated and are shown in English.": "Kahi entries ajun bhashantarit kelelya nahit ani tya Ingrajit dakhvalya jatat.",
        "Copy": "Copy kara",
        "Copied": "Copy zala",
        "Selected": "Nivadla",
        "Nothing yet": "Ajun kahich nahi",
        "Nothing to copy yet.": "Ajun copy karayla kahich nahi.",
        "Copied.": "Copy zala.",
        "Hash selected.": "Hash nivadla.",
        "Hash selected. Use your copy command to copy it.": "Hash nivadla aahe. Copy karayla tuza copy command vapra."
      },
      patterns: []
    },
    es: {
      strings: {
        "Some entries are not yet translated and are shown in English.": "Algunas entradas aún no están traducidas y se muestran en inglés.",
        "Copy": "Copiar",
        "Copied": "Copiado",
        "Selected": "Seleccionado",
        "Nothing yet": "Nada todavía",
        "Nothing to copy yet.": "Nada que copiar todavía.",
        "Copied.": "Copiado.",
        "Hash selected.": "Hash seleccionado.",
        "Hash selected. Use your copy command to copy it.": "Hash seleccionado. Usa tu comando de copiar para copiarlo."
      },
      patterns: []
    },
    fr: {
      strings: {
        "Some entries are not yet translated and are shown in English.": "Certaines entrées ne sont pas encore traduites et sont affichées en anglais.",
        "Copy": "Copier",
        "Copied": "Copié",
        "Selected": "Sélectionné",
        "Nothing yet": "Rien pour le moment",
        "Nothing to copy yet.": "Rien à copier pour le moment.",
        "Copied.": "Copié.",
        "Hash selected.": "Hash sélectionné.",
        "Hash selected. Use your copy command to copy it.": "Hash sélectionné. Utilisez votre commande de copie pour le copier."
      },
      patterns: []
    },
    it: {
      strings: {
        "Some entries are not yet translated and are shown in English.": "Alcune voci non sono ancora tradotte e sono mostrate in inglese.",
        "Copy": "Copia",
        "Copied": "Copiato",
        "Selected": "Selezionato",
        "Nothing yet": "Ancora niente",
        "Nothing to copy yet.": "Niente da copiare ancora.",
        "Copied.": "Copiato.",
        "Hash selected.": "Hash selezionato.",
        "Hash selected. Use your copy command to copy it.": "Hash selezionato. Usa il tuo comando di copia per copiarlo."
      },
      patterns: []
    },
    nl: {
      strings: {
        "Some entries are not yet translated and are shown in English.": "Sommige vermeldingen zijn nog niet vertaald en worden in het Engels getoond.",
        "Copy": "Kopiëren",
        "Copied": "Gekopieerd",
        "Selected": "Geselecteerd",
        "Nothing yet": "Nog niets",
        "Nothing to copy yet.": "Nog niets om te kopiëren.",
        "Copied.": "Gekopieerd.",
        "Hash selected.": "Hash geselecteerd.",
        "Hash selected. Use your copy command to copy it.": "Hash geselecteerd. Gebruik je kopieeropdracht om hem te kopiëren."
      },
      patterns: []
    },
    ja: {
      strings: {
        "Some entries are not yet translated and are shown in English.": "一部の項目はまだ翻訳されておらず、英語で表示されています。",
        "Copy": "コピー",
        "Copied": "コピーしました",
        "Selected": "選択しました",
        "Nothing yet": "まだ何もありません",
        "Nothing to copy yet.": "まだコピーするものがありません。",
        "Copied.": "コピーしました。",
        "Hash selected.": "ハッシュを選択しました。",
        "Hash selected. Use your copy command to copy it.": "ハッシュを選択しました。コピーするには、コピー操作を使ってください。"
      },
      patterns: []
    },
    ko: {
      strings: {
        "Some entries are not yet translated and are shown in English.": "일부 항목은 아직 번역되지 않아 영어로 표시됩니다.",
        "Copy": "복사",
        "Copied": "복사됨",
        "Selected": "선택됨",
        "Nothing yet": "아직 없음",
        "Nothing to copy yet.": "아직 복사할 것이 없습니다.",
        "Copied.": "복사했습니다.",
        "Hash selected.": "해시를 선택했습니다.",
        "Hash selected. Use your copy command to copy it.": "해시를 선택했습니다. 복사 명령으로 복사하세요."
      },
      patterns: []
    }
  };

  function pageDict() {
    var extra = window.I18N_EXTRA || {};
    var out = {};
    for (var code in BASE) out[code] = BASE[code];
    for (var c in extra) {
      if (!out[c]) out[c] = { strings: {}, patterns: [] };
      var s = extra[c].strings || {}, p = extra[c].patterns || [];
      for (var k in s) out[c].strings[k] = s[k];
      out[c].patterns = out[c].patterns.concat(p);
    }
    return out;
  }

  function currentLang() {
    var m = /[?&]lang=([a-z]{2})/.exec(window.location.search || "");
    if (m) {
      for (var i = 0; i < LANGS.length; i++) if (LANGS[i].code === m[1]) return m[1];
    }
    return "en";
  }

  var applying = false;

  function translateText(text, dict) {
    var trimmed = text.replace(/^\s+|\s+$/g, "");
    if (!trimmed) return text;
    var rep = null;
    if (Object.prototype.hasOwnProperty.call(dict.strings, trimmed)) {
      rep = dict.strings[trimmed];
    } else {
      for (var i = 0; i < dict.patterns.length; i++) {
        var p = dict.patterns[i];
        if (p[0].test(trimmed)) { rep = trimmed.replace(p[0], p[1]); break; }
      }
    }
    if (rep === null) return text;
    var lead = /^\s*/.exec(text)[0], trail = /\s*$/.exec(text)[0];
    return lead + rep + trail;
  }

  function translateTree(root, dict) {
    var walker = document.createTreeWalker(root, NodeFilter.SHOW_TEXT, {
      acceptNode: function (node) {
        var p = node.parentElement;
        if (!p) return NodeFilter.FILTER_REJECT;
        var tag = p.tagName;
        if (tag === "SCRIPT" || tag === "STYLE" || tag === "TEXTAREA") return NodeFilter.FILTER_REJECT;
        if (p.closest && p.closest("[data-langbar]")) return NodeFilter.FILTER_REJECT;
        return NodeFilter.FILTER_ACCEPT;
      }
    });
    var nodes = [], n;
    while ((n = walker.nextNode())) nodes.push(n);
    for (var i = 0; i < nodes.length; i++) {
      var v = translateText(nodes[i].nodeValue, dict);
      if (v !== nodes[i].nodeValue) nodes[i].nodeValue = v;
    }
    var els = root.querySelectorAll ? root.querySelectorAll("[placeholder]") : [];
    for (var j = 0; j < els.length; j++) {
      var ph = els[j].getAttribute("placeholder");
      var t = translateText(ph, dict);
      if (t !== ph) els[j].setAttribute("placeholder", t);
    }
  }

  function carryLang(lang) {
    var links = document.querySelectorAll('a[href^="/"]');
    for (var i = 0; i < links.length; i++) {
      if (links[i].closest && links[i].closest("[data-langbar]")) continue;
      var href = links[i].getAttribute("href");
      href = href.replace(/([?&])lang=[a-z]{2}&?/, "$1").replace(/[?&]$/, "");
      if (lang !== "en") href += (href.indexOf("?") === -1 ? "?" : "&") + "lang=" + lang;
      links[i].setAttribute("href", href);
    }
  }

  function apply(lang) {
    var dicts = pageDict();
    carryLang(lang);
    if (lang === "en" || !dicts[lang]) return;
    var dict = dicts[lang];
    applying = true;
    document.documentElement.lang = lang;
    if (dict.strings[document.title]) document.title = dict.strings[document.title];
    translateTree(document.body, dict);
    var note = document.getElementById("lang-fallback-note");
    if (note) {
      note.textContent = dict.strings["Some entries are not yet translated and are shown in English."] || "";
      note.hidden = false;
    }
    applying = false;
  }

  function buildBar(lang) {
    var bar = document.createElement("div");
    bar.setAttribute("data-langbar", "");
    bar.style.cssText = "display:flex;gap:16px;align-items:center;max-width:720px;margin:0 auto 12px;font-size:16px;";
    if (window.location.pathname !== "/" && window.location.pathname !== "") {
      var home = document.createElement("a");
      home.textContent = "StegLearn";
      home.href = "/" + (lang !== "en" ? "?lang=" + lang : "");
      home.style.cssText = "color:inherit;font-weight:700;text-decoration:none;";
      bar.appendChild(home);
    }
    var sel = document.createElement("select");
    sel.setAttribute("aria-label", "Language");
    sel.style.cssText = "margin-left:auto;font-size:16px;color:inherit;background:transparent;border:1px solid currentColor;border-radius:6px;padding:2px 6px;";
    LANGS.forEach(function (L) {
      var o = document.createElement("option");
      o.value = L.code;
      o.textContent = L.label;
      if (L.code === lang) o.selected = true;
      sel.appendChild(o);
    });
    var no = document.createElement("option");
    no.value = "__new";
    no.textContent = "New language…";
    sel.appendChild(no);
    var mo = document.createElement("option");
    mo.value = "__json";
    mo.textContent = "JSON · machine";
    sel.appendChild(mo);
    sel.addEventListener("change", function () {
      if (sel.value === "__json") {
        var p = window.location.pathname;
        var slug = p === "/" || p === "" ? "index" : p.replace(/^\//, "");
        window.location.href = "/machine?page=" + slug;
      } else if (sel.value === "__new") {
        window.location.href = "/language-request";
      } else if (sel.value === "en") {
        window.location.href = window.location.pathname;
      } else {
        window.location.href = window.location.pathname + "?lang=" + sel.value;
      }
    });
    bar.appendChild(sel);
    document.body.insertBefore(bar, document.body.firstChild);
  }

  function init() {
    var lang = currentLang();
    buildBar(lang);
    apply(lang);
    if (lang !== "en") {
      var dicts = pageDict();
      if (dicts[lang]) {
        var dict = dicts[lang];
        var obs = new MutationObserver(function (muts) {
          if (applying) return;
          applying = true;
          for (var i = 0; i < muts.length; i++) {
            for (var j = 0; j < muts[i].addedNodes.length; j++) {
              var node = muts[i].addedNodes[j];
              if (node.nodeType === 3) {
                var v = translateText(node.nodeValue, dict);
                if (v !== node.nodeValue) node.nodeValue = v;
              } else if (node.nodeType === 1) {
                translateTree(node, dict);
              }
            }
            if (muts[i].type === "characterData") {
              var t = muts[i].target;
              var nv = translateText(t.nodeValue, dict);
              if (nv !== t.nodeValue) t.nodeValue = nv;
            }
          }
          applying = false;
        });
        obs.observe(document.body, { childList: true, subtree: true, characterData: true });
      }
    }
  }

  if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", init);
  else init();
})();
