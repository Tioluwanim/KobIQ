"use client";
import { useCallback, useRef, useState } from "react";
import { useToast } from "@/components/ui";

/** Runs an async action with a busy flag, blocks double-submits, and surfaces failures as toasts. */
export function useRun() {
  const locked = useRef(false);
  const toast = useToast();
  const [busy, setBusy] = useState(false);
  const run = useCallback(async (fn: () => Promise<unknown>, success?: string) => {
    if (locked.current) return false;
    locked.current = true;
    setBusy(true);
    try {
      await fn();
      if (success) toast.success(success);
      return true;
    } catch (e) {
      toast.error((e as Error).message || "Something went wrong. Try again.");
      return false;
    } finally {
      locked.current = false;
      setBusy(false);
    }
  }, [toast]);
  return { run, busy };
}
