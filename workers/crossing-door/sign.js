// sign.js — presenter-side signing for the step-3 rehearsal
// (DOOR__CONVERSION__07 build step 3). NEW code, and deliberately
// outside the verified cores: the door holds no signing key and
// neither does the converted surface. Signing belongs to the
// presenter — here, a locally generated payer key standing in
// for a counterparty wallet. The surface's verification
// (evaluate.js: digest recompute, signer recovery to the payer)
// is the judge of everything this module produces; a defect
// here surfaces as a refusal there, not as a silent pass.
//
// ECDSA over secp256k1 in pure form (BigInt), low-s normalized,
// v as 27/28 — the form evaluate.js's recoverSigner reads.

import { keccak256 } from "./keccak.js";
import { eip55 } from "./secp256k1.js";

const P = 0xFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFEFFFFFC2Fn;
const N = 0xFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFEBAAEDCE6AF48A03BBFD25E8CD0364141n;
const G = [
  0x79BE667EF9DCBBAC55A06295CE870B07029BFCDB2DCE28D959F2815B16F81798n,
  0x483ADA7726A3C4655DA4FBFC0E1108A8FD17B448A68554199C47D08FFB10D4B8n
];

function mod(a, m) {
  const r = a % m;
  return r >= 0n ? r : r + m;
}

function modInv(a, m) {
  let [old_r, r] = [mod(a, m), m];
  let [old_s, s] = [1n, 0n];
  while (r !== 0n) {
    const q = old_r / r;
    [old_r, r] = [r, old_r - q * r];
    [old_s, s] = [s, old_s - q * s];
  }
  return mod(old_s, m);
}

function modPow(base, exp, m) {
  let r = 1n;
  let b = mod(base, m);
  let e = exp;
  while (e > 0n) {
    if (e & 1n) r = (r * b) % m;
    b = (b * b) % m;
    e >>= 1n;
  }
  return r;
}

function ecAdd(p, q) {
  if (p === null) return q;
  if (q === null) return p;
  if (p[0] === q[0] && mod(p[1] + q[1], P) === 0n) return null;
  let m;
  if (p[0] === q[0] && p[1] === q[1]) {
    m = mod(3n * p[0] * p[0] * modInv(2n * p[1], P), P);
  } else {
    m = mod((q[1] - p[1]) * modInv(q[0] - p[0], P), P);
  }
  const x = mod(m * m - p[0] - q[0], P);
  return [x, mod(m * (p[0] - x) - p[1], P)];
}

function ecMul(k, p) {
  let r = null;
  let addend = p;
  let bits = k;
  while (bits > 0n) {
    if (bits & 1n) r = ecAdd(r, addend);
    addend = ecAdd(addend, addend);
    bits >>= 1n;
  }
  return r;
}

function bytesToBigInt(bytes) {
  let v = 0n;
  for (const b of bytes) v = (v << 8n) | BigInt(b);
  return v;
}

function bigIntTo32(v) {
  const out = new Uint8Array(32);
  for (let i = 31; i >= 0; i--) {
    out[i] = Number(v & 0xffn);
    v >>= 8n;
  }
  return out;
}

function hexOf(bytes) {
  return [...bytes].map(b => b.toString(16).padStart(2, "0")).join("");
}

// A fresh payer key from the runtime's randomness. The rehearsal
// generates one per run and discards it; it holds no funds and
// signs exactly one authorization.
export function generatePayerKey() {
  const raw = new Uint8Array(32);
  crypto.getRandomValues(raw);
  const d = mod(bytesToBigInt(raw) - 1n, N - 1n) + 1n;
  return { privateKey: d, privateKeyHex: "0x" + hexOf(bigIntTo32(d)) };
}

export function payerAddress(privateKey) {
  const q = ecMul(privateKey, G);
  const unc = new Uint8Array(64);
  unc.set(bigIntTo32(q[0]), 0);
  unc.set(bigIntTo32(q[1]), 32);
  const h = keccak256(unc);
  return eip55(hexOf(h.slice(12)));
}

// Sign a 32-byte digest; returns the 65-byte signature as 0x hex
// with v in {27, 28}, s in the low half — the x402 exact-scheme
// form the door's recovery reads.
export function signDigest(privateKey, digestBytes) {
  const z = bytesToBigInt(digestBytes);
  for (;;) {
    const raw = new Uint8Array(32);
    crypto.getRandomValues(raw);
    const k = mod(bytesToBigInt(raw) - 1n, N - 1n) + 1n;
    const point = ecMul(k, G);
    const r = mod(point[0], N);
    if (r === 0n) continue;
    let s = mod(modInv(k, N) * mod(z + r * privateKey, N), N);
    if (s === 0n) continue;
    let recid = Number(point[1] & 1n) | (point[0] >= N ? 2 : 0);
    if (s > N / 2n) {
      s = N - s;
      recid ^= 1;
    }
    const sig = new Uint8Array(65);
    sig.set(bigIntTo32(r), 0);
    sig.set(bigIntTo32(s), 32);
    sig[64] = 27 + recid;
    return "0x" + hexOf(sig);
  }
}
