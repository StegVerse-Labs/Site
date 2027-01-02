# PLACEMENT NOTE — StegLearn Pay-As-You-Go Phase 3 (Site issue #2014)

This branch carries the thirteen Phase 3 lesson pairs already placed at
`steglearn/series/<slug>.html` / `.json` (byte-identical to
`steglearn-staging/series/`; verified 26/26 git-blob EQUAL before
carriage). The remaining edits cannot ride the connector that carried
the lesson files (the index and the Worker bundle exceed its per-call
payload), so they are specified here exactly, for the executing
checkout:

1. **Index** (`steglearn/index.html`): inside
   `<details class="cat" id="pay-as-you-go">`, insert the contents of
   `index-entries.fragment.html` (this directory) immediately after the
   Lesson 32 entry's `</a></li>` and before the closing `</ol>`. In the
   same file, change the series overview line
   `Phases 0, 1, and 2: thirty-two lessons` to
   `Phases 0, 1, 2, and 3: forty-five lessons`.
2. **Worker route map** (`steglearn/worker/steglearn-worker.js`): in
   the `PAGES` map, append the thirteen entries in
   `worker-routes.fragment.txt` (this directory) immediately after the
   `"/series/project-2-risk-classifier"` entry, comma-separated in the
   map's own form. (Precedent: PR #1882 placed a lesson by editing this
   same map, +2/−2.)
3. **Site chain** (`steglearn/state/chain.jsonl`): append the single
   line in `chain-entry-289.json` (this directory). Verify the chain
   replays MATCH at 289 entries under its rule
   (sha256(prev + "\n" + canonical entry without hash), genesis prev
   0×64).
4. Delete this `steglearn-phase3-placement/` directory in the same
   commit series, mark the PR ready, and merge on green checks.

After merge, the thirteen routes answer only once the steglearn Worker
is redeployed from the merged source; that deployment routes through
TV/TVC under the ecosystem's credential rule and is tracked there, not
in issue #2014.
