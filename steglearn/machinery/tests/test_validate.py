#!/usr/bin/env python3
"""Exhibit-bundle tests for validate.py. Every artifact comes from the
lessons' own published exhibits; expected verdicts are known independently
of the validator (Node-verified at each lesson's build)."""
import copy
import hashlib
import json
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
import validate as V

H = {
    "e1": "f67eca4b06c3c8fa37b1ec5cb0b92e5aa3866baf9d4440ae652fb3041f5637ff",
    "e2": "fd6f1a37fcff5cbe3b999abc84bccd3970565f83ea6d9d6b65757f1c6dc3da49",
    "e3": "47eaffbcb21cb5147f783e6957d6e126cf65a6cb19fb417f41b02c61d1a9ccaf",
    "e4": "5499661c4ee4f8ac24296ae4865c9007fbd7fae1474fa3e8cd7509b2b7ff96a9",
    "anchor": "af9d26225bfa1282688a32de557236931b83da243bba22bc0252a67c09cb7f8f",
    "b3": "138ead05a54ffd9da1f576167fa3c8f1300a335bb16b182424aff936a807ae96",
    "b4": "a3f7151dcc154e492d8151905c355533e96a6e8e8b3fab56b042763184e2d4d829",
    "banchor": "26bb0961695e43c164c4c6470b33a39674871355ad7dc29b637c7740f95325ce",
    "r2": "5a3fa7bfe4949ebe9058c04dfbac680c901ec8a038432cf073b64825c8f85f05",
    "r3": "a7519327fb0545a3f52468dc6480433c60511890332e1e48740de6a501033582",
    "r4": "7f4108f4c32b5c3e6c01f927b272b0867141f16639e0efbea7184c0b6376ea29",
    "ranchor": "1ccaaa6a34402a1c777946c6db561ad8783caca62eee72e4be4d3c991866d568",
}

CHAIN_A = """anchor: {anchor}
1 | {e1} | The door was opened.
2 | {e2} | A box was placed on the table.
3 | {e3} | The box held three keys.
4 | {e4} | One key was taken out.
5 | {anchor} | The door was closed.""".format(**H)

RECORD_B3 = """anchor: {anchor}
1 | {e1} | The door was opened.
2 | {e2} | A box was placed on the table.
3 | {e4} | One key was taken out.
4 | {anchor} | The door was closed.""".format(**H)

COPY_B = """anchor: {banchor}
1 | {e1} | The door was opened.
2 | {e2} | A box was placed on the table.
3 | {b3} | The box held four keys.
4 | {b4} | One key was taken out.
5 | {banchor} | The door was closed.""".format(**H)

RECORD_R = """anchor: {ranchor}
1 | {e1} | The door was opened.
2 | {r2} | A box was placed on the table!
3 | {r3} | The box held three keys.
4 | {r4} | One key was taken out.
5 | {ranchor} | The door was closed.""".format(**H)

L5_MSG = "I received the box on Tuesday."
L5_TRUE = "BPfjyeoiLKDefolkBD2cU71JrCVTl2QrMmlLJLv5Lc9nTUHja9nBX6vlVNmj99pFLNH5kS0MIk89nOH3-Eni_Ts"
L5_CLAIMED = "BB38L4xh7-INoCANkAZOV_Vmuq-d_6x1IMcv6poiLVlNMWhbcjOOuSopsLf0ekTyyzYzQv6uvFJGiPCqdU2c1jE"
L5_SIG = "e524y6GgMMgXOCxBFjRs1FwU8vc0QlUU61xLs3_iCElp9Jmxc5XjmJJANHCyVz-XpAr2bJdWQ7vHMz73FxQX8g"

CROSSING = """crossing: the key handover
text: One key was handed over.
hash: 441b93cb548a283e5c5e542e561c441fe1859f2106e14f3cecaba0ae67900645
a_name: Ana
a_key: BCYu0JIutqkojLdghibJZXEyuVasxJ7Lskeg_hO0sK9a2jxmPGWZKW0au6JSDQCeeDxNJchWmWxc_P2Tnx_d35A
a_fingerprint: 6aea71d20d183c1fd18e77add9826c55422b49f8dd6cadc7150efc10438aff9a
a_signature: boIWERbIz6xSKqABgJKtUszVRYeN1q-xpjFDhszcIUNC6tE7Wby81Yb617T-uGLkGqiJm5yD7xiXKRbNVe04Yw
b_name: Ben
b_key: BMtCmpNvrd6GOJWfDvRQHPf6A8wK75BYN0qRXPmKh1KlM6_6EUSdVsSiEglKreXgLAIiqYr7GKC296XP-pwpoPU
b_fingerprint: a3b9232a0975fbd98e643eb62e4283f00db16a897b9e408bf480d29342c87372
b_signature: Zp5Du1xD8-FVNhtLaIXZUFp5WODpmrobshN-B3gNtlkFJdeKEAo3QcIIOy9_iowQYyLpU-alxYE1P_nK0ZuuxQ
w_name: Wes
w_key: BKtv47zg8x88k9wMAkojQyPahZn4t62QNfgvW0783FApyWhVmbxQ4QXwyEuWe3nf06qcKM7OdxCgiQm5BwBsufY
w_fingerprint: 3b4308ed67e2c6ba12e2465e3b3621b88b86ad8d708c441fad6725244c0b3ddc
w_signature: 1MXAyUlrQcECIPxIAoI0aElBFg4ybPFiyxssPKuxGAmQk4xrw7ptmXFupuMzaO2w7OWPnJnBq0eSN3kgtqqqbg"""

ANS = {"proves": "my words", "not_proves": "my words"}

# Record B's recomputed terminal, derived here from the recipe itself.
rep_b = V.replay_record(RECORD_B3)
assert rep_b["verdict"] == "MISMATCH" and rep_b["first_departure"] == 3, rep_b

# Lesson 8 derivations — expected values known from the lesson's build.
d1 = V.derive_disposition(RECORD_R, H["anchor"], "one")
d2 = V.derive_disposition(RECORD_R, H["anchor"], "two")
assert d1["disposition"] == "ALLOW" and d1["deciding"] == "no rule failed", d1
assert d2["disposition"] == "NON-ALLOW" and d2["deciding"] == "Rule 3", d2
# Independent seal recompute for receipt one.
lines1 = d1["receipt"].rsplit("\nseal: ", 1)
assert hashlib.sha256(lines1[0].encode()).hexdigest() == lines1[1], "seal recipe"

BUNDLE = {
    "steglearn_completion": 1,
    "lessons": {
        "1": {"text": "abc", "sha256": "ba7816bf8f01cfea414140de5dae2223b00361a396177a9cb410ff61f20015ad", "answers": ANS},
        "2": {"record": CHAIN_A, "answers": ANS},
        "3": {"record": RECORD_B3, "claimed_verdict": "MISMATCH",
              "claimed_terminal": rep_b["terminal"], "claimed_first_departure": 3, "answers": ANS},
        "4": {"record_a": CHAIN_A, "record_b": COPY_B, "claimed_first_divergence": 3, "answers": ANS},
        "5": {"message": L5_MSG, "public_key": L5_TRUE, "signature": L5_SIG, "answers": ANS},
        "6": {"record": CHAIN_A, "placed_anchor": H["anchor"], "answers": ANS},
        "7": {"receipt": CROSSING, "answers": ANS},
        "8": {"record": RECORD_R, "placed_anchor": H["anchor"],
              "receipt_one": d1["receipt"], "receipt_two": d2["receipt"], "answers": ANS},
    },
}

fails = []


def check(name, cond, extra=""):
    print(("PASS " if cond else "FAIL ") + name + (" — " + str(extra) if extra and not cond else ""))
    if not cond:
        fails.append(name)


res = V.validate_bundle(BUNDLE)
check("full exhibit bundle recomputes clean", res["overall"] == "ALL EIGHT LESSONS RECOMPUTED CLEAN", res["overall"])
for n in "12345678":
    check("lesson %s RECOMPUTED" % n, res["lessons"][n]["state"] == "RECOMPUTED", res["lessons"][n])
check("crossing outcome EXECUTED", V.check_crossing(CROSSING)["outcome"] == "EXECUTED")
check("L5 true key verifies", V.ecdsa_verify(L5_TRUE, L5_SIG, L5_MSG.encode()) is True)
check("L5 claimed key refused", V.ecdsa_verify(L5_CLAIMED, L5_SIG, L5_MSG.encode()) is False)


def neg(name, mutate, lesson):
    b = copy.deepcopy(BUNDLE)
    mutate(b)
    r = V.validate_bundle(b)
    check(name, r["lessons"][lesson]["state"] == "DEPARTS" and r["overall"] == "DEPARTS AT LESSON %s" % lesson,
          r["lessons"][lesson])


neg("neg L1 wrong hash", lambda b: b["lessons"]["1"].update(sha256="0" * 64), "1")
neg("neg L2 tampered text", lambda b: b["lessons"]["2"].update(record=CHAIN_A.replace("three keys", "four keys")), "2")
neg("neg L3 wrong terminal claim", lambda b: b["lessons"]["3"].update(claimed_terminal=H["anchor"]), "3")
neg("neg L4 wrong divergence claim", lambda b: b["lessons"]["4"].update(claimed_first_divergence=2), "4")
neg("neg L5 claimed key", lambda b: b["lessons"]["5"].update(public_key=L5_CLAIMED), "5")
neg("neg L6 wrong placed anchor", lambda b: b["lessons"]["6"].update(placed_anchor=H["banchor"]), "6")
neg("neg L7 changed text", lambda b: b["lessons"]["7"].update(receipt=CROSSING.replace("One key", "Two keys")), "7")
neg("neg L8 flipped disposition", lambda b: b["lessons"]["8"].update(
    receipt_two=b["lessons"]["8"]["receipt_two"].replace("NON-ALLOW", "ALLOW")), "8")

b = copy.deepcopy(BUNDLE)
del b["lessons"]["4"]["record_b"]
r = V.validate_bundle(b)
check("missing field is INCOMPLETE at 4", r["overall"] == "INCOMPLETE AT LESSON 4", r["overall"])

print("\n%d failures" % len(fails))
sys.exit(1 if fails else 0)
