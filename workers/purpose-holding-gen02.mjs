// stegverse-purpose-holding-20261122 — GEN 02 (coordinator build, 2026-11-28)
// Successor to the filed GEN 01 source (SHA-256 e58413c8e0057e966b8652e4e4c2a8f8941ac9082a11cb1cd3218ee734b42ded,
// activation record CODEX__DOMAIN_ACTIVATIONS__RECORD__01, Drive 1LKz0EcalKD9zam3mQfBfjPpWiwtSMd1K).
// Delta: stegverse.com serves the StegVerse LLC offers page (prices of record, every line linked to its
// live surface) at every path. stegverse.me / stegverse.ai serve their GEN 01 texts VERBATIM.
// Deploy: replace the script content of worker stegverse-purpose-holding-20261122 on the existing
// Cloudflare account (routes unchanged) and read back https://stegverse.com/ + /pricing.
const TEXTS = {
 "stegverse.me": "StegVerse.me — KnowledgeVault distribution. The distribution face of the StegVerse Ecosystem KnowledgeVault: cleared public artifacts, published with their provenance. Material under custody is never distributed here. State: in activation, 2026-11-22.",
 "stegverse.ai": "StegVerse.ai — StegVerse AI and related AI development. This is the home of StegVerse AI (SVAI), the ecosystem's seated AI participant, and of the ecosystem's AI development work. StegVerse AI currently serves as a reporting participant; its determinations are published through the ecosystem record at stegverse.org. Ecosystem entities hold canonical addresses in this namespace. State: in activation, 2026-11-22."
};
const COM_HTML = "<!doctype html>\n<html lang=\"en\"><head><meta charset=\"utf-8\"><meta name=\"viewport\" content=\"width=device-width,initial-scale=1\"><title>StegVerse.com — Offers · StegVerse LLC</title></head><body><main>\n<h1>StegVerse.com — StegVerse LLC</h1>\n<p>The commercial home of StegVerse LLC (Texas, USA): strictly commercial products and company business. Research and development live at <a href=\"https://stegverse.org\">stegverse.org</a> (StegVerse-Labs). Every offer below is live at its own surface; follow the link to the offer itself.</p>\n\n<h2>Governed crossings for machines — 8374</h2>\n<p>Receipted crossings on the Base rail, priced per crossing: receipt-only, $0.0005 fee; full evaluation, $0.015 fee — plus the live settlement charge quoted at the offer. Offer and terms: <a href=\"https://8374.stegverse.org/offer\">8374.stegverse.org/offer</a></p>\n\n<h2>Governed crossings — 4LPH4 (Tron / USDT)</h2>\n<p>The same crossing tiers on the Tron rail, paid in USDT: receipt-only, $0.0005; full evaluation, $0.015. Offer and terms: <a href=\"https://4lph4.stegverse.org/offer\">4lph4.stegverse.org/offer</a></p>\n\n<h2>StegVerse Socials — post packs</h2>\n<p>One publication counts once across all platforms. Packs are prepaid per post and expire 90 days after purchase: I0 — 3 posts/month, $0.00; I1 — 5 posts at $0.50 per post; I2 — 20 posts at $0.45 per post; I3 — 50 posts at $0.37 per post; I4 — 500 posts at $0.25 per post. Service and posting record: <a href=\"https://socials.stegverse.com\">socials.stegverse.com</a></p>\n\n<h2>Mailed — physical mail from a digital order</h2>\n<p>Letter, $3; certified, $11; certified with return receipt, $14; tracked flat, $15. Order and proof surfaces: <a href=\"https://mailed.stegverse.com\">mailed.stegverse.com</a></p>\n\n<h2>Legal Briefs — legal work board</h2>\n<p>Per brief: $6.00 claim fee plus $23.00 service fee, plus 1% of the escrowed amount. The board: <a href=\"https://legal-briefs.stegverse.com\">legal-briefs.stegverse.com</a></p>\n\n<h2>Operational Suite</h2>\n<p>$150/month regular; $100/month Student Price. Suite surface: <a href=\"https://0r10n15.stegverse.org\">0r10n15.stegverse.org</a></p>\n\n<p>Prices are the prices of record for StegVerse LLC. Each linked surface states its own full terms; this page makes no offer beyond what is live at the moment of presentation. State: offers live, 2026-11-28.</p>\n</main></body></html>\n";
const escape = s => s.replaceAll('&','&amp;').replaceAll('<','&lt;').replaceAll('>','&gt;').replaceAll('"','&quot;');
const BASE_HEADERS = {'Cache-Control':'no-store','X-Content-Type-Options':'nosniff','Referrer-Policy':'no-referrer'};
export default {
 async fetch(request) {
  const host = new URL(request.url).hostname;
  if (host !== 'stegverse.com' && !Object.hasOwn(TEXTS, host)) return new Response('Not found', {status: 404});
  if (!['GET','HEAD'].includes(request.method)) return new Response('Method not allowed', {status: 405, headers: {Allow: 'GET, HEAD'}});
  if (host === 'stegverse.com') {
   return new Response(request.method === 'HEAD' ? null : COM_HTML, {status: 200, headers: {
    ...BASE_HEADERS, 'Content-Type': 'text/html; charset=utf-8',
    'Content-Security-Policy': "default-src 'none'; style-src 'unsafe-inline'; base-uri 'none'; form-action 'none'; frame-ancestors 'none'"}});
  }
  const text = TEXTS[host], title = text.split(' — ')[0];
  const body = '<!doctype html>\n<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>' + escape(title) + '</title></head><body><main><p>' + escape(text) + '</p></main></body></html>\n';
  return new Response(request.method === 'HEAD' ? null : body, {status: 200, headers: {
   ...BASE_HEADERS, 'Content-Type': 'text/html; charset=utf-8',
   'Content-Security-Policy': "default-src 'none'; base-uri 'none'; form-action 'none'; frame-ancestors 'none'"}});
 }
};
