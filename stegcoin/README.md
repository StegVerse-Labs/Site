# StegCoin browser demonstration

Open `index.html` using HTTPS or localhost. The page runs a local example with five coin entries and two linked action receipts. It uses no wallet, payment service or live writer. All amounts are simulated.

The historical record at [DCAC 14](https://dcac.stegverse.org/dcac/chain) has different genesis and terminal digests. The [original page](https://github.com/StegVerse-Labs/Site/blob/7804c8217ec0bf2ddbc8c0a705d0f54c43d67521/stegcoin/index.html) produced the same example data as this version. Its HTML digest names the page source. The label at DCAC 14 gives only a prefix of the historical record file digest.

[demo-comparison.json](demo-comparison.json) contains the example data and records the distinction. It is a public clarification. It carries no authority to amend the ledger. The original specimen remains unverified until the source record and full file digest can be checked.

Run `node stegcoin/test-demo.cjs` from the repository root with Node.js 18 or later. The test executes the page handlers, independently rehashes all seven rows, checks both directions of the receipt links, exercises repeated taps and 11 negative cases, and verifies that the historical hashes remain distinct. In the repository it also checks the DCAC prefix through entry 14 against the recheck snapshot. A standalone copy reports when it uses only packaged constants.
