import { useEffect, useState } from "react";
import { Loader2 } from "lucide-react";
import { toast } from "sonner";
import { Dialog, DialogContent, DialogDescription, DialogHeader, DialogTitle } from "@/components/ui/dialog";
import { useT } from "@/App";
import { apiError, todayISO, trackerApi } from "@/lib/tracker";

const EMPTY = { name: "", tag_id: "", animal_type: "", breed: "", dob: "", age_years: "", gender: "" };

export function AnimalFormDialog({ open, onOpenChange, animal, onSaved }) {
  const { t } = useT();
  const a = t.animals;
  const [form, setForm] = useState(EMPTY);
  const [errors, setErrors] = useState({});
  const [saving, setSaving] = useState(false);

  useEffect(() => {
    if (open) {
      setForm(animal ? { ...EMPTY, ...animal, breed: animal.breed || "", dob: animal.dob || "", age_years: animal.age_years ?? "" } : EMPTY);
      setErrors({});
    }
  }, [open, animal]);

  const set = (k) => (e) => setForm((f) => ({ ...f, [k]: e.target.value }));

  const validate = () => {
    const e = {};
    if (!form.name.trim()) e.name = a.err_name;
    if (!form.tag_id.trim()) e.tag_id = a.err_tag;
    if (!form.animal_type) e.animal_type = a.err_type;
    if (!form.gender) e.gender = a.err_gender;
    if (form.dob && form.dob > todayISO()) e.dob = a.err_dob;
    if (!form.dob && form.age_years !== "" && (Number(form.age_years) < 0 || Number(form.age_years) > 40)) e.age_years = a.err_age;
    return e;
  };

  const submit = async (ev) => {
    ev.preventDefault();
    const e = validate();
    setErrors(e);
    if (Object.keys(e).length) return;
    setSaving(true);
    const body = { name: form.name.trim(), tag_id: form.tag_id.trim(), animal_type: form.animal_type, breed: form.breed.trim() || null,
      gender: form.gender, dob: form.dob || null, age_years: form.dob || form.age_years === "" ? null : Number(form.age_years) };
    try {
      const r = animal ? await trackerApi.put(`/animals/${animal.id}`, body) : await trackerApi.post("/animals", body);
      toast.success(animal ? a.updated : a.saved);
      onSaved(r.data);
      onOpenChange(false);
    } catch (err) {
      const msg = apiError(err, a.save_error);
      if (err?.response?.status === 409) setErrors({ tag_id: msg }); else setErrors({ form: msg });
    } finally {
      setSaving(false);
    }
  };

  return (
    <Dialog open={open} onOpenChange={onOpenChange}>
      <DialogContent className="fw-dialog" data-testid="animal-form-dialog">
        <DialogHeader>
          <DialogTitle className="fw-dialog-title">{animal ? a.edit_title : a.add_title}</DialogTitle>
          <DialogDescription className="fw-dialog-desc">{a.age_hint}</DialogDescription>
        </DialogHeader>
        <form onSubmit={submit} noValidate className="fw-form" data-testid="animal-form">
          {errors.form && <div className="alert error" data-testid="animal-form-error">{errors.form}</div>}
          <Field label={a.name} error={errors.name} id="name">
            <input value={form.name} onChange={set("name")} placeholder={a.name_ph} data-testid="animal-name-input" />
          </Field>
          <Field label={a.tag_id} error={errors.tag_id} id="tag">
            <input value={form.tag_id} onChange={set("tag_id")} placeholder={a.tag_ph} data-testid="animal-tag-input" />
          </Field>
          <div className="fw-form-row">
            <Field label={a.type} error={errors.animal_type} id="type">
              <select value={form.animal_type} onChange={set("animal_type")} data-testid="animal-type-select">
                <option value="">{a.select}</option><option value="Cow">{a.cow}</option><option value="Buffalo">{a.buffalo}</option>
              </select>
            </Field>
            <Field label={a.gender} error={errors.gender} id="gender">
              <select value={form.gender} onChange={set("gender")} data-testid="animal-gender-select">
                <option value="">{a.select}</option><option value="Female">{a.female}</option><option value="Male">{a.male}</option>
              </select>
            </Field>
          </div>
          <Field label={a.breed} id="breed">
            <input value={form.breed} onChange={set("breed")} placeholder={a.breed_ph} data-testid="animal-breed-input" />
          </Field>
          <div className="fw-form-row">
            <Field label={a.dob} error={errors.dob} id="dob">
              <input type="date" max={todayISO()} value={form.dob} onChange={set("dob")} data-testid="animal-dob-input" />
            </Field>
            <Field label={a.age_years} error={errors.age_years} id="age">
              <input type="number" min="0" max="40" step="0.5" value={form.age_years} onChange={set("age_years")} disabled={!!form.dob} data-testid="animal-age-input" />
            </Field>
          </div>
          <div className="fw-form-actions">
            <button type="button" className="button outline" onClick={() => onOpenChange(false)} data-testid="animal-form-cancel">{a.cancel}</button>
            <button type="submit" className="button primary" disabled={saving} data-testid="animal-form-submit">
              {saving ? <><Loader2 size={16} className="spin" /> {a.saving}</> : a.save}
            </button>
          </div>
        </form>
      </DialogContent>
    </Dialog>
  );
}

export function Field({ label, error, id, hint, children }) {
  return (
    <label className={`field-label${error ? " has-error" : ""}`}>
      {label}
      {children}
      {hint && <span className="field-hint">{hint}</span>}
      {error && <span className="field-error" data-testid={`error-${id}`}>{error}</span>}
    </label>
  );
}
