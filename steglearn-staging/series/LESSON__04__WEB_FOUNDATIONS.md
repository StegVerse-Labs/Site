# Lesson 04: Web Foundations

StegLearn pay-as-you-go series, Path A Phase 0 (Computer and Developer
Foundations), Lesson 04. Phase 0 bundle: this lesson takes the
roadmap's web foundations topic: HTML, JSON, REST APIs, status
codes, headers, cookies and sessions. It also carries the roadmap's
second Phase 0 practice task: use curl to call a public API and
inspect its JSON response and HTTP status code.

## What this lesson teaches

Lesson 03 ended with a conversation: a request travels, a response
answers. This lesson takes that conversation apart. A web page is a
file of marked-up text. An API answer is usually the same trip
carrying JSON instead of a page. Every answer carries a verdict (its
status code) and a description of itself (its headers), and the
mechanism that lets a stateless conversation pretend to remember
you is the cookie. To explain what happens when a browser calls an
API, which the roadmap's ready-to-advance checklist asks of you,
you need all five pieces.

Every idea is taught in two columns, under the series' authoring
principle: the StegArchitecture form, and the traditional-runtime
counterpart it answers to, with the mapping stated. A discipline
keeps its own terms; the mapping is what lets two disciplines talk
about the same machinery on named ground. Where no counterpart
exists, the column records the absence and says so: ABSENT_NAMED.
Nothing is forced into a mapping it does not have.

## Part 1 (free): reading

### The conversation, taken apart

| Idea | Traditional-runtime form | StegArchitecture form |
|---|---|---|
| A page (HTML) | A file of text with markup: tags that say what each part is (a heading, a paragraph, a link). A server hands the file over; a browser renders it. The file itself is dumb; all the meaning is convention. | The page you are reading is the same kind of file. In the record's form its content is named by its hash, so the page a grader reads is provably the page that was served. This lesson's last workstation act hashes its own lab page to make the point an act rather than a claim. |
| JSON | A notation for data as text: objects, lists, strings, numbers. Both people and programs read it; nearly every API answers in it. | A receipt is canonical JSON: the entry's fields in sorted keys with fixed separators, hashed exactly as written. The mapping: JSON is how the web passes data between machines, and it is also, literally, the bytes the chain hashes. One notation carries both worlds. |
| A status code | The server's one-number verdict on a request, carried on the response's first line: 200 it stands, 404 no such thing, 500 the server failed, 501 the server does not do that. The number names a class; the reason is left to convention. | A crossing's disposition: ALLOW or DENY, with the failed predicate named in words on the receipt. The mapping: both are the verdict carried with the answer. The record's form names the reason where the web's form gives a number to look up, and a learner of either should be able to read the other's verdict at sight. |
| Headers | Lines of metadata about the answer that travel with it: its content type, its length, when it was made, who sent it. The body is the content; the headers are the description of the content. | A receipt's fields about the act: its kind, its Node ID, the hash of the act before it, the hash of what it output. The mapping: both are the part of the message that describes the message, and in both forms the description is checkable against the content it describes. |
| Cookies and sessions | The protocol itself forgets every request. To remember you, the server hands your browser a token (a cookie); your browser presents it with every later request, and the server keeps a session: a standing record of you, on its side, keyed by the token. | ABSENT_NAMED. No server-side session stands between acts, and no token is issued or remembered. Continuity is the chain itself: the learner's acts stand in order under their Node ID, and identity is carried on every receipt rather than in a token a server happens to remember. The absence is recorded here rather than mapped. |
| A REST API | An interface of verbs on named resources at addresses: GET a thing, POST a new thing, at paths that name the things. The contract is what may be presented at each address and what answers. | A rail's crossings: presentations at named endpoints, each answered by a receipted disposition. The mapping: both are contracts about what may be presented where, and what answers; the record's form adds that every answer stands permanently, attributed, where an API's answers evaporate unless someone logs them. |

### The pieces, in words

- HTML is text with tags. A browser reads the tags as instructions
  for display, but the file that traveled is only text: view source
  on any page and you are reading exactly what the server sent.
- JSON is the data dialect of the same conversation. Where HTML
  marks up a document for a person, JSON structures data for a
  program, and a well-formed JSON text can be checked mechanically:
  python3 -m json.tool either prints it back, formatted, or refuses
  it.
- A status code is three digits in classes: 2xx the request stands,
  3xx go elsewhere, 4xx the request was wrong, 5xx the server was.
  The class alone tells you whose move it is next.
- Headers are name and value lines. Content-Type says what the body
  is; Content-Length says how long; Set-Cookie hands over a token.
  curl -I asks for the headers alone (a HEAD request: the answer's
  description, without the answer).
- A cookie is a small string the server asks the browser to keep
  and present again. A session is what the server builds on that
  presentation: a memory it keeps of a client the protocol itself
  would forget. Everything convenient and everything risky about
  being remembered on the web lives in this one mechanism.

## Part 2 (free): practice on your own device

These five acts run on any machine you already hold with a terminal
and curl: a laptop, a school machine, or Termux on a phone. Nothing
additional is presented, so under the series' boundary rule they
are free, and they are the same acts the workstation part receipts.

1. Read a page as sent: in a browser, view the source of any page;
   or curl -s https://example.com and read what arrives. Find the
   title and one heading. State, in one sentence, what HTML is.
2. Read an answer's description: curl -s -I https://example.com.
   State the status code and what two of the headers say about the
   answer.
3. Call a public API (the roadmap's practice task): curl -s
   https://api.github.com/ and read the JSON. Find one field and
   state its value; then curl -s -o /dev/null -w '%{http_code}'
   the same address and state the status code.
4. Ask for what does not stand: curl -s -o /dev/null -w
   '%{http_code}' https://example.com/no-such-page. State the
   code, its class, and whose move it is.
5. Find your cookies: in your browser's settings, find where the
   cookies a site set on you are shown. State, in one sentence,
   what a cookie lets the server do across requests that the
   protocol alone would not.

## The resource gate

Here the lesson changes kind. Everything above ran on a machine you
already hold. The workstation part provisions a StegVM for your Node
ID: an additional resource, presented for this lesson. Under the
boundary rule, as free as it can be up to the point where additional
resources must be presented for the lesson, the payment stands here,
inside the lesson, at the act that needs the resource, with its cost
stack on the face:

Receipted actions (each at its ratified rung, on the 8374 rail in
USDC, mirrored from the USDT rungs on 4LPH4):

- Workstation acts receipted: spin-up, twelve command acts, teardown.
  14 receipt crossings at 0.0005 = 0.0070.
- Completion evaluation: the evaluation that grades the workstation
  acts and issues the completion receipt. 1 full evaluation at
  0.015 = 0.0150.
- Receipted actions total: 0.0220.

Computing power (the UI and the hosted lesson, and the provisioned
workstation): MEASURED, not estimated. On the staging host this
workstation's spin-up with full replay at this lesson's chain length
(14 receipts standing) measured 86 to 156 ms of wall time across
three trials, and a full teardown and spin-up cycle 0.20 to 0.26 s
(stegvm/BUNDLE__MEASUREMENTS.md, measured 2026-12-16). The
production term converts measured machine time at the provisioner's
metered rate when the production provisioner stands; in this
staging bundle the term is carried as measured, with its measurement
named, and is not priced.

Margin: MARGIN_TERM. The form of the margin is determined: a
percentage of the derived cost stack (the receipted actions plus the
measured compute), always collected on every sale to cover the
company payables. Its value, the percentage itself, is the owner's
to state and is not stated in this bundle; the term is carried as
the parameter MARGIN_TERM, never as an invented number.

Price = 0.0220 (receipted actions) + measured compute, with
MARGIN_TERM, its percentage, applied to that derived stack.

Separately, and only when a learner seeks it, the standing StegLearn
validation act (graded validation of the lesson's receipts) is
priced at $0.50, as it is across StegLearn. It is not part of this
lesson's gate; it is named here so the stack hides nothing.

In this staging bundle the gate is shown, not wired: no payment is
taken, and the wiring of the payment act to the 8374 rail in the
live face is a named remainder.

## Part 3 (behind the gate): the workstation

The payment provisions a StegVM under your Node ID. Its form is the
determined one: the instance is ephemeral; every act in it is
receipted by Node ID into a hash-chained log; spinning a new
instance up replays the receipts to the last available receipt, so
the instance is stateless and the record is the state; teardown
destroys the instance and loses nothing, because nothing lived only
in the instance.

The workstation runs its own tiny web server, written in act 2, so
every answer the lesson examines is an answer the learner's own
instance gave: no claim in this part rests on a stranger's server.
The server's whole text is:

```python
import json
from http.server import BaseHTTPRequestHandler, HTTPServer

class H(BaseHTTPRequestHandler):
    def log_message(self, *a):
        pass
    def do_GET(self):
        if self.path == '/':
            body = b'<!DOCTYPE html>\n<html><head><title>Lab Page</title></head><body><h1>Web Foundations Lab</h1></body></html>\n'
            self.send_response(200)
            self.send_header('Content-Type', 'text/html')
            seen = self.headers.get('Cookie')
            if seen:
                self.send_header('X-Seen-Cookie', seen)
            self.send_header('Content-Length', str(len(body)))
            self.end_headers()
            self.wfile.write(body)
        elif self.path == '/data.json':
            body = json.dumps({'lesson': 'web-foundations', 'form': 'json'}).encode() + b'\n'
            self.send_response(200)
            self.send_header('Content-Type', 'application/json')
            self.send_header('Content-Length', str(len(body)))
            self.end_headers()
            self.wfile.write(body)
        elif self.path == '/login':
            body = b'logged in for the lab\n'
            self.send_response(200)
            self.send_header('Set-Cookie', 'session=lab-session; Path=/')
            self.send_header('Content-Length', str(len(body)))
            self.end_headers()
            self.wfile.write(body)
        else:
            body = b'no such page in the lab\n'
            self.send_response(404)
            self.send_header('Content-Length', str(len(body)))
            self.end_headers()
            self.wfile.write(body)

HTTPServer(('127.0.0.1', 8907), H).serve_forever()
```

The twelve receipted command acts (each server act starts the lab
server, asks, and stops it, inside the one act):

1. Write the page: web-lab/index.html, the lab page, and read it
   back.
2. Write the server: the program above, as web-lab/server.py.
3. Ask for the page: the full answer, status line and headers and
   body, curl -i against the lab server.
4. Ask for the data: /data.json, its JSON body and its
   application/json content type.
5. Ask for what does not stand: /missing, and its 404 recorded as
   the act's finding.
6. Be handed a token: /login with a cookie jar; the Set-Cookie
   answer, and the jar's contents read back.
7. Present the token: the page asked for again with the jar; the
   server's X-Seen-Cookie header proves what it was shown.
8. Survey the verdicts: the three paths asked in a row, their three
   status codes in one act: 200, 200, 404.
9. Ask for the description alone: a HEAD request; headers with no
   body.
10. Call the public API: api.github.com, its JSON's first lines and
    its status code, the roadmap's practice task performed on the
    record (or the recorded fact that no answer came from this
    instance).
11. Check JSON by hand: a data file written, then validated and
    formatted by python3 -m json.tool.
12. Name the contents: the page, the data file, and the server
    itself, hashed. What the lesson served stands named by content.

When the acts stand, the completion evaluation grades them and the
lesson issues its completion receipt, bound to your Node ID and to
the head of your workstation chain. The catalog badge for this
lesson turns to Completed for your Node ID on that receipt, the same
rule the core lessons' badges already follow. Then the instance is
torn down. What you keep is the record: your receipts, which any
later instance replays, and which a grader can recompute without
trusting the instance, this page, or this lesson.

## What it proves, and what it does not prove

What it proves: that the acts on the completion receipt are exactly
the acts performed, under the named Node ID, with the exits and
output hashes shown; that the workstation's state at any point is
the fold of those receipts, reproducible by replay on a fresh
instance; and that the price of the gated part is the sum of the
stack shown at the gate.

What it does not prove: that the learner understands the web. The
receipts prove performance, not comprehension; the assessment below
is where comprehension is presented, and graded validation of it is
the separate $0.50 act. It does not prove the staging prototype is
the production workstation: the prototype's instance is an isolated
directory on one host, and the production provisioning is a named
remainder.

## Assessment

1. State the mapping for a status code: what does the web's verdict
   carry, what does the record's verdict carry, and what does each
   leave the reader to supply?
2. Which row of the table records an absence instead of a mapping,
   and what carries continuity between a learner's acts where the
   absent thing would have carried it?
3. In the workstation, acts 6 and 7: what did the server hand over,
   what did the next act present, and what header proved the
   presentation was seen?
4. At the gate: which single act in the lesson first requires an
   additional resource, and what are the three terms of the price,
   with the value or standing of each?
5. From the record: a learner's workstation chain stands at 16
   receipts. The cookie jar stands in one act's manifest. What does
   the jar file's hash in that receipt establish, and under whose
   Node ID do the acts stand attributed?
6. A learner explains the trip of a browser calling an API, the
   roadmap's checklist sentence. Using this lesson's pieces, state
   the trip in order: address, transport, encryption, request,
   verdict, description, body, and where being remembered would
   enter it.
