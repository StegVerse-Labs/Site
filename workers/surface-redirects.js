// surface-redirects.js — redirects for broadcast public
// surfaces whose home moved. The rule (the principal, 2026-
// 12-31): an already broadcast public surface is never
// violated; if it must change, the previous page redirects to
// the new page.
//
// Entries, each with its move on the record:
//
// 1. The Sandbox front. Through December the chamber's public
//    front was 8374.stegverse.org/sandbox*; the belonging
//    determination (2026-12-22) moved the Sandbox to the
//    StegNode face — pages and doors alike at
//    stegverse.me/node/sandbox (doors register/position,
//    reads docket/health/matter) — and the old front was left
//    answering 404. Paths map onto the new home preserving
//    the subpath.
//
// 2. The media POC surface. media.stegverse.org was live and
//    broadcast in December (the assess experiment page,
//    /media/assess, 2026-12-06); the name was retired in the
//    2026-12-22 repositioning and its DNS record deleted,
//    while the content itself never moved — the EOS face
//    serves the same /media/* paths today. Paths map onto
//    eos.stegverse.org preserving the subpath; the root maps
//    to the media face.
//
// 3. The Lane Reference Door's previous address. The door
//    moved from reference.stegverse.me to
//    reference.stegverse.org on 2026-12-22 (grade placement)
//    and the .me record was deleted. Paths map onto the .org
//    door preserving the subpath.
//
// 4. The 8374 front's .ai name. 8374.stegverse.ai was retired
//    in the same repositioning; its home is the .org front.
//    Paths map onto 8374.stegverse.org preserving the
//    subpath.
//
// Method form: page reads (GET/HEAD) redirect 301; every
// other method redirects 308, which preserves the method and
// the body, so an act addressed to a previous page reaches
// the act's new home intact — the redirect governs the
// address, never drops the act.

const EXACT = [
  {
    host: "8374.stegverse.org",
    prefix: "/sandbox",
    targetBase: "https://stegverse.me/node/sandbox"
  }
];

const HOSTS = [
  {
    host: "media.stegverse.org",
    targetBase: "https://eos.stegverse.org",
    rootPath: "/media"
  },
  {
    host: "reference.stegverse.me",
    targetBase: "https://reference.stegverse.org",
    rootPath: "/"
  },
  {
    host: "8374.stegverse.ai",
    targetBase: "https://8374.stegverse.org",
    rootPath: "/"
  }
];

function redirect(location, method) {
  const status = ["GET", "HEAD"].includes(method) ? 301 : 308;
  return new Response(null, { status, headers: { location } });
}

export default {
  async fetch(request) {
    const url = new URL(request.url);
    for (const m of EXACT) {
      if (url.hostname === m.host
          && (url.pathname === m.prefix
              || url.pathname.startsWith(m.prefix + "/"))) {
        const rest = url.pathname.slice(m.prefix.length);
        return redirect(m.targetBase + rest + url.search,
                        request.method);
      }
    }
    for (const h of HOSTS) {
      if (url.hostname === h.host) {
        const path = url.pathname === "/" ? h.rootPath
                                           : url.pathname;
        return redirect(h.targetBase + path + url.search,
                        request.method);
      }
    }
    return new Response("not found", { status: 404 });
  }
};
