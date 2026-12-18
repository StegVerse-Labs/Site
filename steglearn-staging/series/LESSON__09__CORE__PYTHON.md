# Lesson 09: Core Python: Syntax, Types, and Functions

StegLearn pay-as-you-go series, Path A Phase 1 (Programming &
Software Engineering), Lesson 09. Phase 0 put the learner at a
command line, in an operating system, on a network, with a
repository and an environment. Phase 1 begins the roadmap's goal
for the phase: write maintainable, testable software. Its first
Python topic is the core: variables, types, operators, conditions,
loops, functions, and scope. A program is a text that names values
and the operations over them; this lesson teaches the naming, the
types the names carry, the control of which lines run, and the
function, the named piece of program other pieces can call.

## What this lesson teaches

The core syntax of Python, performed rather than recited: values of
the five core types named by type(); conditions choosing and loops
repeating; functions with defaults and multiple returns; scope
deciding which names stand where, with its refusal caught and read;
and money kept in integer cents, because the first professional
habit in any language is representing quantities so the arithmetic
cannot drift.

Every idea is taught in two columns, under the series' authoring
principle: the StegArchitecture form, and the traditional-runtime
counterpart it answers to, with the mapping stated. A discipline
keeps its own terms; the mapping is what lets two disciplines talk
about the same machinery on named ground. Where no counterpart
exists, the column records the absence and says so: ABSENT_NAMED.
Nothing is forced into a mapping it does not have.

## Part 1 (free): reading

### Names, values, and the shape of a program

| Idea | Traditional-runtime form | StegArchitecture form |
|---|---|---|
| A variable | A name bound to a value in a running process. The binding lives in memory and changes as the program runs; between runs it is gone. | A name stands in a receipted act: the command that set it, the output that showed it. The binding a later act can rely on is the one the record carries, because the record is what survives the act. |
| A type | Every value carries one: int, float, str, bool, NoneType. The type decides which operations the value answers to, and a wrong operation is refused at the moment it is attempted. | A determination carries its kind the same way: a receipt, an evaluation, an anchor are different kinds of act, and an operation that fits one kind is refused against another. The mapping: in both forms the kind is part of the value, checked when the operation is attempted, not when the value is named. |
| Operators and money | Arithmetic operators work on numbers as the machine holds them: floats approximate, and 0.1 + 0.2 is not exactly 0.3. Money kept in floats drifts by fractions no one decided. | Amounts on the record are integers at a stated unit, micro-units on the rails, so a sum is exact and a grader recomputes it digit for digit. The mapping: represent the quantity so the arithmetic cannot drift; the integer cent and the micro-unit are the same discipline at different scales. |
| Conditions and loops | if chooses which lines run; for and while repeat lines while a condition holds. Control flow is the program deciding, from values, what happens next. | A crossing grades a presented act against a named predicate and disposes it: ALLOW or DENY, with the predicate in the receipt. The mapping: both are decisions taken from stated conditions at the moment of the act; the record form keeps the condition and the outcome together, where a program keeps only the branch it took. |
| A function | A named block with parameters and a return value. It hides its working inside and presents one contract: give these, get this. | A capability is the same shape at the record scale: a named operation with stated inputs, a stated output, and a receipt for each performance. The mapping: name the work once, call it from anywhere, and let the caller depend on the contract, not the working. |
| Scope | A name is visible where the rules say: a local name inside its function, a global name across the module. A name outside its scope does not exist for the code asking, and the refusal is a NameError. | A credential or a determination is visible only inside the scope that holds it: a key sealed to one scope answers no call from another, and the refusal names the scope. The mapping: visibility is a property of where a name stands, in a program and in the record alike. |
| A variable's value between acts | Ordinary and load-bearing: a long-running program holds values in variables between one operation and the next, and other parts of the program read them as the present state of the work. | ABSENT_NAMED. Between acts no variable stands anywhere. Each act runs in a fresh shell; what the next act may rely on is only what the receipts and the folded state carry. State is the fold of the record, never a value resting in a variable. The absence is the form, recorded here rather than mapped. |

### The pieces, in words

- A variable is a name bound to a value; the value carries a type,
  and type() names it: int for whole numbers, float for numbers
  with a fraction, str for text, bool for True and False, NoneType
  for None, the value that says no value stands.
- Operators act on values: + - * / for arithmetic, // for whole
  division, % for the remainder, == and < for comparison, and the
  comparisons answer bool. Conditions choose: if, elif, else.
  Loops repeat: for over a sequence, while while a condition
  holds, with range counting.
- A function is defined once with def, takes parameters, and
  returns a value; a parameter may carry a default, used when the
  caller passes nothing. A function may return several values at
  once, which arrive as a tuple.
- Scope decides visibility: a name assigned inside a function is
  local to it; a name at the module level is global, readable
  inside functions that do not shadow it; a name that stands in no
  visible scope raises NameError, and the program may catch that
  refusal and go on.
- Money is the standing caution: keep amounts in integer cents,
  and let division happen only where the remainder is named too.
  The workstation's register problem does its whole computation
  in cents and names its remainder in the output.

## Part 2 (free): practice on your own device

These five acts run on any machine you already hold: a laptop, a
school machine, or Termux on a phone, with Python 3 present.
Nothing additional is presented, so under the series' boundary
rule they are free, and they are the same acts the workstation
part receipts.

1. Name the types: in a Python prompt, ask type() of 7, 2.5, a
   word in quotes, True, and None; state what a type decides.
2. Run a loop by hand: print the squares of 1 to 5 with even or
   odd beside each, using a for loop and a condition; state which
   line chose the word.
3. Write a function: define a total for a list of numbers, and a
   price-with-tax that uses a default rate; call both and check
   the answers by hand.
4. Break scope on purpose: define a function that sets a name,
   call it, then ask for the name outside and read the NameError;
   state where the name stood.
5. Do money exactly: price three items in integer cents, apply a
   tax rate as integer arithmetic, and state the subtotal, the
   tax, and the change from a stated payment, with the remainder
   named.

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
length (14 receipts standing) measured 65 to 86 ms of wall time
across three trials, and a full teardown and spin-up cycle 0.13 to
0.16 s (stegvm/PHASE1__MEASUREMENTS.md, measured 2026-12-16). The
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

1. Write types.py: one value of each core type bound in order, 7,
   2.5, a word, True, None.
2. Run types.py: the type names stand in the receipt: int, float,
   str, bool, NoneType.
3. Write control.py: squares with parity, then a countdown.
4. Run control.py: 1 odd through 25 odd with the even squares
   marked, then 3, 2, 1, liftoff.
5. Write funcs.py: a total, a tax function with a default rate of
   0.1, and extremes returning a pair.
6. Run funcs.py: 10; 11.0 at the default rate; 12.5 at a passed
   rate of 0.25; the pair (1, 9).
7. Write scope.py: a global read, a local shadow, a function-local
   name, and a name that stands in no scope, its refusal caught.
8. Run scope.py: the five lines stand, the last of them the caught
   NameError printed as output, not a crash.
9. Write solve.py: the register problem in integer cents, prices
   and quantities as parallel lists.
10. Run solve.py: subtotal 1900, tax 190, total 2090, change 410,
    named as 4 whole dollars and 10 remainder cents.
11. Write session.py: the closing summary over the readings
    4, -1, 8, 0, 6, skipping the invalid one.
12. Run session.py and hash the lab: count 4, total 18, mean 4.5,
    with the six files' SHA-256 hashes standing in the receipt.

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

What it does not prove: that the learner can write a program of
their own. The receipts prove these programs ran with these
outputs; writing new ones is what the assessment presents, and the
phase's later lessons build on. It does not prove the staging
prototype is the production workstation: the prototype's instance
is an isolated directory on one host, and the production
provisioning is a named remainder.

## Assessment

1. State the mapping for a function: what does a function present
   to its caller, and what does a capability present to the act
   that calls it?
2. Which row of the table records an absence instead of a mapping,
   and what carries a value from one act to the next where the
   absent thing would have carried it?
3. In solve.py the money never touches a float. From the pieces:
   what goes wrong with money in floats, and what does the integer
   form make exact?
4. At the gate: which single act in the lesson first requires an
   additional resource, and what are the three terms of the price,
   with the value or standing of each?
5. From the record: a learner's workstation chain stands at 16
   receipts. The scope act's receipt is among them. What does its
   output hash establish about the NameError, and under whose Node
   ID do the acts stand attributed?
6. A name assigned inside a function is asked for outside it.
   State both refusals: the one Python raises, and the one the
   record raises when a name is asked for outside the scope that
   holds it.
