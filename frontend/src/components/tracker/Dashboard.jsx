import { useEffect, useState } from "react";
import { AlarmClock, Bell, BellOff, CalendarCheck, CheckCircle2, PawPrint, Syringe, TriangleAlert } from "lucide-react";
import { useT } from "@/App";
import { fmt, todayISO } from "@/lib/tracker";

export function StatsCards({ stats }) {
  const { t } = useT();
  const v = t.vacc;
  const cards = [
    ["animals", v.stats_animals, stats.animals, <PawPrint key="i" />],
    ["completed", v.stats_completed, stats.completed, <CheckCircle2 key="i" />],
    ["upcoming", v.stats_upcoming, stats.upcoming, <CalendarCheck key="i" />],
    ["overdue", v.stats_overdue, stats.overdue, <TriangleAlert key="i" />],
    ["today", v.stats_today, stats.dueToday, <AlarmClock key="i" />],
  ];
  const total = stats.completed + stats.upcoming + stats.overdue || 1;
  return (
    <>
      <div className="stat-grid" data-testid="tracker-stats">
        {cards.map(([k, label, n, icon]) => (
          <div className={`stat-card ${k}`} key={k} data-testid={`stat-${k}`}>
            <span className="stat-icon">{icon}</span>
            <strong data-testid={`stat-${k}-value`}>{n}</strong>
            <span>{label}</span>
          </div>
        ))}
      </div>
      <div className="panel summary-panel" data-testid="tracker-summary">
        <h2 className="tracker-heading">{v.summary}</h2>
        <div className="summary-bar">
          <span className="completed" style={{ width: `${(stats.completed / total) * 100}%` }} />
          <span className="upcoming" style={{ width: `${(stats.upcoming / total) * 100}%` }} />
          <span className="overdue" style={{ width: `${(stats.overdue / total) * 100}%` }} />
        </div>
        <div className="summary-legend">
          <span data-testid="summary-completed"><i className="completed" /> {v.s_completed}: <b>{stats.completed}</b></span>
          <span data-testid="summary-upcoming"><i className="upcoming" /> {v.s_upcoming}: <b>{stats.upcoming}</b></span>
          <span data-testid="summary-overdue"><i className="overdue" /> {v.s_overdue}: <b>{stats.overdue}</b></span>
        </div>
      </div>
    </>
  );
}

const NOTIFY_KEY = "fw_notify_enabled";

export function ReminderBar({ stats, records }) {
  const { t } = useT();
  const v = t.vacc;
  const supported = typeof window !== "undefined" && "Notification" in window;
  const [perm, setPerm] = useState(supported ? Notification.permission : "unsupported");
  const [enabled, setEnabled] = useState(() => localStorage.getItem(NOTIFY_KEY) === "1");
  const soon = records.filter((r) => r.status === "due_soon").length;

  useEffect(() => {
    if (!supported || perm !== "granted" || !enabled) return;
    const key = `fw_notified_${todayISO()}`;
    if (localStorage.getItem(key) || (!stats.overdue && !stats.dueToday)) return;
    const body = [stats.overdue && fmt(v.reminder_overdue, { n: stats.overdue }), stats.dueToday && fmt(v.reminder_today, { n: stats.dueToday })].filter(Boolean).join(" · ");
    try { new Notification(v.notify_title, { body }); localStorage.setItem(key, "1"); } catch { /* some mobile browsers only allow service-worker notifications */ }
  }, [supported, perm, enabled, stats.overdue, stats.dueToday, v]);

  const enable = async () => {
    if (!supported) return;
    const p = perm === "granted" ? "granted" : await Notification.requestPermission();
    setPerm(p);
    if (p === "granted") { localStorage.setItem(NOTIFY_KEY, "1"); setEnabled(true); }
  };
  const disable = () => { localStorage.removeItem(NOTIFY_KEY); setEnabled(false); };

  const items = [
    stats.overdue > 0 && <span className="rem overdue" key="o" data-testid="reminder-overdue">{fmt(v.reminder_overdue, { n: stats.overdue })}</span>,
    stats.dueToday > 0 && <span className="rem today" key="t" data-testid="reminder-today">{fmt(v.reminder_today, { n: stats.dueToday })}</span>,
    soon > 0 && <span className="rem soon" key="s" data-testid="reminder-soon">{fmt(v.reminder_soon, { n: soon })}</span>,
  ].filter(Boolean);

  return (
    <div className="reminder-bar" data-testid="reminder-bar">
      <div className="reminder-items">{items.length ? items : <span className="rem ok">{v.upcoming_empty.split(".")[0]}.</span>}</div>
      <div className="reminder-notify">
        {!supported ? <span className="muted-small" data-testid="notify-unsupported">{v.notify_unsupported}</span>
          : perm === "denied" ? <span className="muted-small" data-testid="notify-denied"><BellOff size={14} /> {v.notify_denied}</span>
          : enabled && perm === "granted" ? (
            <button className="button small outline" onClick={disable} data-testid="notify-toggle-button"><Bell size={14} /> {v.notify_on}</button>
          ) : (
            <button className="button small outline" onClick={enable} data-testid="notify-toggle-button"><Bell size={14} /> {v.notify_enable}</button>
          )}
        <span className="muted-small notify-note" data-testid="notify-note"><Syringe size={12} /> {v.notify_note}</span>
      </div>
    </div>
  );
}
