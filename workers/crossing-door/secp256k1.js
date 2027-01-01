// secp256k1.js — ECDSA signer recovery over secp256k1 in pure
// form (BigInt), the door's _ec_recover_address and the
// endpoint's _recover_signer form: a 65-byte r||s||v signature,
// v as 27/28 or 0/1, recovering the signer's EIP-55 address.

import { keccak256 } from "./keccak.js";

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
  // Extended Euclid; m is prime in both uses (P and N).
  let [old_r, r] = [mod(a, m), m];
  let [old_s, s] = [1n, 0n];
  while (r !== 0n) {
    const q = old_r / r;
    [old_r, r] = [r, old_r - q * r];
    [old_s, s] = [s, old_s - q * s];
  }
  return mod(old_s, m);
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

export function eip55(addrHexLower) {
  // addrHexLower: 40 lowercase hex chars, no 0x.
  const hash = keccak256(new TextEncoder().encode(addrHexLower));
  let out = "0x";
  for (let i = 0; i < 40; i++) {
    const nibble = (hash[i >> 1] >> (i % 2 === 0 ? 4 : 0)) & 0xf;
    const ch = addrHexLower[i];
    out += nibble >= 8 ? ch.toUpperCase() : ch;
  }
  return out;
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

export function recoverAddress(digestBytes, r, s, recid) {
  if (!(r >= 1n && r < N && s >= 1n && s < N)) return null;
  const x = r + BigInt(recid >> 1) * N;
  if (x >= P) return null;
  const y2 = mod(mod(x * x, P) * x + 7n, P);
  // P % 4 == 3, so a square root is y2^((P+1)/4) when one exists.
  let y = modPow(y2, (P + 1n) / 4n, P);
  if (mod(y * y, P) !== y2) return null;
  if (Number(y & 1n) !== (recid & 1)) y = P - y;
  const z = bytesToBigInt(digestBytes);
  const rinv = modInv(r, N);
  const q = ecAdd(
    ecMul(mod(s * rinv, N), [x, y]),
    ecMul(mod(-z * rinv, N), G));
  if (q === null) return null;
  const unc = new Uint8Array(64);
  unc.set(bigIntTo32(q[0]), 0);
  unc.set(bigIntTo32(q[1]), 32);
  const h = keccak256(unc);
  const addr = [...h.slice(12)]
    .map(b => b.toString(16).padStart(2, "0")).join("");
  return eip55(addr);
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

// Recover the signer of a 65-byte hex signature over a digest,
// or null — the door's _recover_signer.
export function recoverSigner(digestBytes, signatureHex) {
  if (typeof signatureHex !== "string") return null;
  const h = signatureHex.startsWith("0x")
    ? signatureHex.slice(2) : signatureHex;
  if (!/^[0-9a-fA-F]{130}$/.test(h)) return null;
  const sig = new Uint8Array(65);
  for (let i = 0; i < 65; i++) {
    sig[i] = parseInt(h.slice(i * 2, i * 2 + 2), 16);
  }
  const r = bytesToBigInt(sig.slice(0, 32));
  const s = bytesToBigInt(sig.slice(32, 64));
  const v = sig[64];
  const recid = (v === 27 || v === 28) ? v - 27 : v;
  if (recid !== 0 && recid !== 1) return null;
  return recoverAddress(digestBytes, r, s, recid);
}
