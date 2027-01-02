// keccak.js — Keccak-256 in pure form (BigInt lanes), the same
// function the door computes in Python via keccak_pure.keccak256.
// Original Keccak padding (suffix 0x01), NOT FIPS SHA3 (0x06):
// Ethereum's hash. No host state, no dependencies; runs in a
// Worker or in Node unchanged.

const MASK64 = (1n << 64n) - 1n;

const RC = [
  0x0000000000000001n, 0x0000000000008082n, 0x800000000000808an,
  0x8000000080008000n, 0x000000000000808bn, 0x0000000080000001n,
  0x8000000080008081n, 0x8000000000008009n, 0x000000000000008an,
  0x0000000000000088n, 0x0000000080008009n, 0x000000008000000an,
  0x000000008000808bn, 0x800000000000008bn, 0x8000000000008089n,
  0x8000000000008003n, 0x8000000000008002n, 0x8000000000000080n,
  0x000000000000800an, 0x800000008000000an, 0x8000000080008081n,
  0x8000000000008080n, 0x0000000080000001n, 0x8000000080008008n
];

// Rho rotation offsets and Pi lane permutation, in the compact
// walk form (the keccak team's reference formulation).
const ROTC = [1, 3, 6, 10, 15, 21, 28, 36, 45, 55, 2, 14,
              27, 41, 56, 8, 25, 43, 62, 18, 39, 61, 20, 44];
const PILN = [10, 7, 11, 17, 18, 3, 5, 16, 8, 21, 24, 4,
              15, 23, 19, 13, 12, 2, 20, 14, 22, 9, 6, 1];

function rotl(x, n) {
  return ((x << BigInt(n)) | (x >> BigInt(64 - n))) & MASK64;
}

function keccakF(state) {
  const bc = new Array(5);
  for (let round = 0; round < 24; round++) {
    // Theta
    for (let i = 0; i < 5; i++) {
      bc[i] = state[i] ^ state[i + 5] ^ state[i + 10]
            ^ state[i + 15] ^ state[i + 20];
    }
    for (let i = 0; i < 5; i++) {
      const t = bc[(i + 4) % 5] ^ rotl(bc[(i + 1) % 5], 1);
      for (let j = 0; j < 25; j += 5) state[j + i] ^= t;
    }
    // Rho + Pi
    let t = state[1];
    for (let i = 0; i < 24; i++) {
      const j = PILN[i];
      const tmp = state[j];
      state[j] = rotl(t, ROTC[i]);
      t = tmp;
    }
    // Chi
    for (let j = 0; j < 25; j += 5) {
      for (let i = 0; i < 5; i++) bc[i] = state[j + i];
      for (let i = 0; i < 5; i++) {
        state[j + i] ^= (~bc[(i + 1) % 5]) & bc[(i + 2) % 5];
      }
    }
    // Iota
    state[0] ^= RC[round];
  }
  return state;
}

const RATE = 136; // bytes, for 256-bit output (capacity 512)

export function keccak256(data) {
  // data: Uint8Array. Returns a 32-byte Uint8Array.
  const state = new Array(25).fill(0n);
  const padded = new Uint8Array(
    data.length + (RATE - (data.length % RATE)));
  padded.set(data);
  padded[data.length] = 0x01;
  padded[padded.length - 1] |= 0x80;
  const view = new DataView(padded.buffer, padded.byteOffset,
                            padded.byteLength);
  for (let off = 0; off < padded.length; off += RATE) {
    for (let lane = 0; lane < RATE / 8; lane++) {
      state[lane] ^= view.getBigUint64(off + lane * 8, true);
    }
    keccakF(state);
  }
  const out = new Uint8Array(32);
  const ov = new DataView(out.buffer);
  for (let lane = 0; lane < 4; lane++) {
    ov.setBigUint64(lane * 8, state[lane], true);
  }
  return out;
}

export function keccak256Hex(data) {
  return [...keccak256(data)]
    .map(b => b.toString(16).padStart(2, "0")).join("");
}
