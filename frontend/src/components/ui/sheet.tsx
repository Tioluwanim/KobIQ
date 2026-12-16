"use client";
import { X } from "lucide-react";
import { useEffect, useRef, type ReactNode } from "react";
import { IconButton } from "./button";
import { cn } from "./cn";

/** Native <dialog>: focus trap, Esc to close and inert background come from the browser. */
export function Sheet({ open, onClose, title, children, className }: { open: boolean; onClose: () => void; title: string; children: ReactNode; className?: string }) {
  const ref = useRef<HTMLDialogElement>(null);
  useEffect(() => {
    const d = ref.current; if (!d) return;
    if (open && !d.open) d.showModal();
    if (!open && d.open) d.close();
  }, [open]);
  return (
    <dialog
      ref={ref}
      aria-label={title}
      className="sheet fixed inset-0 m-0 h-full w-full"
      onClose={onClose}
      onClick={(e) => { if (e.target === ref.current) onClose(); }}
    >
      <div className="flex h-full items-end justify-center sm:items-center" onClick={(e) => { if (e.target === e.currentTarget) onClose(); }}>
        <div className={cn("sheet-panel safe-b max-h-[92dvh] w-full overflow-y-auto rounded-t-[var(--radius-sheet)] bg-[var(--paper)] p-5 shadow-2xl sm:max-w-lg sm:rounded-[var(--radius-sheet)]", className)}>
          <div className="mb-3 flex items-center justify-between gap-3">
            <h2 className="text-lg font-extrabold text-[var(--ink)]">{title}</h2>
            <IconButton label="Close" onClick={onClose}><X className="size-5" aria-hidden /></IconButton>
          </div>
          {children}
        </div>
      </div>
    </dialog>
  );
}
