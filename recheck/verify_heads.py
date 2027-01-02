#!/usr/bin/env python3
"""Check the signed v3 checkpoint, its history and the related 19 possession proofs.

Run from the repository root with Python 3.9+ and OpenSSL 3.5+ supporting
Ed25519 and SLH-DSA-SHA2-128s. Online mode also uses curl.
  python3 recheck/verify_heads.py
  python3 recheck/verify_heads.py --from-files recheck
Offline mode reads the published directory layout, including data/manifest.json
and its parts. Alternatively supply the two live exports as ac.json and dcac.json
at the top level alongside heads/, pq/, specimens/ and the wave D manifest.

Exit 0 confirms this specific signed checkpoint and proof set. It does not
authenticate later rows, a wallet operation, private-key custody or a clock.
Exit 1 means invalid or incomplete evidence. There is no unsigned fallback.
The public Ed25519 key and wave D manifest below are explicit trust pins for
this release. Establish their provenance separately before relying on this tool.
"""
import argparse
import concurrent.futures
import hashlib
import json
from pathlib import Path
import re
import subprocess
import sys
import tempfile

SITE = "https://stegverse.org/recheck/"
LIVE = {"ac.json": "https://ac.stegverse.org/anchor/chain",
        "dcac.json": "https://dcac.stegverse.org/dcac/chain"}
ED_KEY = "ABDKYPo2susUuMfLPM5AqESyFmKvDRoUgDtJZu3jz1JS"
WAVE_D = "54f91bb0234d347616ca8baf7b954e8fa14062719def27345bc64a39a712d17b"
BAD_V2 = "fae2d3bc04042aa598f259168826fd0f2304764c4f57b2b577156bf8a5408356"
SCHEME = "SLH-DSA-SHA2-128s (FIPS 205)"
V1 = ("8374", "ethereum", "polygon", "arbitrum", "bsc", "solana", "4lph4")
V2 = ("ethereum-v2", "polygon-v2", "arbitrum-v2", "bsc-v2")
HEADS = (("heads/attestation.json", 329, None, 328, 33),
         ("heads/attestation-v2.json", 346, 50, 345, 49),
         ("heads/attestation-v3.json", 350, 53, 349, 52))
PROOFS = "pq/proof-of-possession.json"
SUPPLEMENT = "pq/proof-of-possession-v2.json"
MANIFEST = "cure3-wave-d-manifest.json"
SPECIMENS = (("wave3", 330, 34), ("v3", 343, 47), ("v4", 349, 52))
FILES = ([PROOFS, SUPPLEMENT, MANIFEST] + [x[0] for x in HEADS]
         + [f"pq/{n}.json" for n in V1 + V2]
         + [f"specimens/{n}-manifest.json" for n, _, _ in SPECIMENS])


def check(test, label):
    if not test:
        raise ValueError(label)


def unique(pairs):
    obj = dict(pairs)
    check(len(pairs) == len(obj), "duplicate JSON key")
    return obj


def invalid_number(token):
    raise ValueError("nonfinite number " + token)


def parse(raw):
    return json.loads(raw.decode("utf-8"), object_pairs_hook=unique,
                      parse_constant=invalid_number)


def canon(obj):
    return json.dumps(obj, ensure_ascii=True, sort_keys=True,
                      separators=(",", ":"), allow_nan=False).encode("utf-8")


def digest(raw):
    return hashlib.sha256(raw).hexdigest()


def hexbytes(s, size):
    check(isinstance(s, str) and len(s) == 2 * size and re.fullmatch("[0-9a-f]+", s),
          f"expected {size} bytes in lowercase hex")
    return bytes.fromhex(s)


def base58(s, size):
    check(isinstance(s, str) and 0 < len(s) <= 2 * size, "base58 size")
    n = 0
    for c in s:
        n = 58 * n + "123456789ABCDEFGHJKLMNPQRSTUVWXYZabcdefghijkmnopqrstuvwxyz".index(c)
    b = bytes(len(s) - len(s.lstrip("1"))) + n.to_bytes((n.bit_length()+7)//8, "big")
    check(len(b) == size, "base58 decoded length")
    return b


def verify_signature(key, msg, sig, suite, label):
    # SubjectPublicKeyInfo with absent parameters and a 32-byte public key.
    prefix = {"ed": "302a300506032b6570032100", "slh": "3030300b0609608648016503040314032100"}
    with tempfile.TemporaryDirectory() as tmp:
        path = Path(tmp)
        (path / "key").write_bytes(bytes.fromhex(prefix[suite]) + key)
        (path / "sig").write_bytes(sig)
        for message, valid in ((msg, True), (msg + b" ", False)):
            (path / "msg").write_bytes(message)
            result = subprocess.run(
                ["openssl", "pkeyutl", "-verify", "-rawin", "-pubin",
                 "-keyform", "DER", "-inkey", str(path / "key"),
                 "-sigfile", str(path / "sig"), "-in", str(path / "msg")],
                capture_output=True, timeout=20)
            check(result.returncode == (0 if valid else 1),
                  label + (" failed verification or unsupported OpenSSL"
                           if valid else " changed-message control failed"))


def replay(raw, name):
    obj = parse(raw)
    rows = obj["entries"] if isinstance(obj, dict) else obj
    check(isinstance(rows, list) and rows, name + " missing entries")
    prev = "GENESIS"
    for seq, row in enumerate(rows, 1):
        calculated = digest(canon({"seq": seq, "prev": prev, "payload": row["payload"]}))
        check(set(row) == {"seq", "prev", "payload", "hash"} and isinstance(row["payload"], dict),
              f"{name} entry shape {seq}")
        check(type(row["seq"]) is int and row["seq"] == seq and row["prev"] == prev
              and row["hash"] == calculated, f"{name} sequence {seq}")
        prev = calculated
    if isinstance(obj, dict):
        check(obj["replay"]["terminal_anchor"] == prev and obj["replay"]["entries"] == len(rows),
              name + " declared head or count")
    return rows


def local_exports(root):
    directory = root / "data"
    if not (directory / "manifest.json").exists():
        return {f: (root / f).read_bytes() for f in LIVE}
    chains = parse((directory / "manifest.json").read_bytes())["chains"]
    check(len(chains) == 2, "static chain inventory")
    exports = {}
    for name, info in zip(LIVE, chains):
        rows = []
        for part in info["parts"]:
            check(re.fullmatch(r"(ac-part-[0-9]+|dcac-entries)\.json", part), "part path")
            rows.extend(parse((directory / part).read_bytes()))
        check(len(rows) == info["entries"] and rows[-1]["hash"] == info["head"],
              "static manifest mismatch " + name)
        exports[name] = canon(rows)
    return exports


def load(root):
    if root is not None:
        return {**local_exports(root), **{f: (root / f).read_bytes() for f in FILES}}

    def fetch(name):
        url = LIVE.get(name, SITE + name)
        result = subprocess.run(
            ["curl", "-q", "-fsSL", "--proto", "=https", "--max-time", "45",
             "--retry", "2", url], capture_output=True, timeout=150)
        check(result.returncode == 0, "could not retrieve " + url)
        return name, result.stdout

    with concurrent.futures.ThreadPoolExecutor(6) as pool:
        return dict(pool.map(fetch, list(LIVE) + FILES))


def verify(files):
    ac = replay(files["ac.json"], "AC")
    dc = replay(files["dcac.json"], "DCAC")
    check(len(ac) >= 357 and len(dc) >= 60, "snapshot predates the proof supplement")

    def anchored(name, i, j, segment=False):
        h = digest(files[name])
        for entries, seq in ((ac, i), (dc, j)):
            if seq is not None:
                p = entries[seq-1]["payload"]
                check(p["digest"] == h, name + " anchor mismatch")
                if segment:
                    check(p["segment"]["manifest_sha256"] == h, name + " manifest mismatch")
        return parse(files[name])

    first = anchored(PROOFS, 338, 42)
    wave = anchored(MANIFEST, 357, 60, True)
    check(digest(files[MANIFEST]) == WAVE_D, "unexpected wave D manifest")
    item, = [x for x in wave["items"] if x["id"] == "R3-04"]
    detail = f"proof-of-possession-v2.json: 19 signatures, {len(files[SUPPLEMENT]):,} bytes, SHA-256 "
    check(item["result"].startswith(detail + digest(files[SUPPLEMENT]) + "."),
          "supplement digest not bound by R3-04")
    second = parse(files[SUPPLEMENT])
    proofs = second["signatures"]
    check(first["schema"] == "stegverse.pq-proof-of-possession/v1"
          and second["schema"] == "stegverse.pq-proof-of-possession/v2", "proof schema")
    check(len(proofs) == 19 and canon(proofs[:18]) == canon(first["signatures"]),
          "proof inventory changed")
    check(all(first[k] == second[k] for k in ("date", "rule", "anchor_head", "dcac_head")),
          "supplement header mismatch")
    keys = {}
    for number, proof in enumerate(proofs, 1):
        name = proof["specimen"]
        key = hexbytes(proof["successor_pubkey_hex"], 32)
        st = proof["statement"]
        body = canon(st)
        cut = (336, 40) if number <= 18 else (351, 54)
        header = first if number <= 18 else second["supplement"]
        check(name not in keys and digest(key) == proof["successor_pubkey_sha256"]
              == st["successor_pubkey_sha256"] and st["specimen"] == name
              and st["act"] == "PQ successor proof of possession"
              and st["rule"] == first["rule"] and st["date"] == header["date"]
              and st["anchor_head"] == header["anchor_head"] == ac[cut[0]-1]["hash"]
              and st["dcac_head"] == header["dcac_head"] == dc[cut[1]-1]["hash"]
              and body == proof["statement_canonical_utf8"].encode(), "proof binding " + name)
        verify_signature(key, body, hexbytes(proof["signature_hex"], 7856), "slh", name)
        keys[name] = (digest(key), str(proof["deposit_seq"]))
    check(len({value[0] for value in keys.values()}) == 19, "repeated successor key")

    expected = set()
    for name in V1 + V2:
        path = f"pq/{name}.json"
        h = digest(files[path])
        if name in V1:
            n = V1.index(name)
            check(h == dc[21+n]["payload"]["digest"]
                  and "sha256:" + h in ac[315+n]["payload"]["segment"]["purpose"],
                  path + " binding")
        else:
            n = V2.index(name)
            # AC 325 is the separate manifest correction for the AC 324 close.
            corrected = (ac[324]["payload"]["digest"] if n == 0 else
                         ac[324+n]["payload"]["segment"]["manifest_sha256"])
            check(h == corrected == dc[29+n]["payload"]["segment"]["manifest_sha256"],
                  path + " binding")
        roles = parse(files[path])["keys"]
        check(len(roles) == 2 and len({r["successor_skap_specimen"] for r in roles}) == 2,
              path + " role inventory")
        for role in roles:
            identity = role["successor_skap_specimen"]
            check(keys[identity] == (role["successor_pubkey_sha256"], str(role["skap_deposit_seq"]))
                  and role["successor_scheme"] == SCHEME and
                  digest(hexbytes(role["successor_pubkey_hex"], 32)) == keys[identity][0],
                  "rail commitment " + identity)
            expected.add(identity)
    check(len(expected) == 16, "rail key inventory")
    for version, i, j in SPECIMENS:
        info = anchored(f"specimens/{version}-manifest.json", i, j, True)["successor"]
        identity = info["specimen"]
        check(keys[identity][0] == info["commitment_sha256"], "specimen " + version)
        if version != "wave3":
            check(identity == proofs[-1]["specimen"] == second["supplement"]["specimen"],
                  "supplemental specimen binding")
        expected.add(identity)

    previous = None
    results = []
    for number, (path, i, j, sa, sd) in enumerate(HEADS, 1):
        item = anchored(path, i, j)
        st = item["statement"]
        check(st["schema"] == "stegverse.head-attestation/v1"
              and type(st.get("attestation", 1)) is int and st.get("attestation", 1) == number
              and canon(st.get("previous")) == canon(previous), path + " predecessor")
        key = st["attestation_key"]
        check(key["public_key"] == ED_KEY and key["scheme"] == "Ed25519"
              and key["specimen"] == "HEAD-ATTESTATION-01", path + " signer")
        verify_signature(base58(ED_KEY, 32), canon(st), base58(item["signature"], 64), "ed", path)
        for category, rows, seq in (("anchor_chain", ac, sa), ("dcac", dc, sd)):
            signed = st["heads"][category]
            check(type(signed["entries"]) is int and signed["entries"] == seq
                  and signed["head"] == rows[seq-1]["hash"], path + " " + category)
        successor = st["successor"]
        identity = "PQ-SUCCESSOR-HEAD-ATTESTATION-01"
        check(successor["specimen"] == identity and successor["scheme"] == SCHEME
              and str(successor["skap_deposit_seq"]) == keys[identity][1], path + " successor role")
        expected.add(identity)
        signed_value = successor["pubkey_sha256"]
        if number == 2:
            # Record the known historical failure. Never accept it as a usable successor.
            check(digest(files[path]) == BAD_V2 and len(signed_value) == 63, "unexpected v2 file")
            binding = "INVALID_SUPERSEDED"
        else:
            check(hexbytes(signed_value, 32).hex() == keys[identity][0], path + " successor digest")
            binding = "MATCH"
        previous = dict(attestation=number, anchor_chain_seq=i, dcac_twin=j,
                        file_sha256=digest(files[path]))
        results.append(dict(previous, signed_ac=sa, signed_dcac=sd, ed25519="VALID",
                            successor_binding=binding, signed_successor=signed_value))
    check(expected == set(keys), "unaccounted proof role")
    return dict(verdict="VERIFIED_V3_PREFIX_AND_19_POSSESSION_PROOFS",
                ac=dict(entries=len(ac), head=ac[-1]["hash"], beyond_v3=len(ac)-349),
                dcac=dict(entries=len(dc), head=dc[-1]["hash"], beyond_v3=len(dc)-52),
                attestations=results, slh_dsa_possession_proofs=len(keys),
                altered_message_controls_rejected=len(keys)+len(results),
                supplement_sha256=digest(files[SUPPLEMENT]),
                scope=("Ed25519 signs AC 349 and DCAC 52. Possession proofs do not sign "
                       "the checkpoint or authorize spending."))


def verify_designations(files, root):
    """Verify both generations' SLH signatures on each original confirmation."""
    ac, dc = (replay(files[k], k) for k in LIVE)
    result = []
    for i, item in enumerate(V2):
        rail = item.removesuffix("-v2")
        rows = parse((root / (rail + ".json")).read_bytes())["entries"]
        h = "GENESIS"
        for j, e in enumerate(rows, 1):
            head = digest(json.dumps({"seq": j, "prev": h, "content": e["content"]},
                                     ensure_ascii=False, sort_keys=True,
                                     separators=(",", ":")).encode())
            check(type(e["seq"]) is int and e["seq"] == j and e["prev"] == h
                  and e["hash"] == head, f"{rail} ledger {j}")
            h = head
        check(rows[9]["hash"] == ac[351+i]["payload"]["digest"]
              == dc[54+i]["payload"]["digest"], rail + " tenth row")
        genesis, des, incoming, outgoing = (rows[n]["content"] for n in (0, 4, 5, 9))
        st = incoming["statement"]
        msg = canon(st)
        check(incoming["kind"] == "KEY_DESIGNATION_CONFIRM"
              and outgoing["kind"] == "KEY_DESIGNATION_SUCCESSOR_CONFIRM"
              and incoming["rail"] == outgoing["rail"] == st["rail"] == rail
              and st["act"] == "KEY_DESIGNATION_CONFIRMATION"
              and st["rule"] == "PQ MIGRATION RULE 02"
              and st["designation_entry_hash"] == rows[4]["hash"]
              and incoming["statement_canonical_utf8"].encode() == msg
              and outgoing["confirm_entry_hash"] == rows[5]["hash"]
              and outgoing["statement_sha256"] == digest(msg), rail + " statement")
        for role in ("payer", "receptor"):
            check(st["superseded_"+role] == genesis[role] == des["supersedes_"+role]
                  and st["designated_"+role] == des[role], rail + " " + role)
            for name, source, prefix, owner in ((item, incoming, "", des),
                                                 (rail, outgoing, "outgoing_", genesis)):
                roles = parse(files[f"pq/{name}.json"])["keys"]
                key, = [r for r in roles if r["key_id"].endswith("-" + role)]
                pk = hexbytes(key["successor_pubkey_hex"], 32)
                signature = source["signatures"][prefix+role+"_successor_slhdsa"]
                check(key["legacy"] == owner[role] and
                      signature["pubkey_sha256"] == digest(pk) == key["successor_pubkey_sha256"],
                      name + " role key")
                verify_signature(pk, msg, hexbytes(signature["signature_hex"], 7856), "slh",
                                 name + " " + role)
        result.append(dict(rail=rail, statement_sha256=digest(msg), ac=352+i, dcac=55+i,
                           designated_signatures=2, outgoing_signatures=2))
    return dict(confirmations=result, verified=16, altered_message_controls_rejected=16,
                scope="PQ designation signatures only. No ECDSA, custody or spend-policy inference.")


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--from-files", type=Path, help="Offline recheck directory")
    parser.add_argument("--rail-designations", action="store_true",
                        help="Also verify both generations of PQ rail signatures in a saved capture")
    args = parser.parse_args()
    try:
        files = load(args.from_files)
        report = verify(files)
        if args.rail_designations:
            check(args.from_files is not None, "rail designations require --from-files DIR")
            report["designations"] = verify_designations(files, args.from_files)
        print(json.dumps(report, indent=2))
        return 0
    except (KeyError, ValueError, TypeError, IndexError, AttributeError, OSError,
            RecursionError, subprocess.SubprocessError) as error:
        print(json.dumps({"verdict": "NOT_VERIFIED", "error": str(error)}))
        return 1


if __name__ == "__main__":
    sys.exit(main())
