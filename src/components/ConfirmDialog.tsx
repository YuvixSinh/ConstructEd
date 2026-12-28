"use client";
import { useEffect, useRef } from "react";

export function ConfirmDialog({
  title,
  children,
  action,
  onConfirm,
  onCancel,
  pending = false,
}: {
  title: string;
  children: React.ReactNode;
  action: string;
  onConfirm: () => void;
  onCancel: () => void;
  pending?: boolean;
}) {
  const dialog = useRef<HTMLDialogElement>(null);
  useEffect(() => {
    const el = dialog.current;
    el?.showModal();
    return () => el?.close();
  }, []);
  return (
    <dialog
      ref={dialog}
      className="confirm-dialog"
      onCancel={(event) => {
        event.preventDefault();
        if (!pending) onCancel();
      }}
      aria-label={title}
    >
      <h2>{title}</h2>
      <div>{children}</div>
      <div className="dialog-actions">
        <button type="button" className="secondary-button" disabled={pending} onClick={onCancel}>
          Cancel
        </button>
        <button type="button" className="danger-button" disabled={pending} onClick={onConfirm}>
          {pending ? "Deleting…" : action}
        </button>
      </div>
    </dialog>
  );
}
