# Lesson 30: Neural Network Basics

This lesson stands in the StegLearn pay-as-you-go series. The reading and the practice on your own device are free. The workstation part stands behind the resource gate described on this page, under the series' boundary rule: as free as it can be up to the point where additional resources must be presented for the lesson. Its subject is neural network basics: tensors, layers, activations, loss, backpropagation, optimisers, and regularisation, in the roadmap's order. The networks here are built from the standard library alone, small enough that every number in them can be inspected, because a first network should be one the student can hold whole.

## What this lesson teaches

Tensors, layers, activations, loss, backpropagation, optimisers, and regularisation, the roadmap's list, built from nothing: a 2-4-1 network learns XOR from a stated seed, its backpropagation gradient is checked against finite differences, and a small network then fits the mango record and is graded against the line, honestly, as a training score.

## Part 1 (free): reading

### A network that learns what a line cannot

XOR is the classic separator of linear from non-linear: no line divides its four points correctly, and a network with one hidden layer of four sigmoid units can. Draw the weights from seed 3, train by gradient descent at rate 0.5 for 3000 epochs over the four cases, and the loss falls from 0.406353 to 0.002365; the outputs read [0.0355, 0.9481, 0.9535, 0.0578] against targets [0, 1, 1, 0]. Backpropagation is Lesson 20's chain rule applied layer by layer, and this lesson checks it the way Lesson 20 checked the gradient: the analytic gradient for one weight, -0.04734450, against the finite difference of the loss itself, -0.04734450, agreeing to the printed precision. The backward pass is the forward pass's own derivative, or the training is fiction; here it is receipted as the former. A tensor, at this size, is only an array with a shape; the word earns its keep when the shapes are checked the way the receipts check hashes.

| StegArchitecture form | Traditional-runtime counterpart |
| --- | --- |
| A network as a stated construction: shapes, seed, rate, and epochs in the receipt, its weights a derived artifact of the record | A model defined in a framework, its weights saved as a checkpoint |
| Backpropagation checked against the loss's own finite differences, the check receipted | A gradient check in a framework's test suite, the same discipline |
| A trained network's weights folded into the state like any other artifact, hashable and replayable | A checkpoint file in a model registry |
| What a hidden unit represents: the record holds the weights and the outputs and no entry that assigns a meaning to a unit (ABSENT_NAMED) | No counterpart: interpretability of hidden units is an open problem in a runtime too; the absence is named here |

### The pieces, in words

The same machinery then meets the mango record: a 1-3-1 network with tanh hidden units, seed 5, rate 0.05, 4000 epochs, fitting kilograms from standardized price. Its training MAE is 1.7741 against the line's 1.8964. The lesson states the grade's limit in the same breath: this is a training score from a model with more parameters than the line, on 18 rows, with no held-out grading, so it establishes that the machinery runs and fits, and nothing about July. Lesson 08 exists precisely to grade claims like this one, and the network has not been put to it.

The optimiser here is plain gradient descent, the whole batch's gradient each epoch. Its settings (rate, epochs, seed, shapes) are named in the receipts because they are part of the result: at another seed the XOR network's loss lands elsewhere, and a quoted final loss without its seed is the ensemble lesson's hidden term again. Regularisation, the roadmap's last item, is named and bounded honestly: no penalty term is fitted in this lesson; the small shapes and the stated epochs are the restraint used here, and a fitted penalty is named as a remainder rather than gestured at.

Activations are where the non-linearity lives: sigmoid in the XOR network, tanh in the regression network, each chosen and stated. Without them, stacked layers collapse to a single linear rule, which is Lesson 19's matrix product saying so: a composition of linear maps is linear, and XOR would remain unlearnable at any depth.

## Part 2 (free): practice on your own device

These five acts run on any machine you already hold, or with paper and a calculator for the small ones. Nothing additional is presented, so under the series' boundary rule they are free.

1. XOR's four cases: state why no single line separates the 1s from the 0s, in one or two sentences a sceptic would accept.

2. The sigmoid of 0 is 0.5 and of 2 is about 0.8808. Verify the second from the definition 1/(1+e^-x) and state the function's range.

3. The gradient check's two figures agree to the printed precision. State what each of the two figures is a computation of.

4. The network's training MAE beats the line's. State the three qualifications the lesson attaches to that sentence.

5. Count the XOR network's parameters: 4x2 weights and 4 biases in the first layer, 4 weights and 1 bias in the second. Total them and state why the count belongs in an honest report of the fit.

## The resource gate

Here the lesson changes kind. Everything above ran on a machine you already hold. The workstation part provisions a StegVM for your Node ID: an additional resource, presented for this lesson. Under the boundary rule, as free as it can be up to the point where additional resources must be presented for the lesson, the payment begins exactly here, at the act that provisions the workstation, and the stack it must cover stands on this face, derived, not stipulated.

Receipted actions: the workstation part receipts fourteen crossings at the receipt rung of 0.0005 (spin-up, twelve acts, teardown) and one full evaluation at 0.015, the evaluation that folds the lesson's chain and grades its state entire: 14 x 0.0005 + 1 x 0.015 = 0.0220, in USDT on the 4LPH4 rail, mirrored in USDC on the 8374 router.

Compute, measured, not priced from a table: on this host, spin-up with replay of the 14 receipts took between 0.152 and 0.161 seconds across three trials, and the full cycle (spin-up, the twelve acts, teardown) between 1.76 and 2.01 seconds (PHASE2__MEASUREMENTS.md, stegvm folder, this series). A production hosting measures the same quantities on its own substrate and derives its compute term from its reconciled payables pool, by the ledger's stated allocation rule.

Margin: MARGIN_TERM, a percentage of the derived stack, always collected, covering StegVerse LLC's payables. The percentage is the company's to state; it is not invented on this page. The price you are quoted at the gate is the derived stack with the margin term applied, and the derivation travels with the quote.

The $0.50 validation act stands separate and optional, as everywhere in this series: a graded determination of the lesson's assessment, receipted against your Node ID, feeding the series' badges. It is not part of the gate stack.

## Part 3 (behind the gate): the workstation

The workstation is a StegVM: an ephemeral instance provisioned for your Node ID when the gate's crossing settles. Every act inside it is receipted into a hash chain under your Node ID. The instance is stateless; the record is the state. Spin a new instance up and it replays your receipts to the last available receipt and materializes the same folded state; teardown destroys the instance and loses nothing, because nothing lived only in the instance. The twelve acts:

1. Write the cleaned set into the instance, byte for byte.
2. Name it: its SHA-256, which must read 7c677837e2f13a631ad82277ee7ff45de34a8d5abfa613e2c2b7ed39b15d28ba.
3. Write xor.py: the 2-4-1 network, seed 3, 3000 epochs, and the weights written to xor-weights.json.
4. Run it: loss 0.406353 to 0.002365; outputs [0.0355, 0.9481, 0.9535, 0.0578].
5. Write gradcheck.py: one weight's gradient, analytically and by finite differences.
6. Run it: -0.04734450 by both, agreement printed.
7. Write reg.py: the 1-3-1 network on the mango rows.
8. Run it: training MAE 1.7741 against the line's 1.8964, graded as a training score.
9. Write verify.py: the forward pass recomputed from the weights file by a separate implementation.
10. Run it: the outputs reproduced exactly, the loss recounted, agreement printed.
11. Write the lesson's card, networks-card.json, and run it.
12. Hash the state entire, weights included.

On completion the instance holds the two networks' scripts, the weights, the gradient check, the verification, and the card. Your chain stands at 14 receipts, and the folded state is the lab's manifest.

## What it proves, and what it does not prove

It proves that a network built from stated parts at a stated seed learns XOR as printed, that its backpropagation agrees with the loss's own finite differences, and that its forward pass recomputes from the receipted weights by separate code.

It does not prove the regression network generalises; its grade is a training score and the lesson says so. It does not fit a regularisation penalty, which stands as a named remainder.

## Assessment

1. Why can a line not learn XOR, and what does the hidden layer add, in the language of Lesson 19?

2. State the gradient check's two figures and what their agreement establishes.

3. The XOR network has how many parameters, and why is the count part of the result?

4. The regression network beats the line 1.7741 to 1.8964. Give the lesson grade of that claim, exactly.

5. In the workstation run, the weights are written to a file and the verification reads them back. Which acts, and what does that make the weights, in the record's terms?

6. Name this lesson's ABSENT_NAMED row. What would an entry that fills it have to be?
