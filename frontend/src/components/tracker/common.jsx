import { useState } from "react";
import { Loader2 } from "lucide-react";
import {
  AlertDialog, AlertDialogCancel, AlertDialogContent, AlertDialogDescription, AlertDialogFooter, AlertDialogHeader, AlertDialogTitle,
} from "@/components/ui/alert-dialog";

export function ConfirmDialog({ open, onOpenChange, title, body, confirmLabel, cancelLabel, onConfirm, testid }) {
  const [busy, setBusy] = useState(false);
  const confirm = async () => {
    setBusy(true);
    try { await onConfirm(); onOpenChange(false); } finally { setBusy(false); }
  };
  return (
    <AlertDialog open={open} onOpenChange={onOpenChange}>
      <AlertDialogContent className="fw-dialog" data-testid={testid}>
        <AlertDialogHeader>
          <AlertDialogTitle className="fw-dialog-title">{title}</AlertDialogTitle>
          <AlertDialogDescription className="fw-dialog-desc">{body}</AlertDialogDescription>
        </AlertDialogHeader>
        <AlertDialogFooter className="fw-form-actions">
          <AlertDialogCancel className="button outline" data-testid={`${testid}-cancel`}>{cancelLabel}</AlertDialogCancel>
          <button className="button danger" onClick={confirm} disabled={busy} data-testid={`${testid}-confirm`}>
            {busy && <Loader2 size={16} className="spin" />} {confirmLabel}
          </button>
        </AlertDialogFooter>
      </AlertDialogContent>
    </AlertDialog>
  );
}

export function StatusBadge({ status, t, testid }) {
  return <span className={`status-badge ${status}`} data-testid={testid}>{t.vacc[`s_${status}`]}</span>;
}

export function daysLabel(r, t) {
  if (r.days == null) return "—";
  if (r.days === 0) return t.vacc.today;
  if (r.days === 1) return t.vacc.day_left;
  if (r.days === -1) return t.vacc.day_overdue;
  return r.days > 0 ? t.vacc.days_left.replace("{n}", r.days) : t.vacc.days_overdue.replace("{n}", -r.days);
}

export const fmtDate = (iso, lang) => (iso ? new Date(`${iso}T00:00:00`).toLocaleDateString(lang === "en" ? "en-IN" : `${lang}-IN`, { day: "numeric", month: "short", year: "numeric" }) : "—");
