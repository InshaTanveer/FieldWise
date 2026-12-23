import { useT } from "@/App";
import { PENDING, ageText } from "@/lib/tracker";
import { RecordRows } from "@/components/tracker/Records";
import { fmtDate } from "@/components/tracker/common";

export function AnimalDetails({ animals, records, selected, onSelect, onView, onEdit, onDelete }) {
  const { t, lang } = useT();
  const v = t.vacc;
  const a = t.animals;
  const animal = animals.find((x) => x.id === selected);
  const own = animal ? records.filter((r) => r.animal_id === animal.id).sort((x, y) => y.vaccination_date.localeCompare(x.vaccination_date)) : [];
  const pending = own.filter((r) => PENDING.includes(r.status)).sort((x, y) => x.next_due_date.localeCompare(y.next_due_date));
  const attention = own.some((r) => r.status === "overdue" || r.status === "due_today");
  const byId = animal ? { [animal.id]: animal } : {};

  return (
    <div className="panel" data-testid="animal-details-section">
      <div className="animal-details-head">
        <h2 className="tracker-heading">{v.animal_view_title}</h2>
        <select value={selected} onChange={(e) => onSelect(e.target.value)} className="inline-select" data-testid="animal-details-select">
          <option value="">{v.choose_animal}</option>
          {animals.map((x) => <option key={x.id} value={x.id}>{x.name} · {x.tag_id}</option>)}
        </select>
      </div>
      {!animal ? <p className="muted">{v.animal_view_hint}</p> : (
        <div data-testid={`animal-details-${animal.tag_id}`}>
          <div className="animal-details-top">
            <div>
              <h3 data-testid="animal-details-name">{animal.name} <span className="muted-small">· {a.id_label}: {animal.tag_id}</span></h3>
              <p className="muted-small">{animal.animal_type === "Cow" ? a.cow : a.buffalo} · {animal.breed || a.not_set} · {animal.gender === "Female" ? a.female : a.male} · {ageText(animal, t)}</p>
            </div>
            {own.length > 0 && <span className={`status-badge ${attention ? "overdue" : "completed"}`} data-testid="animal-attention-badge">{attention ? v.needs_attention : v.up_to_date}</span>}
          </div>
          <dl className="profile-grid">
            <div><dt>{v.total}</dt><dd data-testid="animal-total-vaccinations">{own.length}</dd></div>
            <div><dt>{v.last_vacc}</dt><dd data-testid="animal-last-vaccination">{own[0] ? `${own[0].vaccine_name} · ${fmtDate(own[0].vaccination_date, lang)}` : v.none}</dd></div>
            <div><dt>{v.next_vacc}</dt><dd data-testid="animal-next-vaccination">{pending[0] ? `${pending[0].vaccine_name} · ${fmtDate(pending[0].next_due_date, lang)}` : v.none}</dd></div>
          </dl>
          {own.length === 0 ? <p className="muted" data-testid="animal-no-records">{v.no_records_animal}</p>
            : <RecordRows rows={own} byId={byId} onView={onView} onEdit={onEdit} onDelete={onDelete} showAnimal={false} prefix="animal-history" />}
        </div>
      )}
    </div>
  );
}
