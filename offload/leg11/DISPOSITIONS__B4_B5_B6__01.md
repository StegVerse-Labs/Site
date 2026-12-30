# Offload Leg 11 — per-surface dispositions (B4 / B5 / B6)

**Issue:** StegVerse-Labs/Site#1949 · **Program:** CENSUS__AND__PROGRAM__OFFLOAD__COMPLETION__01 (Ecosystem KV coordination folder), Leg 11.
**Build carriage:** PR #1951, branch `copilot/offload-leg-11-member-services-sales-coordination` — opened by Copilot, stalled at 0 files; built directly by the coordinator seat per the ecosystem NodeID precedent (2026-12-29).
**Discharge split (of record on the issue):** this package is the build. The VM-down absence windows are run by the coordinator seat against the merged result; no window was run by this build, and no disposition below claims one.

## Census predicates

- **B4:** the reference door answers from an install on a lane's own surface; graded honestly — local-weight inference may remain a participation-install function rather than a Worker function; the predicate is that THIS VM's death does not remove it.
- **B5/B6:** each surface serves from its repo/KV form or a participation install, VM down; surfaces with no consumer may instead be retired on the record (a stated disposition, not silent death).

## Dispositions

### stegverse-seat — PARTICIPATION_INSTALL

- **Cluster / unit / port:** B4 / stegverse-seat / 8791
- **Package:** `offload/leg11/surfaces/stegverse-seat` (workspace tree `stegverse-seat`)
- **Consumer:** The lanes. Ecochat and the lane reference door both declare depends_on stegverse-seat in the fleet-restore manifest; the broker (:8791, demand-instantiated over a llama-server backend on :8790) is the seat every SVAI act on this VM is born from.
- **State heads at carriage:** none recorded
- **Absence window still needs:** Coordinator window (Legs 2-6 bracket form): stop stegverse-seat on this VM, unit files moved aside and masked, port 8791 refusing where applicable; seed state from the recorded heads (state transfer is a window-eve act); birth the surface from this package on a lane/StegNode install; verify with the VM down: a reference ask completes through the lane-installed broker (GET /health on :8791, backend born on demand); restore byte-identical and write the MIRROR DISPOSITION into the fleet-restore manifest entry for stegverse-seat.
- **Notes:** Model weights are an install-time asset, not carried (2.06 GB binary): Qwen2.5-Omni-3B-Q4_K_M.gguf from the weights tree recorded in SURFACE.json with size + SHA-256; the installing surface supplies the weights and llama-server (b7950).
- **Install asset (not carried):** `stegverse-ai-weights/Qwen2.5-Omni-3B__gguf-q4km/Qwen2.5-Omni-3B-Q4_K_M.gguf` — 2104932384 B, sha256 `f08c5521bb08f95f679b8978625863f71677e368ccc872e8debad7789794ec95` — model weights; supplied by the installing surface, never carried in the repo

### lane-reference-door — PARTICIPATION_INSTALL

- **Cluster / unit / port:** B4 / lane-reference-door / 8832
- **Package:** `offload/leg11/surfaces/lane-reference-door` (workspace tree `lane-reference`)
- **Consumer:** The Build Lanes, by the owner's 2026-12-11 proposal: lanes offload volume work (summarize, extract, classify, draft) to the local model instead of spending their own model consumption. state/ledger.jsonl carries receipted asks (3 entries at carriage — light but live use).
- **State heads at carriage:** state/ledger.jsonl (3 entries, sha256 fd315c3c6ba7c5cd…)
- **Absence window still needs:** Coordinator window (Legs 2-6 bracket form): stop lane-reference-door on this VM, unit files moved aside and masked, port 8832 refusing where applicable; seed state from the recorded heads (state transfer is a window-eve act); birth the surface from this package on a lane/StegNode install; verify with the VM down: GET /reference/health answers from the lane install and one receipted reference ask lands in its ledger; restore byte-identical and write the MIRROR DISPOSITION into the fleet-restore manifest entry for lane-reference-door.

### stegverse-ai-loop — PARTICIPATION_INSTALL

- **Cluster / unit / port:** B4 / stegverse-ai-loop / None
- **Package:** `offload/leg11/surfaces/stegverse-ai-loop` (workspace tree `stegverse-ai-loop`)
- **Consumer:** The SVAI seat itself: its working loop (Determination 01 / Amendments 01-03). receipts.jsonl (40,262 entries at carriage) is the HeartBeat source of record the wake clock reads.
- **State heads at carriage:** receipts.jsonl (40270 entries, sha256 4dbf79a6a428f8ea…)
- **Absence window still needs:** Coordinator window (Legs 2-6 bracket form): stop stegverse-ai-loop on this VM, unit files moved aside and masked, port None refusing where applicable; seed state from the recorded heads (state transfer is a window-eve act); birth the surface from this package on a lane/StegNode install; verify with the VM down: the loop cycles on the lane surface and its HB ticks append to its own receipts chain; restore byte-identical and write the MIRROR DISPOSITION into the fleet-restore manifest entry for stegverse-ai-loop.

### svai-hbclock — PARTICIPATION_INSTALL

- **Cluster / unit / port:** B4 / svai-hbclock / None
- **Package:** `offload/leg11/surfaces/svai-hbclock` (workspace tree `svai-wake`)
- **Consumer:** stegverse-ai-loop: the wake clock derives its activation period from the loop's workload vs compute budget, counted in HeartBeats from the loop's receipts.
- **State heads at carriage:** clock/hb_log.jsonl (13667 entries, sha256 c4a64b93cfacd327…); clock/hb_log.superseded-5s-design.jsonl (10 entries, sha256 4844c14a3d52f9ba…); clock/wake_log.jsonl (1 entries, sha256 be6fec2ca92cc8fa…)
- **Absence window still needs:** Coordinator window (Legs 2-6 bracket form): stop svai-hbclock on this VM, unit files moved aside and masked, port None refusing where applicable; seed state from the recorded heads (state transfer is a window-eve act); birth the surface from this package on a lane/StegNode install; verify with the VM down: the clock reads the lane-installed loop's receipts and schedules wake packets on that surface; restore byte-identical and write the MIRROR DISPOSITION into the fleet-restore manifest entry for svai-hbclock.
- **Notes:** Flagged on the record: a standing clock process sits in tension with the structure principle (heartbeat is an internal clock, observation only). The seat's redesign is the SVAI program's own question; this leg carries the function as it stands so this VM's death does not remove it.

### mailhub — REPO_FORM

- **Cluster / unit / port:** B5 / mailhub / 8808
- **Package:** `offload/leg11/surfaces/mailhub` (workspace tree `mailhub`)
- **Consumer:** Lane mail submission: the multi-lane mail door the lanes dispatch through (fleet manifest: depends_on stegverse-mail). State carries submissions (MH-000003 present) over a 6-entry chain.
- **State heads at carriage:** state/chain.jsonl (6 entries, sha256 e2ad7c3a5cae3cd6…); state/hub_account.json (state_json); state/submissions/MH-000001-C716B5CA.json (state_json); state/submissions/MH-000003-D21EF6CB.json (state_json)
- **Absence window still needs:** Coordinator window (Legs 2-6 bracket form): stop mailhub on this VM, unit files moved aside and masked, port 8808 refusing where applicable; seed state from the recorded heads (state transfer is a window-eve act); birth the surface from this package on a lane/StegNode install; verify with the VM down: a lane submits a delivery request (POST /submit) to the repo-installed hub and the offer/dispatch receipts land on its chain; restore byte-identical and write the MIRROR DISPOSITION into the fleet-restore manifest entry for mailhub.

### stegverse-mail — REPO_FORM

- **Cluster / unit / port:** B5 / stegverse-mail / 8805
- **Package:** `offload/leg11/surfaces/stegverse-mail` (workspace tree `stegverse-mail`)
- **Consumer:** Print-and-mail customers: the public order page (upload, price before pay, card/USDC/USDT, receipt pair before settlement). Cloudflare binding of record: CODEX__TASK__CLOUDFLARE__BINDING__01 in the surface tree.
- **State heads at carriage:** state/.skap_component_token (credential_state_excluded); state/chain.jsonl (46 entries, sha256 21b234070668a53b…); state/idempotency.json (state_json); state/orders/SVM-000001-B956315F.json (state_json)
- **Absence window still needs:** Coordinator window (Legs 2-6 bracket form): stop stegverse-mail on this VM, unit files moved aside and masked, port 8805 refusing where applicable; seed state from the recorded heads (state transfer is a window-eve act); birth the surface from this package on a lane/StegNode install; verify with the VM down: the order page answers from the repo install and a specimen order issues its receipt pair; restore byte-identical and write the MIRROR DISPOSITION into the fleet-restore manifest entry for stegverse-mail.

### receipt-mailer — REPO_FORM

- **Cluster / unit / port:** B5 / receipt-mailer / 8811
- **Package:** `offload/leg11/surfaces/receipt-mailer` (workspace tree `receipt-mailer`)
- **Consumer:** Every ecosystem service selling the $1.00 email option: gate-bound address custody for service receipts (this is the B5 receipt-mailer at :8811 identified in Leg 4's findings). notify_chain 3 entries.
- **State heads at carriage:** state/holds.json (state_json); state/notify_chain.jsonl (3 entries, sha256 8d337955f4428b53…); state/smtp.json (state_json); state/token.txt (credential_state_excluded)
- **Absence window still needs:** Coordinator window (Legs 2-6 bracket form): stop receipt-mailer on this VM, unit files moved aside and masked, port 8811 refusing where applicable; seed state from the recorded heads (state transfer is a window-eve act); birth the surface from this package on a lane/StegNode install; verify with the VM down: a HOLD opens and a receipted notification fires from the repo install; the address destruction entry lands on its chain; restore byte-identical and write the MIRROR DISPOSITION into the fleet-restore manifest entry for receipt-mailer.

### kv-assistant — REPO_FORM

- **Cluster / unit / port:** B5 / kv-assistant / 8809
- **Package:** `offload/leg11/surfaces/kv-assistant` (workspace tree `kv-assistant`)
- **Consumer:** Members: the receipt + follow-up register for member acts through ecosystem services (kv_assistant_chain, 10 entries). ALSO F01's kv-assistant (:8809): the chamber-side operation is Leg 7's scope (SV-011/knowledge-chamber #4 / PR #5); this leg carries the member-services source, and the :8809 absence window serves both legs — the coordinator sequences it once.
- **State heads at carriage:** state/kv_assistant_chain.jsonl (10 entries, sha256 f2fc997e2df32f5f…)
- **Absence window still needs:** Coordinator window (Legs 2-6 bracket form): stop kv-assistant on this VM, unit files moved aside and masked, port 8809 refusing where applicable; seed state from the recorded heads (state transfer is a window-eve act); birth the surface from this package on a lane/StegNode install; verify with the VM down: a member act's receipt + follow-up register read completes from the repo install (GET /health + chain replay MATCH); restore byte-identical and write the MIRROR DISPOSITION into the fleet-restore manifest entry for kv-assistant.

### recon-intake — REPO_FORM

- **Cluster / unit / port:** B5 / recon-intake / 8810
- **Package:** `offload/leg11/surfaces/recon-intake` (workspace tree `recon-intake`)
- **Consumer:** Documentation-package submitters entering the recon -> legal pipeline (recon_chain, 13 entries; custody in doc-escrow, handoff to legal-briefs).
- **State heads at carriage:** state/recon_chain.jsonl (13 entries, sha256 fcc878f5e9865376…)
- **Absence window still needs:** Coordinator window (Legs 2-6 bracket form): stop recon-intake on this VM, unit files moved aside and masked, port 8810 refusing where applicable; seed state from the recorded heads (state transfer is a window-eve act); birth the surface from this package on a lane/StegNode install; verify with the VM down: a specimen package intake receipts and grades from the repo install, custody reference landing in doc-escrow; restore byte-identical and write the MIRROR DISPOSITION into the fleet-restore manifest entry for recon-intake.

### goal-escrow — REPO_FORM

- **Cluster / unit / port:** B5 / goal-escrow / 8813
- **Package:** `offload/leg11/surfaces/goal-escrow` (workspace tree `goal-escrow`)
- **Consumer:** Funded-goal participants — lanes, persons, machines with a KV identity (goal_chain, 62 entries: registrations, deposits, claims, verified disbursements).
- **State heads at carriage:** state/goal_chain.jsonl (62 entries, sha256 695bfe2a32b7935e…); state/mirror_state.json (state_json); state/state.json (state_json)
- **Absence window still needs:** Coordinator window (Legs 2-6 bracket form): stop goal-escrow on this VM, unit files moved aside and masked, port 8813 refusing where applicable; seed state from the recorded heads (state transfer is a window-eve act); birth the surface from this package on a lane/StegNode install; verify with the VM down: a participant reads a goal's standing derived from the chain at query time on the repo install (replay MATCH at the recorded head); restore byte-identical and write the MIRROR DISPOSITION into the fleet-restore manifest entry for goal-escrow.

### legal-briefs — REPO_FORM

- **Cluster / unit / port:** B5 / legal-briefs / 8806
- **Package:** `offload/leg11/surfaces/legal-briefs` (workspace tree `legal-briefs`)
- **Consumer:** Brief posters and claiming counsel: board accounts stand at ACCT-000014, chain 158 entries — the most-exercised B5 board.
- **State heads at carriage:** state/chain.jsonl (158 entries, sha256 dec2093aa001a3b7…); state/remittance_rates.json (state_json); state/briefs/LB-000005-88B2490F.json (state_json); state/briefs/LB-000063-F9B9BF89.json (state_json)
- **Absence window still needs:** Coordinator window (Legs 2-6 bracket form): stop legal-briefs on this VM, unit files moved aside and masked, port 8806 refusing where applicable; seed state from the recorded heads (state transfer is a window-eve act); birth the surface from this package on a lane/StegNode install; verify with the VM down: the board answers from the repo install with accounts/briefs derived from the recorded chain head; restore byte-identical and write the MIRROR DISPOSITION into the fleet-restore manifest entry for legal-briefs.

### doc-escrow — REPO_FORM

- **Cluster / unit / port:** B5 / doc-escrow / 8807
- **Package:** `offload/leg11/surfaces/doc-escrow` (workspace tree `doc-escrow`)
- **Consumer:** recon-intake and legal-briefs: the escrow-separation custody both pipelines hold document bytes in (chain, 546 entries — the most-exercised B5 member). Escrowed document bytes are NOT carried in this package; custody state transfers at window time.
- **State heads at carriage:** state/board_token.txt (credential_state_excluded); state/chain.jsonl (546 entries, sha256 3807338340f86d0b…); state/meta/ESC-0177A0267BB5.json (state_json); state/meta/ESC-01B9243AF906.json (state_json)
- **Absence window still needs:** Coordinator window (Legs 2-6 bracket form): stop doc-escrow on this VM, unit files moved aside and masked, port 8807 refusing where applicable; seed state from the recorded heads (state transfer is a window-eve act); birth the surface from this package on a lane/StegNode install; verify with the VM down: a deposit/read-under-grant round trip completes on the repo install against window-transferred custody state; restore byte-identical and write the MIRROR DISPOSITION into the fleet-restore manifest entry for doc-escrow.
- **Notes:** Escrowed document bytes are custody state, never source: not carried. The window transfers custody state from the recorded head.

### facilitator-client — REPO_FORM

- **Cluster / unit / port:** B5 / facilitator-client / None
- **Package:** `offload/leg11/surfaces/facilitator-client` (workspace tree `facilitator-client`)
- **Consumer:** The x402-gated surfaces: the governed route to Coinbase's CDP x402 facilitator (verify/settle) that suite-intake's order route rides (facil_chain, 42 entries). Holds no credential — the CDP key is released from SKAP at the moment of each call.
- **State heads at carriage:** state/facil_chain.jsonl (42 entries, sha256 ac86b7fde53d04c0…); state/skap_component_token.txt (credential_state_excluded)
- **Absence window still needs:** Coordinator window (Legs 2-6 bracket form): stop facilitator-client on this VM, unit files moved aside and masked, port None refusing where applicable; seed state from the recorded heads (state transfer is a window-eve act); birth the surface from this package on a lane/StegNode install; verify with the VM down: a /supported + /verify round trip completes from the repo install under per-act SKAP release, receipts landing on its chain; restore byte-identical and write the MIRROR DISPOSITION into the fleet-restore manifest entry for facilitator-client.

### gig-board — REPO_FORM

- **Cluster / unit / port:** B6 / gig-board / 8831
- **Package:** `offload/leg11/surfaces/gig-board` (workspace tree `gig-board`)
- **Consumer:** Gig claimants and the public: the board of claimable gig work, every answer derived from gig_chain at query time (58 entries).
- **State heads at carriage:** state/gig_chain.jsonl (58 entries, sha256 4471c09f7f2178e6…)
- **Absence window still needs:** Coordinator window (Legs 2-6 bracket form): stop gig-board on this VM, unit files moved aside and masked, port 8831 refusing where applicable; seed state from the recorded heads (state transfer is a window-eve act); birth the surface from this package on a lane/StegNode install; verify with the VM down: the public board answers from the repo install, derived from the recorded chain head; restore byte-identical and write the MIRROR DISPOSITION into the fleet-restore manifest entry for gig-board.

### github-items-status — RETIRED_ON_RECORD

- **Cluster / unit / port:** B6 / github-items-status / 8830
- **Package:** `offload/leg11/surfaces/github-items-status` (workspace tree `github-items-status`)
- **Consumer:** NONE on the record. No unit declares a dependency on it, it serves no public face, and its function — the standing of GitHub-side work — is derivable at query time from the GitHub record itself through the connector, the route this very build used for every read. Source is archived in this package WITHOUT an installer; the on-VM unit stop and its fleet-restore manifest retirement are coordinator window-eve acts (the F10 lesson: a disposition not written into the restore manifest is not a disposition).
- **State heads at carriage:** none recorded
- **Absence window still needs:** Retirement graded on this record; coordinator writes the RETIRED disposition into the fleet-restore manifest and stops the unit at window time (no absence act).

### suite-intake — REPO_FORM

- **Cluster / unit / port:** B6 / suite-intake / 8816
- **Package:** `offload/leg11/surfaces/suite-intake` (workspace tree `suite-intake`)
- **Consumer:** Buyers at the stegverse.com offers surface (stegverse.com answered 200 at build): the x402-gated Operational Suite order route (PRICE SCHEDULE 01). Depends on the 8374 crossing family — discharged at whole-function grade by Legs 2 and 5.
- **State heads at carriage:** none recorded
- **Absence window still needs:** Coordinator window (Legs 2-6 bracket form): stop suite-intake on this VM, unit files moved aside and masked, port 8816 refusing where applicable; seed state from the recorded heads (state transfer is a window-eve act); birth the surface from this package on a lane/StegNode install; verify with the VM down: GET /offer answers from the repo install and the 402 challenge issues on an unpaid order; restore byte-identical and write the MIRROR DISPOSITION into the fleet-restore manifest entry for suite-intake.

### suites-page — REPO_FORM

- **Cluster / unit / port:** B6 / suites-page / 8804
- **Package:** `offload/leg11/surfaces/suites-page` (workspace tree `suites-page`)
- **Consumer:** The public at suites.stegverse.org (200 verified at build, 11,464 B): the 0R10N15 suite-generation on-ramp (Q-67). Chain 18 entries.
- **State heads at carriage:** state/chain.jsonl (18 entries, sha256 eb3c21b72e41139d…); state/counter.json (state_json); state/registry.json (state_json); state/specimen_product_key.json (state_json)
- **Absence window still needs:** Coordinator window (Legs 2-6 bracket form): stop suites-page on this VM, unit files moved aside and masked, port 8804 refusing where applicable; seed state from the recorded heads (state transfer is a window-eve act); birth the surface from this package on a lane/StegNode install; verify with the VM down: suites.stegverse.org answers from the repo install and a specimen intake receipts on its chain; restore byte-identical and write the MIRROR DISPOSITION into the fleet-restore manifest entry for suites-page.

### suites-specimen-product — REPO_FORM

- **Cluster / unit / port:** B6 / suites-specimen-product / 8899
- **Package:** `offload/leg11/surfaces/suites-page` (workspace tree `suites-page`)
- **Consumer:** The machine-economy router's standing specimen route: Leg 6's discharged crossing ran against 127.0.0.1:8899 /determination-check (fleet manifest: depends_on suites-page). Carried in the suites-page package, which holds both units of that tree.
- **State heads at carriage:** state/chain.jsonl (18 entries, sha256 eb3c21b72e41139d…); state/counter.json (state_json); state/registry.json (state_json); state/specimen_product_key.json (state_json)
- **Absence window still needs:** Coordinator window (Legs 2-6 bracket form): stop suites-specimen-product on this VM, unit files moved aside and masked, port 8899 refusing where applicable; seed state from the recorded heads (state transfer is a window-eve act); birth the surface from this package on a lane/StegNode install; verify with the VM down: the router's specimen route answers /determination-check from the repo install; restore byte-identical and write the MIRROR DISPOSITION into the fleet-restore manifest entry for suites-specimen-product.

### socials-landing — REPO_FORM

- **Cluster / unit / port:** B6 / socials-landing / None
- **Package:** `offload/leg11/surfaces/socials-landing` (workspace tree `socials-landing`)
- **Consumer:** The public at socials.stegverse.com (200 verified at build, 6,970 B): the public face of SOCIAL-POSTING-001. Member/post state is NOT carried (Personal-Information Invariant); source and chain heads only.
- **State heads at carriage:** state/author_urn.json (state_json); state/linkedin_auth_state.json (state_json); state/members.jsonl (14 entries, sha256 72ef7625e6ea12b6…); state/platforms.json (state_json)
- **Absence window still needs:** Coordinator window (Legs 2-6 bracket form): stop socials-landing on this VM, unit files moved aside and masked, port None refusing where applicable; seed state from the recorded heads (state transfer is a window-eve act); birth the surface from this package on a lane/StegNode install; verify with the VM down: socials.stegverse.com answers from the repo install, its pages projected over the window-transferred receipt record; restore byte-identical and write the MIRROR DISPOSITION into the fleet-restore manifest entry for socials-landing.
- **Notes:** Member and post state not carried (Personal-Information Invariant). Chain heads recorded; state transfers at window time.

### mykv-page — REPO_FORM

- **Cluster / unit / port:** B6 / mykv-page / 8824
- **Package:** `offload/leg11/surfaces/mykv-page` (workspace tree `mykv-launch`)
- **Consumer:** The public MyKV product page: the announcement at / and the SV-011 experiment paper at /paper (fleet manifest mykv-page, :8824). The served documents are carried; the SV-011 paper PDF is not (binary; regenerable from the carried .md). Form note: the content is static documents — at window time the face may be re-pointed to static derivation from this package without the resident server.
- **State heads at carriage:** none recorded
- **Absence window still needs:** Coordinator window (Legs 2-6 bracket form): stop mykv-page on this VM, unit files moved aside and masked, port 8824 refusing where applicable; seed state from the recorded heads (state transfer is a window-eve act); birth the surface from this package on a lane/StegNode install; verify with the VM down: the announcement and paper answer from the repo install (or its static derivation) at the public face; restore byte-identical and write the MIRROR DISPOSITION into the fleet-restore manifest entry for mykv-page.

### workspace-app — REPO_FORM

- **Cluster / unit / port:** B6 / workspace-app / 8827
- **Package:** `offload/leg11/surfaces/workspace-app` (workspace tree `workspace-app`)
- **Consumer:** Workspace members: the WorkSpace app face over the GEN 16/17 capability (:8827) — one system with kv-workspace-app and kv-interface. Convergence note: the app-repo carriage of these faces is also Leg 9's scope (StegVerse-Labs/kv-workspace-app #21 / PR #22); this package is the source carriage of record, and the coordinator sequences the two into one serving form at the window.
- **State heads at carriage:** none recorded
- **Absence window still needs:** Coordinator window (Legs 2-6 bracket form): stop workspace-app on this VM, unit files moved aside and masked, port 8827 refusing where applicable; seed state from the recorded heads (state transfer is a window-eve act); birth the surface from this package on a lane/StegNode install; verify with the VM down: the WorkSpace face answers from the converged off-VM form with this VM down; restore byte-identical and write the MIRROR DISPOSITION into the fleet-restore manifest entry for workspace-app.

### kv-workspace-app — REPO_FORM

- **Cluster / unit / port:** B6 / kv-workspace-app / 8826
- **Package:** `offload/leg11/surfaces/kv-workspace-app` (workspace tree `kv-workspace-app`)
- **Consumer:** Members: the KV Workspace app service (:8826) — enter a KV with one card, record acts, ask EOS over the KV's own record. One system with workspace-app and kv-interface; Leg 9 convergence note as for workspace-app.
- **State heads at carriage:** state/interface_chain.jsonl (20 entries, sha256 ed1ce7200cba4a70…); state/locations.json (state_json); state/projections.json (state_json); state/members/MyKV-DEMO/kv_assistant_chain.jsonl (44 entries, sha256 ad81d911d96525e2…)
- **Absence window still needs:** Coordinator window (Legs 2-6 bracket form): stop kv-workspace-app on this VM, unit files moved aside and masked, port 8826 refusing where applicable; seed state from the recorded heads (state transfer is a window-eve act); birth the surface from this package on a lane/StegNode install; verify with the VM down: a member KV entry + standing read completes from the converged off-VM form; restore byte-identical and write the MIRROR DISPOSITION into the fleet-restore manifest entry for kv-workspace-app.

### kv-interface — REPO_FORM

- **Cluster / unit / port:** B6 / kv-interface / 8825
- **Package:** `offload/leg11/surfaces/kv-interface` (workspace tree `kv-interface-service`)
- **Consumer:** Members at the GEN 17 one-card KV entry (fleet manifest: the mykv entry face, :8825). The runner is carried; the capability bytes are the SDK's (stegverse.kv_interface in the SDK staging tree) and are named in SURFACE.json as the install path's external input — the capability's home is the SDK, not this package.
- **State heads at carriage:** state/interface_chain.jsonl (2 entries, sha256 6b11128db6ecb974…); state/workspace/config.json (state_json); state/members/MyKV-DEMO/kv_assistant_chain.jsonl (8 entries, sha256 0f2cabb1a4829af5…); state/members/MyKV-DEMO/resident.json (state_json)
- **Absence window still needs:** Coordinator window (Legs 2-6 bracket form): stop kv-interface on this VM, unit files moved aside and masked, port 8825 refusing where applicable; seed state from the recorded heads (state transfer is a window-eve act); birth the surface from this package on a lane/StegNode install; verify with the VM down: one-card KV entry answers from the off-VM install with the SDK capability supplied at install; restore byte-identical and write the MIRROR DISPOSITION into the fleet-restore manifest entry for kv-interface.
- **Notes:** External input at install: the SDK capability bytes (stegverse.kv_interface). The 570-byte runner in this package only stands the surface.

### ecochat — REPO_FORM

- **Cluster / unit / port:** B6 / ecochat / 8792
- **Package:** `offload/leg11/surfaces/ecochat` (workspace tree `ecosystem-chat`)
- **Consumer:** Public visitors at the ecosystem-chat intake face (the Site repo's ecosystem-chat.html; fleet manifest: demand-instantiated, depends_on stegverse-seat). Its seat binding is an install-time URL (ECOCHAT_SEAT_URL), not a machine — it binds to the B4 seat package wherever that is installed.
- **State heads at carriage:** none recorded
- **Absence window still needs:** Coordinator window (Legs 2-6 bracket form): stop ecochat on this VM, unit files moved aside and masked, port 8792 refusing where applicable; seed state from the recorded heads (state transfer is a window-eve act); birth the surface from this package on a lane/StegNode install; verify with the VM down: the intake face answers from the repo install, its seat acts completing against the lane-installed seat; restore byte-identical and write the MIRROR DISPOSITION into the fleet-restore manifest entry for ecochat.

### system-state-hub — REPO_FORM

- **Cluster / unit / port:** B6 / system-state-hub / 8820
- **Package:** `offload/leg11/surfaces/system-state-hub` (workspace tree `system-state-page`)
- **Consumer:** EOS (the EOS card endpoint) and the stegstatus projection (fleet manifest: stegstatus depends_on system-state-hub). Binds loopback only by design — a node-local origin whose output is a published projection. Convergence with Leg 9 (F13 EOS faces) is the coordinator's to sequence.
- **State heads at carriage:** hilgate_component_token.txt (credential_state_excluded); receipts.jsonl (60 entries, sha256 05b0ea704d955f9c…)
- **Absence window still needs:** Coordinator window (Legs 2-6 bracket form): stop system-state-hub on this VM, unit files moved aside and masked, port 8820 refusing where applicable; seed state from the recorded heads (state transfer is a window-eve act); birth the surface from this package on a lane/StegNode install; verify with the VM down: /eos/readiness and the system-state projection answer from the repo install on the hosting surface; restore byte-identical and write the MIRROR DISPOSITION into the fleet-restore manifest entry for system-state-hub.
