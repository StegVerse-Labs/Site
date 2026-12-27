# Lesson 05: Developer Workflow: Git and GitHub

StegLearn pay-as-you-go series, Path A Phase 0 (Computer and Developer
Foundations), Lesson 05. Phase 0 bundle: this lesson takes the
roadmap's developer workflow topic: VS Code, terminal, Git, GitHub,
branches, commits, pull requests, README and issue tracking. It also
carries the roadmap's first Phase 0 practice task: create a GitHub
repository and make small, meaningful commits every study session.

## What this lesson teaches

Of everything in Phase 0, this lesson's machinery is the closest
relative of the record itself. Git is a chain of hashed snapshots
that a whole discipline already trusts with its work, and the
developer workflow built on it (edit, commit, branch, propose,
review, merge) is how that work is presented and determined in the
open. Learning Git is therefore two lessons in one: the workflow
every engineering team will expect of you, and a first sight of the
shape this ecosystem's receipts take, arrived at independently, a
decade and a half earlier, by a different discipline for its own
reasons.

Every idea is taught in two columns, under the series' authoring
principle: the StegArchitecture form, and the traditional-runtime
counterpart it answers to, with the mapping stated. A discipline
keeps its own terms; the mapping is what lets two disciplines talk
about the same machinery on named ground. Where no counterpart
exists, the column records the absence and says so: ABSENT_NAMED.
Nothing is forced into a mapping it does not have.

## Part 1 (free): reading

### The workflow that presents work for determination

| Idea | Traditional-runtime form | StegArchitecture form |
|---|---|---|
| A commit | A snapshot of the whole tree, named by its hash, carrying the hash of its parent commit and a message in the author's words. History is a chain of snapshots, and the hash makes any later edit to history visible. | A receipt: one act, named by its hash, carrying the hash of the act before it. The mapping is the closest in this phase, and this lesson says so plainly: Git already chains by hash. What the record's form adds is attribution on every link and a disposition for every presentation, which Git leaves to the workflow around it. |
| A branch | A movable pointer with a name, marking a line of work. Branches cost almost nothing, so work proceeds on named lines without disturbing the standing head. | A segment: a run of receipts under one heading on one chain. The mapping: both let work proceed on a named line while the standing state stays where it was, and both are how a long piece of work is kept from pretending to be finished before it is. |
| A merge | Two lines joined into one snapshot. Where both lines changed the same ground, the join stops and a person resolves the conflict by hand; the resolution is itself committed. | A fold: segments' receipts replayed into one standing state. Where two states cannot both stand, the record does not resolve silently: the conflict stands named, with both sides receipted, until a determination joins them. The mapping: both forms refuse to pretend a conflict is not there; they differ in who may close it and what the closing leaves behind. |
| A pull request | A proposal: merge my branch. It carries the diff, the discussion, and the review of others, and it joins the main line only when a maintainer accepts it. Until then it is visibly a proposal. | A presented crossing held for determination: proposed with its evidence, examined against the record, and answered ALLOW or DENY with the reasons standing. The mapping: both keep a proposal visibly a proposal until a determination joins it to the standing state, and both keep the discussion with the proposal. |
| A README | The repository's face: the file at the door that says what this is, how to run it, and where to look next, in prose, for a person who just arrived. | The face of a suite or a lesson carries the same duty: name the thing, its standing, and its evidence, at the door. The mapping: in both forms the face is a promise the rest of the contents are checked against. This lesson's first part is its README duty performed in full. |
| Issue tracking | Work items as tickets: opened with a description, discussed in the open, and closed when the work lands. The ticket is how work is presented before it is claimed. | A queue item: a single self-contained filing carrying its task, its eligibility, and its discharge form in its first lines. The mapping: both are the presented form of work not yet done, written to be picked up by someone who was not in the room when it was filed. |
| Rewriting history | Permitted: force-push replaces the shared past. Every clone that had the old past now diverges from it, and the replaced commits survive, if at all, as orphans. | ABSENT_NAMED. The record is append-only. A correction is a new receipt that names what it corrects; the corrected act and its correction stand side by side, and the fold accounts for both. There is no act in the form that rewrites a standing receipt, and the absence is the discipline, recorded here rather than mapped. |

### The pieces, in words

- Git tracks a folder's changes as commits. You stage changes (git
  add), seal them into a commit with a message (git commit), and
  read the chain with git log. git status is the question you ask
  constantly: what stands changed, staged, and clean, right now.
- A branch is a name for a line of commits. You switch to it, work,
  and the main line is untouched until a merge joins the lines.
  Small branches, merged often, are the working rhythm; the
  roadmap's practice task (small commits every session) is the same
  rhythm at the commit scale.
- GitHub is where repositories live in the open: the remote copy
  others clone, read, and propose changes to. A pull request is the
  proposal form; an issue is the work-item form; the README is the
  face. Your editor (VS Code, named by the roadmap) is where the
  local work happens, with its terminal open beside the files: the
  editor and the terminal are one workstation, not two subjects.
- Recovery is a first-class skill, and the roadmap's checklist
  names it: use Git without fear and recover from a basic mistake.
  git restore returns a file to its last committed state. The fear
  leaves when you have done it once and watched the mistake
  disappear from the standing tree while the commits stay.

## Part 2 (free): practice on your own device

These five acts run with accounts and tools that cost nothing: a
GitHub account is free, Git is free, and any terminal you already
hold will do, including Termux (pkg install git). Nothing additional
is presented by this lesson, so under the series' boundary rule
they are free, and they are the same acts the workstation part
receipts.

1. Open the repository (the roadmap's practice task): create a
   free GitHub account if you have none, and a repository with a
   README. State, in one sentence, what the README is for.
2. Commit twice locally: in any terminal, git init a practice
   folder, write a README, commit it; edit one line, commit again.
   Read git log --oneline and state what each commit's hash names.
3. Branch and return: make a branch, change a file on it, commit,
   switch back to the main line. State what the main line shows,
   and what a branch is, in one sentence.
4. Make the mistake and recover: edit a line badly, on purpose,
   then git restore the file. State what recovered you, and what
   would have happened to the mistake if you had committed it
   first.
5. File the work item: on GitHub, open an issue in your repository
   describing one thing to fix or add. State what an issue is for,
   and how it differs from a commit.

## The resource gate

Here the lesson changes kind. Everything above ran on machines and
accounts you already hold. The workstation part provisions a StegVM
for your Node ID: an additional resource, presented for this lesson.
Under the boundary rule, as free as it can be up to the point where
additional resources must be presented for the lesson, the payment
stands here, inside the lesson, at the act that needs the resource,
with its cost stack on the face:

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
(14 receipts standing) measured 72 to 83 ms of wall time across
three trials, and a full teardown and spin-up cycle 0.15 to 0.17 s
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

One honesty the workstation states on its face: GitHub itself does
not stand inside the instance. The push in act 12 goes to a bare
repository on the instance's own disk, standing in for the remote.
The mechanics are GitHub's mechanics exactly (a remote, a push, a
re-readable remote head); the host is a folder, not github.com, and
the lesson says so rather than dressing a local act in a remote
name.

The twelve receipted command acts:

1. Name yourself to Git: version read, and the lab identity set in
   the instance's own configuration (which stands in the workspace,
   and therefore in the manifest, because the instance's HOME is
   the workspace).
2. Begin the repository: git-lab made, the site repository
   initialized, its hidden .git shown.
3. Write the face: README.md written, and git status showing it
   untracked.
4. Stage it: git add, and status showing the change staged.
5. Commit it: the first commit, and the log's one line.
6. Change it: a section appended, and git diff stating what moved.
7. Commit again: the second commit; the log now reads as a small
   history, the roadmap's practice rhythm at lesson scale.
8. Branch: feature/notes created and switched to; the current
   branch read back.
9. Work on the branch: NOTES.md written and committed on the
   branch's line.
10. Merge: back on main, the branch merged with a merge commit; the
    graph drawn by the log.
11. The mistake and the recovery: a bad line appended, then git
    restore, and status clean. The checklist's sentence, performed.
12. Present it to a remote: a bare repository made beside the site,
    set as origin, main pushed to it, and the remote's head read
    back with ls-remote.

When the acts stand, the completion evaluation grades them and the
lesson issues its completion receipt, bound to your Node ID and to
the head of your workstation chain. The catalog badge for this
lesson turns to Completed for your Node ID on that receipt, the same
rule the core lessons' badges already follow. Then the instance is
torn down. What you keep is the record: your receipts, which any
later instance replays, and which a grader can recompute without
trusting the instance, this page, or this lesson. Note what replay
carries here: the repository itself stands in the manifest, .git and
all, so a new instance resumes with the history intact, because the
history was always files, and the files were always receipted.

A demonstration of this workstation stands in staging
(stegvm/DEMO__02__GIT__RECEIPTS.md): spin-up, the first five acts,
teardown, a second spin-up replaying to the last receipt, the folded
state matching, MATCH.

## What it proves, and what it does not prove

What it proves: that the acts on the completion receipt are exactly
the acts performed, under the named Node ID, with the exits and
output hashes shown; that the workstation's state at any point is
the fold of those receipts, reproducible by replay on a fresh
instance; and that the price of the gated part is the sum of the
stack shown at the gate.

What it does not prove: that the learner can work in a team
repository. The receipts prove performance, not comprehension; the
assessment below is where comprehension is presented, and graded
validation of it is the separate $0.50 act. It does not prove
anything about GitHub the service: no act in the workstation touched
it, and the lesson names the stand-in rather than claiming the
remote. It does not prove the staging prototype is the production
workstation: the prototype's instance is an isolated directory on
one host, and the production provisioning is a named remainder.

## Assessment

1. State the mapping for a commit: what does a commit's hash name,
   what does a receipt's hash name, and what does the record's form
   add to Git's chain?
2. Which row of the table records an absence instead of a mapping,
   and what act stands in its place when a learner commits a
   mistake and wants it corrected on the record?
3. In the workstation, act 11: the bad line was restored away
   without a commit. What state did the file return to, and what
   would stand different on the chain of commits if the mistake
   had been committed before it was noticed?
4. At the gate: which single act in the lesson first requires an
   additional resource, and what are the three terms of the price,
   with the value or standing of each?
5. From the record: a learner's workstation chain stands at 16
   receipts. The merge stands among the acts. Two identities appear
   in this lesson's work: the one in the git configuration and the
   one on the receipts. Name each, state where each stands, and
   which one a grader attributes the acts to.
6. A learner tears down the workstation after act 12 and spins up a
   new instance. State, from the form, what the new instance holds:
   the repository, its history, the remote, and what, if anything,
   was lost.
