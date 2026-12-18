# Lesson 13: Files and Data

StegLearn pay-as-you-go series, Path A Phase 1 (Programming &
Software Engineering), Lesson 13. The roadmap's fifth Python topic
is files and data: CSV, JSON, pathlib, serialization, and SQLite.
Everything before this lesson lived and died inside a run; this
lesson is about what stands afterward. A file is a program's
memory with the process gone; a database is a file that answers
questions and enforces its own rules about what may stand in it.

## What this lesson teaches

Persistence, performed in its plainest forms: CSV read as rows and
converted by the reader's own act; the same rows carried through
JSON and read back as dictionaries; a pickle roundtrip proved
equal; a directory walked with pathlib; and a SQLite table whose
UNIQUE and CHECK constraints refuse the duplicate and the negative
in the database's own words, closing with a transaction that
commits two rows and rolls one back, the count standing at 7 after
each.

Every idea is taught in two columns, under the series' authoring
principle: the StegArchitecture form, and the traditional-runtime
counterpart it answers to, with the mapping stated. A discipline
keeps its own terms; the mapping is what lets two disciplines talk
about the same machinery on named ground. Where no counterpart
exists, the column records the absence and says so: ABSENT_NAMED.
Nothing is forced into a mapping it does not have.

## Part 1 (free): reading

### What stands after the process exits

| Idea | Traditional-runtime form | StegArchitecture form |
|---|---|---|
| A CSV file | Rows of text, comma-separated, one record per line under a header. It is the plainest data form there is: any tool reads it, and nothing enforces it but the writer's care. | A chain file is lines of JSON, one entry per line, under the same plainness: any tool reads it. The mapping: both bet on plain text surviving every tool change; the record form adds a hash per line, so the plainness is checkable, not just readable. |
| JSON and types | JSON names objects, arrays, strings, numbers, and booleans. It has no dates and no tuples, and every number arrives as text until a reader converts it: the conversion is the reader's stated act, or the bug. | A canonical serialization is the same discipline made exact: the hashed bytes of an entry are a stated canonical form of its content, so two serializers of the same content produce the same hash. The mapping: the form of the bytes is part of the claim, in a JSON file and in a chain alike. |
| pathlib | Paths as objects: joined with /, tested with .exists(), walked with .glob(). The path is data the program can reason about, not a string it hopes is shaped right. | An entry names what it refers to by hash, an object the grader can resolve and check, not by a path the grader hopes still points at the same content. The mapping: refer to things by names that carry their own verification, where the filesystem lets you. |
| Serialization | An object turned into bytes that can be stored or sent, and back: pickle within Python, JSON across everything. The roundtrip is the test: what comes back must equal what went in. | A snapshot manifest is a serialization of a workstation's state: the files named by their hashes, restorable on a fresh instance, and the restore is graded by comparing the folded digest. The mapping: both are judged by the roundtrip; the record form makes the roundtrip a receipted act instead of a hope. |
| SQLite and constraints | A database in one file, queried in SQL, whose schema enforces its rules at the write: UNIQUE refuses a duplicate, CHECK refuses a value outside its condition, and the refusal is the database's, not the program's good intentions. | A crossing enforces its predicate at the presentation the same way: the rule stands at the point of writing, and a presentation outside it is refused with the predicate named, whoever wrote the presenting code. The mapping: put the rule where the write happens, so no caller can route around it. |
| A transaction | A group of writes that commit together or roll back together: the database stands at the state before, or the state after, never between. | A pair on the record is the same shape: the two entries of a determination stand together, and the chain's fold never presents a half-standing act as state. The mapping: atomicity is the promise that readers see wholes, in a database and in a record alike. |
| The open handle's position | Ordinary while a file is being read: a cursor stands somewhere in the stream, the next read continues from there, and two readers of one handle divide the file between them without either knowing. | ABSENT_NAMED. A chain has no cursor. Any grader begins at the genesis and folds, or names the exact sequence it starts from in its own receipt; a half-read state is a property of a handle in a process, and between acts no process and no handle stands. The absence is the form, recorded here rather than mapped. |

### The pieces, in words

- The csv module reads rows as lists, or as dictionaries under
  DictReader with the header naming the fields; every value
  arrives as a string, and converting qty to an integer is the
  reader's act.
- The json module writes Python structures to text with dump and
  reads them back with load; what JSON cannot carry, it refuses
  or flattens, so the schema is the writer's stated choice.
- pathlib's Path joins with /, reads and writes text in one call,
  lists a directory with iterdir, and finds by pattern with glob.
- pickle serializes Python objects to bytes and back; it is
  Python-only and must never load bytes from a source you do not
  trust, which the lesson states on its face.
- sqlite3 ships with Python: connect, execute SQL, commit. A
  schema states types and constraints: PRIMARY KEY, UNIQUE,
  CHECK, NOT NULL; an index is a standing structure that makes
  lookups by a column fast. A transaction is the work between a
  begin and a commit; rollback undoes all of it.

## Part 2 (free): practice on your own device

These five acts run on any machine you already hold, with Python 3
present. Nothing additional is presented, so under the series'
boundary rule they are free, and they are the same acts the
workstation part receipts.

1. Write five data rows as CSV with a header; read them back with
   the csv module and total one column, converting the strings
   yourself.
2. Convert the rows to JSON, read the JSON back, and show the
   first record as a dictionary with its number converted.
3. Roundtrip an object through pickle and prove equality; state
   one thing pickle may never be fed, and why.
4. Walk a folder with pathlib: list its files, name the CSV files
   among them by pattern, and write a one-line summary into a
   subfolder you create.
5. Build the table: a SQLite table with a UNIQUE pair and a CHECK,
   insert your rows, then attempt the duplicate and the negative,
   and read the refusals the database itself issues.

## The resource gate

Here the lesson changes kind. Everything above ran on a machine you
already hold. The workstation part provisions a StegVM for your
Node ID: an additional resource, presented for this lesson. Under
the boundary rule, as free as it can be up to the point where
additional resources must be presented for the lesson, the payment
stands here, inside the lesson, at the act that needs the resource,
with its cost stack on the face:

Receipted actions (each at its ratified rung, on the 8374 rail in
USDC, mirrored from the USDT rungs on 4LPH4):

- Workstation acts receipted: spin-up, twelve command acts,
  teardown. 14 receipt crossings at 0.0005 = 0.0070.
- Completion evaluation: the evaluation that grades the
  workstation acts and issues the completion receipt. 1 full
  evaluation at 0.015 = 0.0150.
- Receipted actions total: 0.0220.

Computing power (the UI and the hosted lesson, and the provisioned
workstation): MEASURED, not estimated. On the staging host this
workstation's spin-up with full replay at this lesson's chain
length (14 receipts standing) measured 64 to 79 ms of wall time
across three trials, and a full teardown and spin-up cycle 0.13 to
0.17 s (stegvm/PHASE1__MEASUREMENTS.md, measured 2026-12-16). The
production term converts measured machine time at the provisioner's
metered rate when the production provisioner stands; in this
staging bundle the term is carried as measured, with its
measurement named, and is not priced.

Margin: MARGIN_TERM. The form of the margin is determined: a
percentage of the derived cost stack (the receipted actions plus
the measured compute), always collected on every sale to cover the
company payables. Its value, the percentage itself, is the owner's
to state and is not stated in this bundle; the term is carried as
the parameter MARGIN_TERM, never as an invented number.

Price = 0.0220 (receipted actions) + measured compute, with
MARGIN_TERM, its percentage, applied to that derived stack.

Separately, and only when a learner seeks it, the standing
StegLearn validation act (graded validation of the lesson's
receipts) is priced at $0.50, as it is across StegLearn. It is not
part of this lesson's gate; it is named here so the stack hides
nothing.

In this staging bundle the gate is shown, not wired: no payment is
taken, and the wiring of the payment act to the 8374 rail in the
live face is a named remainder.

## Part 3 (behind the gate): the workstation

The payment provisions a StegVM under your Node ID. Its form is
the determined one: the instance is ephemeral; every act in it is
receipted by Node ID into a hash-chained log; spinning a new
instance up replays the receipts to the last available receipt, so
the instance is stateless and the record is the state; teardown
destroys the instance and loses nothing, because nothing lived
only in the instance.

The twelve receipted command acts:

1. Write records.csv: five rows of a stall's stock under a header
   (notebook and pen appearing twice, as real logs do).
2. Write readcsv.py: rows in, the quantity converted, the fold
   computed.
3. Run readcsv.py: rows 5, total qty 21, first item notebook.
4. Write tojson.py and readback.py: the rows out as JSON, and the
   JSON read back as dictionaries.
5. Run them: 5 records written; the first read back as
   {'date': '2026-06-01', 'item': 'notebook', 'qty': 3}, the qty
   standing as an integer because tojson converted it; 5 rows
   back.
6. Write roundtrip.py: the rows through pickle and back.
7. Run roundtrip.py: roundtrip equal True; the pickle form stands
   at 196 bytes; the text form and the binary form name the same
   rows.
8. Write paths.py: the lab walked with pathlib, a summary written
   into exports/.
9. Run paths.py: the lab's files listed in order, the CSV named
   by pattern, the summary standing at exports/summary.txt.
10. Write db.py: the sales table with UNIQUE(date, item), a CHECK
    on qty, and an index on item; the five rows inserted.
11. Run db.py: the duplicate refused in the database's own words
    (UNIQUE constraint failed: sales.date, sales.item); the
    negative refused (CHECK constraint failed: qty >= 0); rows
    standing 5, total qty 21.
12. Write and run tx.py, and hash the lab: two rows committed, 7
    standing; one more rolled back, still 7; the lab's files, the
    database among them, hashed into the receipt.

When the acts stand, the completion evaluation grades them and the
lesson issues its completion receipt, bound to your Node ID and to
the head of your workstation chain. The catalog badge for this
lesson turns to Completed for your Node ID on that receipt, the
same rule the core lessons' badges already follow. Then the
instance is torn down. What you keep is the record: your receipts,
which any later instance replays, and which a grader can recompute
without trusting the instance, this page, or this lesson.

## What it proves, and what it does not prove

What it proves: that the acts on the completion receipt are
exactly the acts performed, under the named Node ID, with the
exits and output hashes shown; that the workstation's state at any
point is the fold of those receipts, reproducible by replay on a
fresh instance; and that the price of the gated part is the sum of
the stack shown at the gate.

What it does not prove: that the learner's schemas are well
designed. The refusals prove these constraints fired on these
writes; choosing constraints for new data is Lesson 16's subject,
where the same table discipline becomes the core of the phase's
project. It does not prove the staging prototype is the production
workstation: the prototype's instance is an isolated directory on
one host, and the production provisioning is a named remainder.

## Assessment

1. State the mapping for a constraint: where does the rule stand
   in SQLite, where does a predicate stand at a crossing, and what
   can no caller do in either form?
2. Which row of the table records an absence instead of a mapping,
   and how does a grader state where in a chain it begins, where
   the absent thing would have held a place silently?
3. The CSV reader converted qty itself. From the pieces: what does
   every CSV value arrive as, and whose act is the conversion, in
   a file and in a JSON document alike?
4. At the gate: which single act in the lesson first requires an
   additional resource, and what are the three terms of the price,
   with the value or standing of each?
5. From the record: a learner's workstation chain stands at 16
   receipts. The db.py run's receipt is among them. What do its
   lines establish about the two refused writes, and under whose
   Node ID do the acts stand attributed?
6. A transaction is interrupted halfway by a crash. State what a
   reader of the database sees, and what a reader of a chain sees
   when a pair's second entry never landed.
