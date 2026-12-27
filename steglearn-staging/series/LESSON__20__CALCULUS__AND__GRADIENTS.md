# Lesson 20: Calculus and Gradients

This lesson stands in the StegLearn pay-as-you-go series. The reading and the practice on your own device are free. The workstation part stands behind the resource gate described on this page, under the series' boundary rule: as free as it can be up to the point where additional resources must be presented for the lesson. Its subject is calculus: derivatives, partial derivatives, the chain rule, and gradients. Its central act takes the mango loss of Lessons 07 and 18 and descends it, step by receipted step, to the same line the closed form gives. Data: the cleaned set, SHA-256 7c677837e2f13a631ad82277ee7ff45de34a8d5abfa613e2c2b7ed39b15d28ba.

## What this lesson teaches

Derivatives, partial derivatives, the chain rule, and gradients, ending in the series' central identity performed two ways: gradient descent, stepping downhill on the mango loss, arrives at exactly the closed-form line, and the agreement is receipted.

## Part 1 (free): reading

### Change, measured at a point

A derivative is a limit of difference quotients. For x squared at x = 3 the quotients at step sizes 0.1, 0.01, 0.001, 0.0001 read 6.1, 6.01, 6.001, 6.0001: the sequence walks to 6, and the rule (the derivative of x squared is 2x) names where it lands. A partial derivative is the same limit with all other variables held still. The mango loss, mean squared error as a function of slope and intercept, has at the point (0.2, -12.0) the value 4.972222 and the gradient [-114.4444, -0.8889]: the direction of steepest increase, whose negative is the direction descent takes. The analytic gradient and the finite-difference gradient agree to the printed precision, which is the chain rule checked against arithmetic: the chain rule is what lets a derivative be composed through layers, and Lesson 30's backpropagation is this same rule, receipted.

| StegArchitecture form | Traditional-runtime counterpart |
| --- | --- |
| A gradient computed at a crossing and receipted with the point it was computed at | Autograd: a framework differentiates the computation graph at runtime |
| Descent as a sequence of receipted steps, each step's loss standing in the record | An optimizer loop, its iterates held in process memory and usually lost |
| Agreement between two independent paths to one quantity, named as the receipt | A unit test comparing analytic and numerical gradients, the same discipline |
| The loss surface of the world beyond the record: the record's loss is computable at every point, and no entry in it describes the terrain the model will meet next month (ABSENT_NAMED) | No counterpart: a runtime differentiates the loss it is given; the world's surface is not in its graph either |

### The pieces, in words

Gradient descent is the derivative put to work: from a starting point, step against the gradient, scaled by a learning rate, and repeat. On the standardized mango problem (price standardized, as Lesson 18 prepared), 3000 steps at rate 0.1 from (0, 0) arrive at slope 0.203704 and intercept -12.030864, with MSE 4.774005: the closed form's own figures, to six decimal places of slope agreement. Two morals stand in that result. Descent is not magic; it is a walk whose destination, here, an identity already knew. And the walk only behaves because the axes were scaled first: on raw prices the same walk crawls, which is why standardization is a working tool and not a cosmetic one.

A bowl makes the geometry plain: f(x, y) = (x - 2)^2 + 3(y + 1)^2 has its minimum at (2, -1), and descent at rate 0.1 stands there after 200 steps with f at 0.00000000. The second term's coefficient 3 is the bowl's steepness in y, and it is why one learning rate serves two axes unevenly. Every optimizer setting in later lessons is this picture, with more axes.

The chain rule deserves its sentence plainly: the derivative of a composition is the product of the derivatives, each evaluated at its own point. Fitting by descent is a composition (features into a score, a score into a loss), so the gradient of the loss with respect to a weight is a product of local derivatives. Lesson 30 checks exactly this, numerically, inside a network.

## Part 2 (free): practice on your own device

These five acts run on any machine you already hold, or with paper and a calculator. Nothing additional is presented, so under the series' boundary rule they are free.

1. Difference quotients: for x squared at x = 3, compute the quotient at step 0.1 by hand: ((3.1)^2 - 9) / 0.1. You should get 6.1. State what the sequence of quotients is walking toward.

2. Differentiate by rule: the derivative of x cubed is 3x^2. Evaluate at x = 2 and check with a difference quotient at step 0.001.

3. One descent step by hand: the bowl f(x, y) = (x - 2)^2 + 3(y + 1)^2 at (0, 0) has gradient (-4, 6). Take a step at rate 0.1 and state the new point and its f value.

4. Read the mango gradient: at (0.2, -12.0) it is [-114.4444, -0.8889]. Which component is nearly zero, and what does that say about the intercept's position at that point?

5. State the chain rule in one sentence, and name the composition inside the mango fit that it differentiates.

## The resource gate

Here the lesson changes kind. Everything above ran on a machine you already hold. The workstation part provisions a StegVM for your Node ID: an additional resource, presented for this lesson. Under the boundary rule, as free as it can be up to the point where additional resources must be presented for the lesson, the payment begins exactly here, at the act that provisions the workstation, and the stack it must cover stands on this face, derived, not stipulated.

Receipted actions: the workstation part receipts fourteen crossings at the receipt rung of 0.0005 (spin-up, twelve acts, teardown) and one full evaluation at 0.015, the evaluation that folds the lesson's chain and grades its state entire: 14 x 0.0005 + 1 x 0.015 = 0.0220, in USDT on the 4LPH4 rail, mirrored in USDC on the 8374 router.

Compute, measured, not priced from a table: on this host, spin-up with replay of the 14 receipts took between 0.147 and 0.166 seconds across three trials, and the full cycle (spin-up, the twelve acts, teardown) between 1.58 and 2.33 seconds (PHASE2__MEASUREMENTS.md, stegvm folder, this series). A production hosting measures the same quantities on its own substrate and derives its compute term from its reconciled payables pool, by the ledger's stated allocation rule.

Margin: MARGIN_TERM, a percentage of the derived stack, always collected, covering StegVerse LLC's payables. The percentage is the company's to state; it is not invented on this page. The price you are quoted at the gate is the derived stack with the margin term applied, and the derivation travels with the quote.

The $0.50 validation act stands separate and optional, as everywhere in this series: a graded determination of the lesson's assessment, receipted against your Node ID, feeding the series' badges. It is not part of the gate stack.

## Part 3 (behind the gate): the workstation

The workstation is a StegVM: an ephemeral instance provisioned for your Node ID when the gate's crossing settles. Every act inside it is receipted into a hash chain under your Node ID. The instance is stateless; the record is the state. Spin a new instance up and it replays your receipts to the last available receipt and materializes the same folded state; teardown destroys the instance and loses nothing, because nothing lived only in the instance. The twelve acts:

1. Write the cleaned set into the instance, byte for byte.
2. Name it: its SHA-256, which must read 7c677837e2f13a631ad82277ee7ff45de34a8d5abfa613e2c2b7ed39b15d28ba.
3. Write deriv.py: difference quotients walking to the rule, and the mango loss's gradient two ways.
4. Run it: quotients 6.1, 6.01, 6.001, 6.0001; analytic and finite-difference gradients agreeing at [-114.4444, -0.8889].
5. Write gd.py: 3000 descent steps on the standardized problem.
6. Run it: slope 0.203704, intercept -12.030864, MSE 4.774005, the closed form's figures.
7. Write bowl.py: descent on the two-axis bowl.
8. Run it: standing at (2.000000, -1.000000) after 200 steps.
9. Write verify.py: the closed form in exact fractions beside the descent's endpoint.
10. Run it: exact slope 11/54, agreement printed.
11. Write the lesson's card, calculus-card.json, and run it.
12. Hash the state entire.

On completion the instance holds the three scripts, the verification, and the card. Your chain stands at 14 receipts, and the folded state is the lab's manifest.

## What it proves, and what it does not prove

It proves that descent, run at stated settings on the hash-bound record, arrives at the closed-form fit, and that the gradient it followed agrees with finite differences of the loss itself: the calculus is checked, not asserted.

It does not prove that descent always finds the bottom; this loss is a bowl with one minimum, and Lesson 30's surfaces are not. It does not prove the learning rate was well chosen for any other problem.

## Assessment

1. What is a derivative the limit of, and what did the quotients at x = 3 walk to?

2. State the mango loss's gradient at (0.2, -12.0) and what its negative is, geometrically.

3. Descent reached the closed form only after standardization. What goes wrong on raw axes, in the bowl's terms?

4. The chain rule is stated in the reading. Name the two local derivatives whose product gives the mango gradient's slope component.

5. In the workstation run, two acts receipt the same slope by two different methods. Which acts, and why is their agreement worth more than either figure alone?

6. Which row of the counterpart table is ABSENT_NAMED, and what would a record have to contain for that row to be filled?
