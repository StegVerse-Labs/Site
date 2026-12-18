# Lesson 19: Linear Algebra

This lesson stands in the StegLearn pay-as-you-go series. The reading and the practice on your own device are free. The workstation part stands behind the resource gate described on this page, under the series' boundary rule: as free as it can be up to the point where additional resources must be presented for the lesson. Its subject is linear algebra: vectors, matrices, dot products, norms, and matrix multiplication, and its central act is one identity: the least squares of Lesson 07, solved whole as the normal equations over the cleaned mango set, SHA-256 7c677837e2f13a631ad82277ee7ff45de34a8d5abfa613e2c2b7ed39b15d28ba.

## What this lesson teaches

Vectors, matrices, dot products, and norms, and the normal equations: the same least squares of Lesson 07 solved as one matrix identity, plus the geometry that makes a record searchable, similarity as the cosine of an angle.

## Part 1 (free): reading

### The record as vectors, the fit as an identity

Read the cleaned set as vectors and the fit becomes geometry. The price vector and the kilograms vector have dot product 32780; their norms are 545.2981 and 60.8892; the cosine of the angle between them is 0.987266, which is the record saying, in one number, that the two quantities point in nearly the same direction. Stack a column of ones beside the prices and the design matrix X appears; the normal equations XTX b = XTy then carry the whole fit: XTX is [[18, 2310], [2310, 297350]] in exact terms, XTy is [254, 32780], the determinant is 16200, and solving gives slope 0.203704 and intercept -12.030864, Lesson 07's line, obtained without iterating anything. Least squares is a projection: the fitted values are the shadow the record casts onto the space the model's columns span.

| StegArchitecture form | Traditional-runtime counterpart |
| --- | --- |
| A record read as vectors, its crossings as components, similarity computed and receipted | Embeddings and vector search, the same cosine over learned vectors |
| A fit derived as one identity over the record, the identity named in the receipt | A solver call (lstsq, a normal-equation solve) returning coefficients |
| A norm as the length of a chain's state vector, a stated measure of its size | A vector norm in numerical code, the same definition |
| What an embedding dimension means: the record holds the coordinates and their similarities and no entry that says what a coordinate stands for (ABSENT_NAMED) | No counterpart: dimensions of a learned embedding are not interpretable in a runtime either; the absence is shared, and named here |

### The pieces, in words

Matrix multiplication is composition: applying one linear rule after another is a single matrix, the product. A row [1, 2] against the matrix [[3, 4], [5, 6]] gives [13, 16]: each entry of the result is a dot product, a row against a column. Nothing in the operation is mysterious, and that is the point of working it by hand once: the machinery that later lessons hide inside libraries is this, repeated.

Similarity is the dot product's second career. Give four words toy coordinates over three stated features and the cosines sort themselves: receipt to invoice 0.9836, receipt to anchor 0.8139, receipt to banana 0.3644, and the nearest neighbour of receipt is invoice. Real embeddings are this construction at scale, coordinates assigned by a training process instead of by hand. The geometry is identical; what changes is who chose the coordinates, and whether that choice is receipted.

A norm measures length, and the choice of norm is a choice of what counts as far. The Euclidean norm of the price vector is 545.2981. In Lesson 28 the same construction, distance from a centre in standard units, becomes an anomaly score. Linear algebra is the series' shared workshop: vectors here are records, there are transactions, and the operations do not change.

## Part 2 (free): practice on your own device

These five acts run on any machine you already hold, or with paper and a calculator. Nothing additional is presented, so under the series' boundary rule they are free.

1. Take the first three days only: prices [120, 120, 120] and kilograms [12.5, 14, 11.5]. Compute their dot product by hand and state what a dot product adds up.

2. Compute the norm of the kilograms triple from act 1, and state in what unit the answer stands.

3. Multiply the row [1, 2] by the matrix [[3, 4], [5, 6]] and check against the reading: [13, 16].

4. Two vectors [1, 0] and [0, 1] have cosine 0; [1, 1] and [2, 2] have cosine 1. Compute both from the definition and state what each says geometrically.

5. The full record's cosine is 0.987266. State what a cosine of exactly 1 between price and kilograms would have meant for the stall's record.

## The resource gate

Here the lesson changes kind. Everything above ran on a machine you already hold. The workstation part provisions a StegVM for your Node ID: an additional resource, presented for this lesson. Under the boundary rule, as free as it can be up to the point where additional resources must be presented for the lesson, the payment begins exactly here, at the act that provisions the workstation, and the stack it must cover stands on this face, derived, not stipulated.

Receipted actions: the workstation part receipts fourteen crossings at the receipt rung of 0.0005 (spin-up, twelve acts, teardown) and one full evaluation at 0.015, the evaluation that folds the lesson's chain and grades its state entire: 14 x 0.0005 + 1 x 0.015 = 0.0220, in USDT on the 4LPH4 rail, mirrored in USDC on the 8374 router.

Compute, measured, not priced from a table: on this host, spin-up with replay of the 14 receipts took between 0.484 and 0.602 seconds across three trials, and the full cycle (spin-up, the twelve acts, teardown) between 1.30 and 1.73 seconds (PHASE2__MEASUREMENTS.md, stegvm folder, this series). A production hosting measures the same quantities on its own substrate and derives its compute term from its reconciled payables pool, by the ledger's stated allocation rule.

Margin: MARGIN_TERM, a percentage of the derived stack, always collected, covering StegVerse LLC's payables. The percentage is the company's to state; it is not invented on this page. The price you are quoted at the gate is the derived stack with the margin term applied, and the derivation travels with the quote.

The $0.50 validation act stands separate and optional, as everywhere in this series: a graded determination of the lesson's assessment, receipted against your Node ID, feeding the series' badges. It is not part of the gate stack.

## Part 3 (behind the gate): the workstation

The workstation is a StegVM: an ephemeral instance provisioned for your Node ID when the gate's crossing settles. Every act inside it is receipted into a hash chain under your Node ID. The instance is stateless; the record is the state. Spin a new instance up and it replays your receipts to the last available receipt and materializes the same folded state; teardown destroys the instance and loses nothing, because nothing lived only in the instance. The twelve acts:

1. Write the cleaned set into the instance, byte for byte.
2. Name it: its SHA-256, which must read 7c677837e2f13a631ad82277ee7ff45de34a8d5abfa613e2c2b7ed39b15d28ba.
3. Write vectors.py: dot product, norms, and the cosine over the record.
4. Run it: dot 32780, cosine 0.987266.
5. Write normal.py: the design matrix, XTX and XTy, and the solve.
6. Run it: determinant 16200, slope 0.203704, intercept -12.030864, Lesson 07's line from one identity.
7. Write embed.py: the toy coordinates, their cosines, and the nearest neighbour.
8. Run it: receipt nearest invoice at 0.9836.
9. Write verify.py: the solve recomputed in exact fractions.
10. Run it: exact slope 11/54, exact dot 32780, agreement printed.
11. Write the lesson's card, linalg-card.json, and run it.
12. Hash the state entire.

On completion the instance holds the three scripts, the verification, and the card. Your chain stands at 14 receipts, and the folded state is the lab's manifest.

## What it proves, and what it does not prove

It proves that the normal equations over the hash-bound record reproduce Lesson 07's fit exactly, and that the record's cosine similarity is a computable, receipted quantity, not a metaphor.

It does not prove that a high cosine means two things are alike in any sense beyond the coordinates chosen; the toy embeddings' features were stated by hand, and a learned embedding's were not chosen by you at all.

## Assessment

1. What is a dot product, computed on what, in the record's case?

2. The determinant of XTX is 16200. What would a determinant of zero have meant for the fit?

3. State the cosine between the price and kilograms vectors and what its nearness to 1 does and does not say.

4. In embed.py, who chose the coordinates, and how does that differ from a trained embedding?

5. Which acts in the workstation part receipt the claim that the normal equations and Lesson 07 agree, and whose Node ID do those receipts stand under?

6. Name the ABSENT_NAMED row of this lesson's table and what a receipt would have to hold for the row to gain a counterpart.
