/*
 * store.js — the door's staging store.
 *
 * The production binding is a Workers KV namespace (env.WP_KV) holding the
 * door's working state: manifests, sealed segments, custody references,
 * and the staging ledgers. Published state is reached through the
 * establishment loop, not from this store (see README, assembly seams).
 *
 * The memory store implements the same interface for tests and for any
 * surface that rehearses the leg without a KV binding.
 */

export class MemoryStore {
  constructor() { this.map = new Map(); }
  async getJSON(key) { const v = this.map.get(key); return v === undefined ? null : JSON.parse(v); }
  async putJSON(key, obj) { this.map.set(key, JSON.stringify(obj)); }
  async getBytes(key) { return this.map.get('bytes:' + key) || null; }
  async putBytes(key, bytes) { this.map.set('bytes:' + key, bytes); }
}

export class KVStore {
  constructor(kv) { this.kv = kv; }
  async getJSON(key) { const v = await this.kv.get(key, 'json'); return v ?? null; }
  async putJSON(key, obj) { await this.kv.put(key, JSON.stringify(obj)); }
  async getBytes(key) {
    const v = await this.kv.get('bytes:' + key, 'arrayBuffer');
    return v === null ? null : new Uint8Array(v);
  }
  async putBytes(key, bytes) { await this.kv.put('bytes:' + key, bytes); }
}

let sharedMemory = null;
export function storeFromEnv(env) {
  if (env && env.WP_KV) return new KVStore(env.WP_KV);
  // No KV binding (standalone rehearsal): one shared in-memory store per
  // isolate, so state persists across requests within the rehearsal.
  if (!sharedMemory) sharedMemory = new MemoryStore();
  return sharedMemory;
}
