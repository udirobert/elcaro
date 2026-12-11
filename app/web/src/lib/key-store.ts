/** Browser-local key records. Raw keys never leave this device. */

export const KEYS_STORAGE_KEY = "elcaro_keys_v1";

export interface StoredKey {
  keyId: string;
  raw: string;
  label: string;
  createdAt: string;
  /** Provider this key routes to. Older entries may omit it. */
  upstream?: string;
}

export function readStoredKeys(): StoredKey[] {
  try {
    const raw = localStorage.getItem(KEYS_STORAGE_KEY);
    const parsed = raw ? JSON.parse(raw) : [];
    return Array.isArray(parsed) ? (parsed as StoredKey[]) : [];
  } catch {
    return [];
  }
}

export function appendStoredKey(key: StoredKey): StoredKey[] {
  const next = [
    key,
    ...readStoredKeys().filter((k) => k.keyId !== key.keyId),
  ];
  try {
    localStorage.setItem(KEYS_STORAGE_KEY, JSON.stringify(next));
  } catch {
    // storage full — the raw key is still shown once in the UI
  }
  return next;
}
