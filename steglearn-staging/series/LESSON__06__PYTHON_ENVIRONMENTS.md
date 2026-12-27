# Lesson 06: Python Environments

StegLearn pay-as-you-go series, Path A Phase 0 (Computer and Developer
Foundations), Lesson 06. Phase 0 bundle: this lesson takes the
roadmap's environment management topic: Python installation, pip,
venv, requirements files, and configuration via environment
variables. It closes Phase 0: the roadmap's ready-to-advance
checklist asks that you can run a Python project in a clean virtual
environment and keep API keys out of source code, rotating an
exposed key, and both sentences are performed here.

## What this lesson teaches

Every program runs inside an environment: an interpreter of a
certain version, a set of packages of certain versions, and a set of
configuration values. Work that runs on one machine and fails on
another almost always differs in the environment, not the code.
Phase 0's last topic is the discipline of making the environment
explicit: isolated on purpose (venv), named as found (pip freeze),
asked for in writing (requirements), and configured from outside
the code (environment variables), with secrets kept out of the work
entirely.

Every idea is taught in two columns, under the series' authoring
principle: the StegArchitecture form, and the traditional-runtime
counterpart it answers to, with the mapping stated. A discipline
keeps its own terms; the mapping is what lets two disciplines talk
about the same machinery on named ground. Where no counterpart
exists, the column records the absence and says so: ABSENT_NAMED.
Nothing is forced into a mapping it does not have.

## Part 1 (free): reading

### The room the program runs in

| Idea | Traditional-runtime form | StegArchitecture form |
|---|---|---|
| A virtual environment | A directory holding its own interpreter links and its own packages, isolated from the system's Python and from every other project. Activate it and your shell's python and pip point into it; deactivate and they point back. | The StegVM instance itself: a directory holding one learner's workspace, born for them and torn down when the work stands. The mapping: venv is the isolation idea at language scale, and the workstation is the same idea at machine scale. This lesson's workstation contains both at once, an instance holding a venv, so the learner can compare the two forms of the one idea side by side. |
| pip | The installer: it fetches packages from an index, resolves their versions, and writes them into an environment. What stands afterward is whatever the installs left there. | The acts stand receipted: what an environment holds is the fold of the acts that built it, so a fresh instance rebuilds the environment from its record rather than trusting the environment as found. The mapping: both forms end with an environment standing; they differ in whether its contents can be re-derived or only inspected. |
| A requirements file | A written list of the packages and versions a project asks for, kept with the code, so another machine can be given the same environment. | A manifest: the files of a state named by their content hashes. The mapping: requirements asks for versions and trusts the index to mean the same thing tomorrow; a manifest names contents, and contents can be checked on any machine without trusting an index, a version, or anyone. Asking and naming are different strengths, and the lesson keeps both in view. |
| pip freeze | The opposite direction from requirements: a list of what actually stands in the environment right now, as found, versions pinned. It is the environment's statement about itself. | The state fold: what stands, as receipted. The mapping: freeze reads the environment; the fold reads the record. This lesson's last act hashes the freeze itself, so the found state stands named and any later drift between the environment and its statement is detectable. |
| Configuration by environment variable | A program reads its settings at run time from the environment it was launched in: a mode, a path, an address. The code carries no settings; the launch does. | The pinned environment: the instance's variables are set at spin-up and named, and an act's own settings stand in its receipt. The mapping: in both forms the setting lives outside the code; the record's form adds that the setting an act ran under is part of the act's evidence, not weather around it that no one recorded. |
| An API key | A secret string that admits its bearer. The discipline: never write it into source, keep it in the environment or a file the repository ignores, and rotate it (issue a new one, retire the old) the moment it may have been exposed. | ABSENT_NAMED in the record: no secret stands in a receipt, ever. Credentials are sealed in custody (SKAP) and presented at a crossing without being written into the work; the record shows that a credential was presented, by whom, and for what act, and never shows the credential. The absence is the security property, recorded here rather than mapped. |

### The pieces, in words

- Python the language is run by Python the interpreter, and
  machines hold several: the system's, and one per virtual
  environment. python3 --version answers which one you are talking
  to; sys.prefix answers where it lives. Most "works on my
  machine" is two different answers to those two questions.
- A venv is made once (python3 -m venv .venv) and entered by
  activation, which does nothing magical: it edits PATH so the
  environment's bin stands first, and sets a marker the prompt
  shows. The directory is the whole mechanism, which is why it can
  be deleted and remade at will.
- pip installs into whichever environment is active. pip list shows
  what stands; in a clean venv the list is short, pip itself and
  little else, and that shortness is the point: everything beyond
  it arrived by a decision someone can name.
- requirements.txt is the project's ask, one package per line,
  pinned when the version matters. pip freeze is the environment's
  answer. A healthy project keeps both, and treats a difference
  between them as a finding, not a nuisance.
- Configuration via environment variables keeps settings out of
  code: the same program runs in lab mode or production mode
  because its launch said so. The pattern to learn is reading with
  a stated default, so the absence of a setting is a visible fact,
  not a silent surprise.
- Secrets are configuration's sharp edge. A key in source code is
  published the moment the code is shared, and deleting the line
  later does not unpublish it: the history carries it. The cures
  are prevention (.gitignore naming the file that holds secrets,
  keys read from the environment) and, after exposure, rotation:
  the old key retired, a new one issued, because the exposed value
  must be made worthless, not merely removed.

## Part 2 (free): practice on your own device

These five acts run on any machine you already hold with Python 3:
a laptop, a school machine, or Termux on a phone, which provides
python and pip directly. Nothing additional is presented, so under
the series' boundary rule they are free, and they are the same acts
the workstation part receipts.

1. Ask the two questions: python3 --version and pip3 --version;
   then python3 -c 'import sys; print(sys.prefix)'. State what
   each answer names.
2. Make the clean room: in a practice folder, python3 -m venv
   .venv, activate it, and print sys.prefix again. Deactivate.
   State what activation changed, mechanically.
3. Read the short list: inside the venv, pip list. State why the
   list is short, and what would make it longer.
4. Configure from outside: write a two-line script that prints an
   environment variable with a default, and run it twice, once with
   the variable set on the command line and once without. State
   where each run's setting came from.
5. Guard the secret: write a .gitignore naming .env and .venv, and
   state in two sentences what it prevents and what it cannot cure,
   and what cures that instead.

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
(14 receipts standing) measured 65 to 84 ms of wall time across
three trials, and a full teardown and spin-up cycle 0.16 to 0.18 s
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

The twelve receipted command acts:

1. Ask the two questions of the instance: python3's version and
   path, and pip's version.
2. Make the clean room: py-lab made, and inside it a venv, .venv,
   with its bin listed. The isolation idea, twice nested: a venv
   inside an instance.
3. Prove the room is its own: the venv's python states its version
   and its prefix, which stands under py-lab, not under the system.
4. Run in the room: hello.py written and run by the venv's python.
5. Read the short list: pip list in the venv, pip and little else.
6. Ask and answer: requirements.txt written as the project's ask,
   and pip freeze captured as the environment's answer beside it.
7. See the search path: sys.path printed as JSON; where imports
   resolve, stated by the interpreter itself.
8. Configure from outside: LAB_MODE set on the act's own command
   line, read by the program, printed. The setting stands in the
   receipt's command, where a grader can see it.
9. Guard the secret: a .gitignore written naming .env, .venv, and
   __pycache__, and read back.
10. Rotate: a keys file written holding an exposed value, the value
    replaced by sed, and the old value's absence proven by count:
    zero occurrences stand. The exposed value is made worthless,
    not merely deleted, and the act says which it did.
11. Compare the two Pythons: the system's prefix and the venv's
    prefix in one act, side by side.
12. Name the environment: the script and the requirements hashed,
    and the freeze itself hashed, so the environment's statement
    about itself stands named by content.

When the acts stand, the completion evaluation grades them and the
lesson issues its completion receipt, bound to your Node ID and to
the head of your workstation chain. The catalog badge for this
lesson turns to Completed for your Node ID on that receipt, the same
rule the core lessons' badges already follow. Then the instance is
torn down. What you keep is the record: your receipts, which any
later instance replays, and which a grader can recompute without
trusting the instance, this page, or this lesson. Note what replay
carries here: the venv stands in the manifest as the files it is,
so a new instance materializes the same environment the receipts
built, interpreter links and all, because the record, not the
instance, was the state all along.

## What it proves, and what it does not prove

What it proves: that the acts on the completion receipt are exactly
the acts performed, under the named Node ID, with the exits and
output hashes shown; that the workstation's state at any point is
the fold of those receipts, reproducible by replay on a fresh
instance; and that the price of the gated part is the sum of the
stack shown at the gate.

What it does not prove: that the learner understands environments.
The receipts prove performance, not comprehension; the assessment
below is where comprehension is presented, and graded validation of
it is the separate $0.50 act. It does not prove the staging
prototype is the production workstation: the prototype's instance is
an isolated directory on one host, its snapshots carry the whole
workspace including the venv's files, and the production
provisioning, with a provisioner's own way of carrying an
environment, is a named remainder.

## Assessment

1. State the mapping for a virtual environment: what does a venv
   isolate, what does the workstation instance isolate, and what is
   the one idea both are forms of?
2. Which row of the table records an absence instead of a mapping,
   and what does a receipt show about a credential, exactly, where
   the absent thing would have stood?
3. In the workstation, act 10 rotates a key inside one act, so the
   exposed value never stands in a manifest. Suppose instead the
   value had been written in an earlier act and replaced in a
   later one. From the form: where would the exposed value still
   stand, and why does rotation, not deletion, remain the cure?
4. At the gate: which single act in the lesson first requires an
   additional resource, and what are the three terms of the price,
   with the value or standing of each?
5. From the record: a learner's workstation chain stands at 16
   receipts. The freeze's hash stands in the last act. What does
   that hash name, what would a different hash on a later reading
   establish, and under whose Node ID do the acts stand attributed?
6. Phase 0 closes here. State the checklist's four sentences back
   as your own standing: Git without fear and recovery from a
   mistake; what happens when a browser calls an API; a project
   running in a clean virtual environment; a key kept out of
   source, and the cure when one escapes. For each, name the lesson
   and the act, free or receipted, where you performed it.
