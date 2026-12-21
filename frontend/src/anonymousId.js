const STORAGE_KEY = "yumover-anonymous-id";

let fallbackId = null;

export function getAnonymousId() {
    try {
        const storedId = localStorage.getItem(STORAGE_KEY);
        if (storedId) return storedId;

        const newId = crypto.randomUUID();
        localStorage.setItem(STORAGE_KEY, newId);
        return newId;
    } catch {
        if (!fallbackId) fallbackId = crypto.randomUUID();
        return fallbackId;
    }
}