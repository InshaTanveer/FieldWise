import { useEffect, useState } from "react";
import { Loader2 } from "lucide-react";
import { toast } from "sonner";
import { Dialog, DialogContent, DialogDescription, DialogHeader, DialogTitle } from "@/components/ui/dialog";
import { useT } from "@/App";
import { COMMON_VACCINES, apiError, todayISO, trackerApi } from "@/lib/tracker";
import { Field } from "@/components/tracker/AnimalFormDialog";

const EMPTY = { animal_id: "", vaccine_name: "", vaccination_date: "", next_due_date: "", vet_name: "", clinic_name: "", batch_number: "", notes: "" };

export function VaccinationFormDialog({ open, onOpenChange, record, preset, animals, onSaved, onAddAnimal }) {
  const { t } = useT();
  const v = t.vacc;
  const [form, setForm] = useState(EMPTY);
  const [errors, setErrors] = useState({});
  const [saving, setSaving] = useState(false);

  useEffect(() => {
    if (!open) return;
    const src = record || preset || {};
    setForm(Object.fromEntries(Object.keys(EMPTY).map((k) => [k, src[k] ?? ""])));
    setErrors({});
  }, [open, record, preset]);

  const set = (k) => (e) => setForm((f) => ({ ...f, [k]: e.target.value }));
  const animal = animals.find((x) => x.id === form.animal_id);

  const validate = () => {
    const e = {};
    if (!animal) e.animal_id = v.err_animal;
    if (!form.vaccine_name.trim()) e.vaccine_name = v.err_vaccine;
    if (!form.vaccination_date) e.vaccination_date = v.err_date;
    else if (form.vaccination_date > todayISO()) e.vaccination_date = v.err_future;
    if (form.next_due_date && form.vaccination_date && form.next_due_date < form.vaccination_date) e.next_due_date = v.err_due;
    return e;
  };

  const submit = async (ev) => {
    ev.preventDefault();
    const e = validate();
    setErrors(e);
    if (Object.keys(e).length) return;
    setSaving(true);
    const body = { ...form, vaccine_name: form.vaccine_name.trim(), next_due_date: form.next_due_date || null };
    try {
      const r = record ? await trackerApi.put(`/vaccinations/${record.id}`, body) : await trackerApi.post("/vaccinations", body);
      toast.success(record ? v.updated : v.saved);
      onSaved(r.data);
      onOpenChange(false);
    } catch (err) {
      setErrors({ form: apiError(err, v.save_error) });
    } finally {
      setSaving(false);
    }
  };

  const opt = (label) => <>{label} <span className="optional">({v.optional})</span></>;

  return (
    <Dialog open={open} onOpenChange={onOpenChange}>
      <DialogContent className="fw-dialog wide" data-testid="vaccination-form-dialog">
        <DialogHeader>
          <DialogTitle className="fw-dialog-title">{record ? v.edit_title : v.add_title}</DialogTitle>
          <DialogDescription className="fw-dialog-desc">{v.safety}</DialogDescription>
        </DialogHeader>
        <form onSubmit={submit} noValidate className="fw-form" data-testid="vaccination-form">
          {errors.form && <div className="alert error" data-testid="vaccination-form-error">{errors.form}</div>}
          <Field label={v.select_animal} error={errors.animal_id} id="animal">
            <select value={form.animal_id} onChange={set("animal_id")} data-testid="vacc-animal-select">
              <option value="">{v.choose_animal}</option>
              {animals.map((a) => <option key={a.id} value={a.id}>{a.name} · {a.tag_id}</option>)}
            </select>
          </Field>
          {!record && <button type="button" className="link-button" onClick={onAddAnimal} data-testid="vacc-add-new-animal">{v.add_new_animal}</button>}
          {animal && (
            <div className="fw-animal-summary" data-testid="vacc-animal-summary">
              <span><b>{v.animal}:</b> {animal.name}</span><span><b>{v.animal_id}:</b> {animal.tag_id}</span>
              <span><b>{v.animal_type}:</b> {animal.animal_type === "Cow" ? t.animals.cow : t.animals.buffalo}</span>
            </div>
          )}
          <Field label={v.vaccine} error={errors.vaccine_name} id="vaccine" hint={v.vaccine_hint}>
            <input list="fw-vaccine-list" value={form.vaccine_name} onChange={set("vaccine_name")} placeholder={v.vaccine_ph} maxLength={80} data-testid="vacc-name-input" />
            <datalist id="fw-vaccine-list">{COMMON_VACCINES.map((n) => <option key={n} value={n} />)}</datalist>
          </Field>
          <div className="fw-form-row">
            <Field label={v.vacc_date} error={errors.vaccination_date} id="vacc-date">
              <input type="date" max={todayISO()} value={form.vaccination_date} onChange={set("vaccination_date")} data-testid="vacc-date-input" />
            </Field>
            <Field label={opt(v.next_due)} error={errors.next_due_date} id="due-date">
              <input type="date" min={form.vaccination_date || undefined} value={form.next_due_date} onChange={set("next_due_date")} data-testid="vacc-due-input" />
            </Field>
          </div>
          <div className="fw-form-row">
            <Field label={opt(v.vet)} id="vet"><input value={form.vet_name} onChange={set("vet_name")} maxLength={80} data-testid="vacc-vet-input" /></Field>
            <Field label={opt(v.clinic)} id="clinic"><input value={form.clinic_name} onChange={set("clinic_name")} maxLength={80} data-testid="vacc-clinic-input" /></Field>
          </div>
          <Field label={opt(v.batch)} id="batch"><input value={form.batch_number} onChange={set("batch_number")} maxLength={40} data-testid="vacc-batch-input" /></Field>
          <Field label={opt(v.notes)} id="notes"><textarea rows={3} value={form.notes} onChange={set("notes")} maxLength={500} data-testid="vacc-notes-input" /></Field>
          <div className="fw-form-actions">
            <button type="button" className="button outline" onClick={() => onOpenChange(false)} data-testid="vaccination-form-cancel">{v.cancel}</button>
            <button type="submit" className="button primary" disabled={saving} data-testid="vaccination-form-submit">
              {saving ? <><Loader2 size={16} className="spin" /> {v.saving}</> : v.save}
            </button>
          </div>
        </form>
      </DialogContent>
    </Dialog>
  );
}
