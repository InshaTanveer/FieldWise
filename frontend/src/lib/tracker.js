import axios from "axios";
import { useCallback, useEffect, useState } from "react";

const API = `${process.env.REACT_APP_BACKEND_URL}/api`;
const DEVICE_KEY = "fw_device_id";

export function deviceId() {
  let id = localStorage.getItem(DEVICE_KEY);
  if (!id) {
    id = (window.crypto?.randomUUID?.() || `${Date.now().toString(36)}-${Math.random().toString(36).slice(2)}-${Math.random().toString(36).slice(2)}`);
    localStorage.setItem(DEVICE_KEY, id);
  }
  return id;
}

export const trackerApi = axios.create({ baseURL: API });
trackerApi.interceptors.request.use((cfg) => ({ ...cfg, headers: { ...cfg.headers, "X-Device-Id": deviceId() } }));

export const apiError = (e, fallback) => {
  const d = e?.response?.data?.detail;
  if (typeof d === "string") return d;
  if (Array.isArray(d) && d[0]?.msg) return d[0].msg.replace(/^Value error, /, "");
  return fallback;
};

export function useTrackerData() {
  const [animals, setAnimals] = useState([]);
  const [vaccinations, setVaccinations] = useState([]);
  const [state, setState] = useState("loading");
  const reload = useCallback(async () => {
    try {
      const [a, v] = await Promise.all([trackerApi.get("/animals"), trackerApi.get("/vaccinations")]);
      setAnimals(a.data); setVaccinations(v.data); setState("ready");
    } catch {
      setState("error");
    }
  }, []);
  useEffect(() => { reload(); }, [reload]);
  return { animals, vaccinations, state, reload };
}

export const todayISO = () => {
  const d = new Date();
  return `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, "0")}-${String(d.getDate()).padStart(2, "0")}`;
};
const dayNum = (iso) => { const [y, m, d] = iso.split("-").map(Number); return Date.UTC(y, m - 1, d) / 86400000; };
export const daysUntil = (iso, today = todayISO()) => dayNum(iso) - dayNum(today);

export const PENDING = ["overdue", "due_today", "due_soon", "upcoming"];

// A record's follow-up is "completed" once a later dose of the same vaccine is recorded for that animal.
export function withStatus(records, today = todayISO()) {
  return records.map((r) => {
    const superseded = records.some((s) => s.id !== r.id && s.animal_id === r.animal_id
      && s.vaccine_name.trim().toLowerCase() === r.vaccine_name.trim().toLowerCase() && s.vaccination_date > r.vaccination_date);
    if (!r.next_due_date || superseded) return { ...r, status: "completed", days: null };
    const days = daysUntil(r.next_due_date, today);
    const status = days < 0 ? "overdue" : days === 0 ? "due_today" : days <= 7 ? "due_soon" : "upcoming";
    return { ...r, status, days };
  });
}

export function trackerStats(animals, records) {
  const count = (s) => records.filter((r) => r.status === s).length;
  return {
    animals: animals.length,
    completed: records.length,
    upcoming: count("upcoming") + count("due_soon") + count("due_today"),
    overdue: count("overdue"),
    dueToday: count("due_today"),
  };
}

export const COMMON_VACCINES = [
  "Foot-and-Mouth Disease (FMD)",
  "Haemorrhagic Septicaemia (HS)",
  "Black Quarter (BQ)",
  "HS + BQ combined",
  "Brucellosis",
  "Lumpy Skin Disease (LSD)",
  "Theileriosis",
  "Anthrax",
  "Infectious Bovine Rhinotracheitis (IBR)",
  "Rabies",
];

export const fmt = (s, vars) => Object.entries(vars).reduce((acc, [k, v]) => acc.replaceAll(`{${k}}`, v), s);

export function ageText(a, t) {
  if (a.dob) {
    const months = Math.max(0, Math.floor(-daysUntil(a.dob) / 30.44));
    return months < 24 ? fmt(t.animals.age_months, { n: months }) : fmt(t.animals.age_years_fmt, { n: Math.floor(months / 12) });
  }
  return a.age_years != null ? fmt(t.animals.age_years_fmt, { n: a.age_years }) : t.animals.not_set;
}
