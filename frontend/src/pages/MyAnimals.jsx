import { useMemo, useState } from "react";
import { Link } from "react-router-dom";
import { CircleAlert, Loader2, Pencil, PawPrint, Plus, Syringe, Trash2 } from "lucide-react";
import { toast } from "sonner";
import { EmptyState, Layout, PageIntro, useT } from "@/App";
import { AnimalFormDialog } from "@/components/tracker/AnimalFormDialog";
import { ConfirmDialog } from "@/components/tracker/common";
import { ageText, apiError, fmt, trackerApi, useTrackerData } from "@/lib/tracker";

export default function MyAnimals() {
  const { t } = useT();
  const a = t.animals;
  const { animals, vaccinations, state, reload } = useTrackerData();
  const [editing, setEditing] = useState(null);
  const [formOpen, setFormOpen] = useState(false);
  const [toDelete, setToDelete] = useState(null);
  const counts = useMemo(() => vaccinations.reduce((m, v) => ({ ...m, [v.animal_id]: (m[v.animal_id] || 0) + 1 }), {}), [vaccinations]);

  const openForm = (animal = null) => { setEditing(animal); setFormOpen(true); };
  const remove = async () => {
    try {
      await trackerApi.delete(`/animals/${toDelete.id}`);
      toast.success(a.deleted);
      await reload();
    } catch (e) {
      toast.error(apiError(e, a.save_error));
      throw e;
    }
  };

  return (
    <Layout>
      <PageIntro eyebrow={a.eyebrow} title={<>{a.title_a} <em>{a.title_b}</em></>} text={a.intro} />
      <section className="tracker-section" data-testid="my-animals-page">
        <div className="tracker-toolbar">
          <p className="privacy-note">{a.privacy}</p>
          <button className="button primary" onClick={() => openForm()} data-testid="add-animal-button"><Plus size={16} /> {a.add}</button>
        </div>
        {state === "loading" && <EmptyState icon={<Loader2 className="spin" />} title="" text="" testid="animals-loading" />}
        {state === "error" && (
          <div className="alert error" data-testid="animals-load-error"><CircleAlert size={17} /> {a.load_error}
            <button className="link-button" onClick={reload}>{a.retry}</button></div>
        )}
        {state === "ready" && animals.length === 0 && (
          <div className="panel"><EmptyState icon={<PawPrint />} title={a.empty_title} text={a.empty_body} testid="animals-empty-state" /></div>
        )}
        {state === "ready" && animals.length > 0 && (
          <div className="animal-grid" data-testid="animal-list">
            {animals.map((x) => (
              <article className="animal-card" key={x.id} data-testid={`animal-card-${x.tag_id}`}>
                <div className="animal-card-head">
                  <span className="animal-avatar">{x.animal_type === "Cow" ? "C" : "B"}</span>
                  <div>
                    <h3 data-testid={`animal-name-${x.tag_id}`}>{x.name}</h3>
                    <span className="muted-small">{a.id_label}: {x.tag_id}</span>
                  </div>
                  <span className="animal-tag cattle">{x.animal_type === "Cow" ? a.cow : a.buffalo}</span>
                </div>
                <dl className="animal-facts">
                  <div><dt>{a.breed}</dt><dd>{x.breed || a.not_set}</dd></div>
                  <div><dt>{a.gender}</dt><dd>{x.gender === "Female" ? a.female : a.male}</dd></div>
                  <div><dt>{a.age}</dt><dd>{ageText(x, t)}</dd></div>
                </dl>
                <div className="animal-card-actions">
                  <Link to={`/vaccinations?animal=${x.id}`} className="button small outline" data-testid={`animal-vaccinations-${x.tag_id}`}>
                    <Syringe size={14} /> {fmt(a.vacc_count, { n: counts[x.id] || 0 })}
                  </Link>
                  <button className="icon-button" onClick={() => openForm(x)} aria-label={a.edit} data-testid={`edit-animal-${x.tag_id}`}><Pencil size={16} /></button>
                  <button className="icon-button danger" onClick={() => setToDelete(x)} aria-label={a.delete} data-testid={`delete-animal-${x.tag_id}`}><Trash2 size={16} /></button>
                </div>
              </article>
            ))}
          </div>
        )}
      </section>
      <AnimalFormDialog open={formOpen} onOpenChange={setFormOpen} animal={editing} onSaved={reload} />
      <ConfirmDialog open={!!toDelete} onOpenChange={(o) => !o && setToDelete(null)} title={a.delete_title}
        body={toDelete ? fmt(a.delete_body, { name: toDelete.name, n: counts[toDelete.id] || 0 }) : ""}
        confirmLabel={a.confirm_delete} cancelLabel={a.cancel} onConfirm={remove} testid="delete-animal-dialog" />
    </Layout>
  );
}
