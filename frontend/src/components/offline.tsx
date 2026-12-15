"use client";
import { useSyncExternalStore } from "react";
const subscribe = (f: () => void) => {
  addEventListener("online", f); addEventListener("offline", f);
  return () => { removeEventListener("online", f); removeEventListener("offline", f); };
};
export function Offline() {
  const online = useSyncExternalStore(subscribe, () => navigator.onLine, () => true);
  return online ? null : <p role="status" className="sticky top-0 z-20 bg-navy p-3 text-center text-sm text-white">You’re offline. Figures may be out of date and changes won’t save.</p>;
}
