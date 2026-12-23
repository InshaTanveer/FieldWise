import { useMemo, useState } from "react";
import { Eye, Pencil, Syringe, Trash2 } from "lucide-react";
import { Dialog, DialogContent, DialogDescription, DialogHeader, DialogTitle } from "@/components/ui/dialog";
import { useT } from "@/App";
import { PENDING, fmt } from "@/lib/tracker";
import { StatusBadge, daysLabel, fmtDate } from "@/components/tracker/common";

export function UpcomingList({ records, byId, onRecordDose }) {
  const { t, lang } = useT();
  const v = t.vacc;
  const list = records.filter((r) => PENDING.includes(r.status)).sort((a, b) => a.next_due_date.localeCompare(b.next_due_date));
  return (
    <div className="panel" data-testid="upcoming-section">
      <h2 className="tracker-heading">{v.upcoming_title}</h2>
      {list.length === 0 ? <p className="muted" data-testid="upcoming-empty">{v.upcoming_empty}</p> : (
        <ul className="upcoming-list">
          {list.map((r) => {
            const a = byId[r.animal_id];
            return (
              <li key={r.id} className={`upcoming-item ${r.status}`} data-testid={`upcoming-item-${r.id}`}>
                <div className="up-main">
                  <strong>{r.vaccine_name}</strong>
                  <span>{a?.name} · {v.animal_id}: {a?.tag_id}</span>
                </div>
                <div className="up-date">
                  <span>{fmtDate(r.next_due_date, lang)}</span>
                  <b data-testid={`upcoming-days-${r.id}`}>{daysLabel(r, t)}</b>
                </div>
                <StatusBadge status={r.status} t={t} testid={`upcoming-status-${r.id}`} />
                <button className="button small outline" onClick={() => onRecordDose(r)} data-testid={`record-dose-${r.id}`}><Syringe size={14} /> {v.record_given}</button>
              </li>
            );
          })}
        </ul>
      )}
    </div>
  );
}

export function RecordRows({ rows, byId, onView, onEdit, onDelete, showAnimal = true, prefix = "history" }) {
  const { t, lang } = useT();
  const v = t.vacc;
  return (
    <div className="qty-table-wrap">
      <table className="qty-table tracker-table" data-testid={`${prefix}-table`}>
        <thead>
          <tr>
            {showAnimal && <><th>{v.animal}</th><th>{v.animal_id}</th></>}
            <th>{v.vaccine}</th><th>{v.vacc_date}</th><th>{v.next_due}</th><th>{v.vet}</th><th>{v.status}</th><th>{v.actions}</th>
          </tr>
        </thead>
        <tbody>
          {rows.map((r) => {
            const a = byId[r.animal_id];
            return (
              <tr key={r.id} className={r.status === "overdue" ? "row-overdue" : ""} data-testid={`${prefix}-row-${r.id}`}>
                {showAnimal && <><td>{a?.name}</td><td>{a?.tag_id}</td></>}
                <td className="strong">{r.vaccine_name}</td>
                <td data-testid={`${prefix}-date-${r.id}`}>{fmtDate(r.vaccination_date, lang)}</td>
                <td>{fmtDate(r.next_due_date, lang)}</td>
                <td>{r.vet_name || "—"}</td>
                <td><StatusBadge status={r.status} t={t} testid={`${prefix}-status-${r.id}`} /></td>
                <td className="row-actions">
                  <button className="icon-button" onClick={() => onView(r)} aria-label={v.view} data-testid={`${prefix}-view-${r.id}`}><Eye size={15} /></button>
                  <button className="icon-button" onClick={() => onEdit(r)} aria-label={v.edit} data-testid={`${prefix}-edit-${r.id}`}><Pencil size={15} /></button>
                  <button className="icon-button danger" onClick={() => onDelete(r)} aria-label={v.delete} data-testid={`${prefix}-delete-${r.id}`}><Trash2 size={15} /></button>
                </td>
              </tr>
            );
          })}
        </tbody>
      </table>
    </div>
  );
}

const STATUS_FILTERS = ["all", "completed", "upcoming", "overdue"];

export function HistoryTable({ records, animals, byId, onView, onEdit, onDelete }) {
  const { t } = useT();
  const v = t.vacc;
  const [animal, setAnimal] = useState("");
  const [vaccine, setVaccine] = useState("");
  const [status, setStatus] = useState("all");
  const rows = useMemo(() => records
    .filter((r) => !animal || r.animal_id === animal)
    .filter((r) => !vaccine || r.vaccine_name.toLowerCase().includes(vaccine.trim().toLowerCase()))
    .filter((r) => status === "all" || (status === "upcoming" ? ["upcoming", "due_soon", "due_today"].includes(r.status) : r.status === status))
    .sort((a, b) => b.vaccination_date.localeCompare(a.vaccination_date)), [records, animal, vaccine, status]);
  return (
    <div className="panel" data-testid="history-section">
      <h2 className="tracker-heading">{v.history_title}</h2>
      <div className="filter-row">
        <label className="field-label">{v.filter_animal}
          <select value={animal} onChange={(e) => setAnimal(e.target.value)} data-testid="history-filter-animal">
            <option value="">{v.all}</option>
            {animals.map((a) => <option key={a.id} value={a.id}>{a.name} · {a.tag_id}</option>)}
          </select>
        </label>
        <label className="field-label">{v.filter_vaccine}
          <input value={vaccine} onChange={(e) => setVaccine(e.target.value)} placeholder={v.search_vaccine} data-testid="history-filter-vaccine" />
        </label>
        <label className="field-label">{v.filter_status}
          <select value={status} onChange={(e) => setStatus(e.target.value)} data-testid="history-filter-status">
            {STATUS_FILTERS.map((s) => <option key={s} value={s}>{s === "all" ? v.all : v[`s_${s}`]}</option>)}
          </select>
        </label>
      </div>
      {rows.length === 0 ? <p className="muted" data-testid="history-empty">{v.history_empty}</p>
        : <RecordRows rows={rows} byId={byId} onView={onView} onEdit={onEdit} onDelete={onDelete} />}
    </div>
  );
}

export function RecordViewDialog({ record, animal, onClose }) {
  const { t, lang } = useT();
  const v = t.vacc;
  if (!record) return null;
  const rows = [
    [v.animal, animal?.name], [v.animal_id, animal?.tag_id], [v.animal_type, animal && (animal.animal_type === "Cow" ? t.animals.cow : t.animals.buffalo)],
    [v.vaccine, record.vaccine_name], [v.vacc_date, fmtDate(record.vaccination_date, lang)], [v.next_due, fmtDate(record.next_due_date, lang)],
    [v.vet, record.vet_name], [v.clinic, record.clinic_name], [v.batch, record.batch_number], [v.notes, record.notes],
  ];
  return (
    <Dialog open onOpenChange={(o) => !o && onClose()}>
      <DialogContent className="fw-dialog" data-testid="record-view-dialog">
        <DialogHeader>
          <DialogTitle className="fw-dialog-title">{v.view_title}</DialogTitle>
          <DialogDescription className="fw-dialog-desc"><StatusBadge status={record.status} t={t} testid="record-view-status" /> {daysLabel(record, t)}</DialogDescription>
        </DialogHeader>
        <dl className="profile-grid record-grid">
          {rows.map(([k, val]) => <div key={k}><dt>{k}</dt><dd>{val || "—"}</dd></div>)}
        </dl>
        <h3 className="report-heading">{v.edits_title}</h3>
        {record.edits?.length ? (
          <ul className="edit-log" data-testid="record-edit-log">
            {record.edits.map((e, i) => (
              <li key={i}>
                <b>{fmt(v.edited_on, { date: new Date(e.at).toLocaleString(lang === "en" ? "en-IN" : `${lang}-IN`) })}</b>
                {Object.entries(e.changes).map(([k, [o, n]]) => <span key={k}>{k.replaceAll("_", " ")}: {o || "—"} → {n || "—"}</span>)}
              </li>
            ))}
          </ul>
        ) : <p className="muted">{v.no_edits}</p>}
        <div className="fw-form-actions"><button className="button outline" onClick={onClose} data-testid="record-view-close">{v.close}</button></div>
      </DialogContent>
    </Dialog>
  );
}
