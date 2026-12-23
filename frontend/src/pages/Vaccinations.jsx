import { useMemo, useState } from "react";
import { useSearchParams } from "react-router-dom";
import { CircleAlert, Loader2, PawPrint, Plus, ShieldCheck } from "lucide-react";
import { toast } from "sonner";
import { EmptyState, Layout, PageIntro, useT } from "@/App";
import { AnimalFormDialog } from "@/components/tracker/AnimalFormDialog";
import { VaccinationFormDialog } from "@/components/tracker/VaccinationFormDialog";
import { ConfirmDialog, fmtDate } from "@/components/tracker/common";
import { StatsCards, ReminderBar } from "@/components/tracker/Dashboard";
import { UpcomingList, HistoryTable, RecordViewDialog } from "@/components/tracker/Records";
import { AnimalDetails } from "@/components/tracker/AnimalDetails";
import { apiError, fmt, todayISO, trackerApi, trackerStats, useTrackerData, withStatus } from "@/lib/tracker";

export default function Vaccinations() {
  const { t, lang } = useT();
  const v = t.vacc;
  const { animals, vaccinations, state, reload } = useTrackerData();
  const [params, setParams] = useSearchParams();
  const selectedAnimal = params.get("animal") || "";
  const [form, setForm] = useState({ open: false, record: null, preset: null });
  const [animalFormOpen, setAnimalFormOpen] = useState(false);
  const [viewing, setViewing] = useState(null);
  const [toDelete, setToDelete] = useState(null);

  const records = useMemo(() => withStatus(vaccinations, todayISO()), [vaccinations]);
  const stats = useMemo(() => trackerStats(animals, records), [animals, records]);
  const byId = useMemo(() => Object.fromEntries(animals.map((a) => [a.id, a])), [animals]);

  const selectAnimal = (id) => setParams(id ? { animal: id } : {}, { replace: true });
  const openAdd = (preset = null) => setForm({ open: true, record: null, preset: preset || (selectedAnimal ? { animal_id: selectedAnimal } : null) });
  const onAnimalSaved = async (animal) => {
    await reload();
    if (form.open || !animals.length) setForm((f) => ({ ...f, open: true, preset: { ...(f.preset || {}), animal_id: animal.id } }));
  };
  const remove = async () => {
    try {
      await trackerApi.delete(`/vaccinations/${toDelete.id}`);
      toast.success(v.deleted);
      await reload();
    } catch (e) {
      toast.error(apiError(e, v.save_error));
      throw e;
    }
  };

  const ready = state === "ready";
  return (
    <Layout>
      <PageIntro eyebrow={v.eyebrow} title={<>{v.title_a} <em>{v.title_b}</em></>} text={v.intro} />
      <section className="tracker-section" data-testid="vaccinations-page">
        <div className="tracker-toolbar">
          <p className="privacy-note"><ShieldCheck size={16} /> {v.safety}</p>
          <button className="button primary" onClick={() => (animals.length ? openAdd() : setAnimalFormOpen(true))} disabled={!ready} data-testid="add-vaccination-button">
            <Plus size={16} /> {v.add}
          </button>
        </div>
        {state === "loading" && <EmptyState icon={<Loader2 className="spin" />} title="" text="" testid="vaccinations-loading" />}
        {state === "error" && (
          <div className="alert error" data-testid="vaccinations-load-error"><CircleAlert size={17} /> {t.animals.load_error}
            <button className="link-button" onClick={reload}>{t.animals.retry}</button></div>
        )}
        {ready && (
          <>
            <ReminderBar stats={stats} records={records} byId={byId} />
            <StatsCards stats={stats} />
            {animals.length === 0 ? (
              <div className="panel">
                <EmptyState icon={<PawPrint />} title={v.no_animals_title} text={v.no_animals_body} testid="vaccinations-no-animals" />
                <div className="center-row">
                  <button className="button primary" onClick={() => setAnimalFormOpen(true)} data-testid="tracker-add-animal-button"><Plus size={16} /> {t.animals.add}</button>
                </div>
              </div>
            ) : (
              <>
                <UpcomingList records={records} byId={byId} onRecordDose={(r) => openAdd({ animal_id: r.animal_id, vaccine_name: r.vaccine_name, vaccination_date: todayISO() })} />
                <AnimalDetails animals={animals} records={records} selected={selectedAnimal} onSelect={selectAnimal}
                  onView={setViewing} onEdit={(r) => setForm({ open: true, record: r, preset: null })} onDelete={setToDelete} />
                <HistoryTable records={records} animals={animals} byId={byId} onView={setViewing}
                  onEdit={(r) => setForm({ open: true, record: r, preset: null })} onDelete={setToDelete} />
              </>
            )}
          </>
        )}
      </section>
      <VaccinationFormDialog open={form.open} onOpenChange={(o) => setForm((f) => ({ ...f, open: o }))} record={form.record} preset={form.preset}
        animals={animals} onSaved={reload} onAddAnimal={() => setAnimalFormOpen(true)} />
      <AnimalFormDialog open={animalFormOpen} onOpenChange={setAnimalFormOpen} animal={null} onSaved={onAnimalSaved} />
      <RecordViewDialog record={viewing} animal={viewing && byId[viewing.animal_id]} onClose={() => setViewing(null)} />
      <ConfirmDialog open={!!toDelete} onOpenChange={(o) => !o && setToDelete(null)} title={v.delete_title}
        body={toDelete ? fmt(v.delete_body, { vaccine: toDelete.vaccine_name, animal: byId[toDelete.animal_id]?.name || "", date: fmtDate(toDelete.vaccination_date, lang) }) : ""}
        confirmLabel={v.confirm_delete} cancelLabel={v.cancel} onConfirm={remove} testid="delete-vaccination-dialog" />
    </Layout>
  );
}
