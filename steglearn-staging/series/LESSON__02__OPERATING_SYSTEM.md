# Lesson 02: Operating System Basics

StegLearn pay-as-you-go series, Path A Phase 0 (Computer and Developer
Foundations), Lesson 02. Phase 0 bundle: this lesson takes the
roadmap's operating-system basics topic: files, folders, processes,
memory, permissions, environment variables, PATH, services and logs.
Lesson 01 taught the command line you stand at; this lesson teaches
what stands around you while you stand there.

## What this lesson teaches

An operating system is the layer that decides what a file is, what a
process may do, whose memory is whose, and which programs answer to
which names. Phase 0 asks you to become comfortable using your
computer as an engineering workstation, and that comfort starts with
seeing this layer plainly: the tree of files, the processes standing
in it, the memory they hold, the permissions that govern them, and
the environment they inherit.

Every idea is taught in two columns, under the series' authoring
principle: the StegArchitecture form, and the traditional-runtime
counterpart it answers to, with the mapping stated. A discipline
keeps its own terms; the mapping is what lets two disciplines talk
about the same machinery on named ground. Where no counterpart
exists, the column records the absence and says so: ABSENT_NAMED.
Nothing is forced into a mapping it does not have.

## Part 1 (free): reading

### The layer underneath the command line

| Idea | Traditional-runtime form | StegArchitecture form |
|---|---|---|
| Files and folders | A mutable tree on a disk, changed in place. What a folder held yesterday is gone unless something copied it. | Contents are named by their hash. The tree standing now is a fold of the acts that built it, and any earlier state the receipts name can be materialized again. |
| Processes | A process is a running program: it holds state in its own memory, answers or waits, and lives until it exits or is killed. | An act is performed by an instance born for it. Between acts no process stands; what a process would have held in memory stands in the record instead, and the next instance folds it back. |
| Memory | RAM a process owns privately while it runs. When the process exits, its memory is freed and what it knew is gone. | The record is the memory that persists. An instance's own memory is scratch, used during an act and released with it; nothing the work needs may live only there. |
| Permissions | Mode bits on a file, checked by the kernel at the moment of access. A change takes effect silently and is invisible afterward unless someone kept an audit log. | A permission change is an act with a receipt. The mode standing now is the fold of the permission acts, and a downstream act grades against the receipted mode, not against a hope about how the file was left. |
| Environment variables | Settings inherited from whatever launched the process: ambient, different on every machine, and invisible in the work itself. | The instance's environment is pinned at spin-up and named. A variable an act sets is receipted with the act, and a variable that stands in no receipt does not survive the act that set it. This lesson's workstation demonstrates exactly that. |
| PATH | A search list of directories the shell consults silently when you name a program. Which program actually runs depends on ambient state you may never have seen. | PATH is part of the pinned environment named at spin-up, so which program an act ran is determinable from the record of the session, not from the habits of the machine it happened to run on. |
| A service between acts | Normal: daemons and services run continuously, holding ports, keeping logs, waiting to be asked. The system's memory of itself lives in those standing processes and their log files. | ABSENT_NAMED. No standing service keeps anything between acts. The chain is the log: every act already stands receipted, so nothing needs a resident process to remember it. An instance is summoned by the act that needs it and dismissed when the act stands. The absence is the form, recorded here rather than mapped. |

### The pieces, in words

- Files and folders form a tree. Every path you used in Lesson 01 is
  an address in that tree, and the tree is the operating system's
  first idea: everything the machine keeps, it keeps somewhere in
  the tree.
- A process is a program in the act of running. ps shows the ones
  standing now; each has an identifier (its PID), a parent that
  launched it, and memory it holds privately.
- Memory is finite and shared by contention: free shows how much
  stands, how much is used, and how much is available. A process
  that wants more than stands available fails, and the failure is
  the system's, stated plainly.
- Permissions are stated in a file's mode: who may read, write, or
  execute, for the owner, the group, and everyone else. chmod is
  the act that changes the statement; stat and ls -l are how you
  read it back.
- Environment variables are name and value pairs a process inherits
  at launch: HOME (where your tree begins), PATH (where programs
  are searched for), and any others the launcher set. export sets
  one for the life of that shell, and no longer.
- Services are processes the system itself keeps standing: they
  hold ports, answer requests, and write logs. Logs are the
  system's diary: /var/log on many systems, the journal on others.
  Reading them is how you ask the machine what it has been doing.

## Part 2 (free): practice on your own device

These five acts run on any machine you already hold: a laptop, a
school machine, or Termux on a phone. Nothing additional is
presented, so under the series' boundary rule they are free, and
they are the same acts the workstation part receipts.

1. Count what stands: ps aux | head, and then ps aux | wc -l. Name
   three processes you recognize and state, in one sentence, what a
   process is.
2. Read your environment: env | sort | head -20. Find PATH and
   HOME. State what PATH decides when you type a program's name.
3. Govern a file: write any file, chmod 600 it, and read the mode
   back with ls -l; then chmod 644 and read it back again. State
   what changed, and for whom.
4. Look at memory: free -m where it exists, or read the first lines
   of /proc/meminfo. State how much memory your machine has and
   how much stands available.
5. Find the diary: look at where your system keeps its logs (ls
   /var/log, or journalctl -n 5 where the journal exists; on
   Termux, your shell's own history | tail is the diary you hold).
   State, in one sentence, what a log is for.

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
(14 receipts standing) measured 105 to 207 ms of wall time across
three trials, and a full teardown and spin-up cycle 0.24 to 0.41 s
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

1. Name the system: uname, and the first lines of /etc/os-release.
2. Make the lab tree: mkdir -p os-lab/homework, and list what stands.
3. Watch processes: the first lines of ps aux.
4. Read memory: free -m, or /proc/meminfo where free is absent.
5. Write and govern: a note file written, chmod 600, the mode listed.
6. Govern again: chmod 644, the mode read back exactly with stat.
7. Read the pinned environment: PATH, HOME, and the Node ID the
   instance was spun up under.
8. Set a variable for one act: LAB_GREETING set and echoed.
9. Read it in the next act: LAB_GREETING stands unset, because each
   act runs in a fresh shell and only what the record carries
   persists. This act is the table's environment row, demonstrated.
10. Resolve names: which python3, which git, command -v sha256sum,
    against the pinned PATH.
11. The diary and the disk: the first names in /var/log, the
    filesystem's standing, and the workspace's size.
12. Services standing: the running services listed where the
    service manager answers, or the process list where it does not.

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

What it does not prove: that the learner understands the operating
system. The receipts prove performance, not comprehension; the
assessment below is where comprehension is presented, and graded
validation of it is the separate $0.50 act. It does not prove the
staging prototype is the production workstation: the prototype's
instance is an isolated directory on one host, and the production
provisioning is a named remainder.

## Assessment

1. State the mapping for memory: what holds a program's state
   between one command and the next in the traditional form, and
   what holds it in the StegArchitecture form?
2. Which row of the table records an absence instead of a mapping,
   and what stands in the record where the absent thing would have
   stood?
3. In the workstation, act 8 sets a variable and act 9 finds it
   unset. From the form, why? What would an act have to do for a
   setting to persist to the next act?
4. At the gate: which single act in the lesson first requires an
   additional resource, and what are the three terms of the price,
   with the value or standing of each?
5. From the record: a learner's workstation chain stands at 16
   receipts. The second chmod act stands among them. How does a
   grader establish the note file's mode standing now, and under
   whose Node ID do the acts stand attributed?
6. A learner tears down the workstation mid-lesson and spins up a
   new instance. State, from the form, where they resume and what,
   if anything, was lost.
