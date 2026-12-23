import { createContext, useCallback, useContext, useEffect, useMemo, useRef, useState } from "react";
import { BrowserRouter, NavLink, Route, Routes, useLocation, useNavigate } from "react-router-dom";
import axios from "axios";
import {
  ArrowRight, Beef, Camera, CheckCircle2, ChevronDown, CircleAlert, Compass, Globe, Leaf, Loader2, LogOut,
  MapPin, Menu, Pencil, Phone, Plus, RefreshCw, Search, ShieldCheck, Sparkles, Stethoscope, Trash2, UploadCloud, X,
} from "lucide-react";
import "@/App.css";
import { LANGS, dictionaries } from "@/i18n";
import { Toaster } from "sonner";
import Vaccinations from "@/pages/Vaccinations";
import MyAnimals from "@/pages/MyAnimals";
import "@/tracker.css";

const API = `${process.env.REACT_APP_BACKEND_URL}/api`;
// All hero slides verified to show ONLY cattle / cows / buffaloes.
const HERO_SLIDES = [
  "https://images.unsplash.com/photo-1596733430284-f7437764b1a9?auto=format&fit=crop&w=1600&q=80", // Holstein cows in green field
  "https://images.unsplash.com/photo-1500595046743-cd271d694d30?auto=format&fit=crop&w=1600&q=80", // cow with calves at sunset
  "https://images.unsplash.com/photo-1465379944081-7f47de8d74ac?auto=format&fit=crop&w=1600&q=80", // cattle herd in misty pasture
  "https://images.unsplash.com/photo-1546445317-29f4545e9d53?auto=format&fit=crop&w=1600&q=80", // curious cow close-up
  "https://images.unsplash.com/photo-1570042225831-d98fa7577f1e?auto=format&fit=crop&w=1600&q=80", // Holstein cow standing
];
const ABOUT_IMAGE = "https://images.unsplash.com/photo-1465379944081-7f47de8d74ac?auto=format&fit=crop&w=1400&q=80";

/* ----------------------------- i18n context ----------------------------- */
const I18nContext = createContext({ lang: "en", t: dictionaries.en, setLang: () => {} });
export const useT = () => useContext(I18nContext);

function I18nProvider({ children }) {
  const [lang, setLangState] = useState(() => localStorage.getItem("fw_lang") || "en");
  const setLang = (code) => { setLangState(code); localStorage.setItem("fw_lang", code); };
  const t = dictionaries[lang] || dictionaries.en;
  useEffect(() => { document.documentElement.lang = lang; }, [lang]);
  return <I18nContext.Provider value={{ lang, setLang, t }}>{children}</I18nContext.Provider>;
}

/* ----------------------------- Mouse glow ----------------------------- */
function MouseGlow() {
  const ref = useRef(null);
  const pos = useRef({ x: -400, y: -400, tx: -400, ty: -400 });
  useEffect(() => {
    const canHover = window.matchMedia && window.matchMedia("(hover: hover) and (pointer: fine)").matches;
    if (!canHover) return;
    const onMove = (e) => { pos.current.tx = e.clientX; pos.current.ty = e.clientY; };
    const step = () => {
      const p = pos.current;
      p.x += (p.tx - p.x) * 0.14;
      p.y += (p.ty - p.y) * 0.14;
      if (ref.current) ref.current.style.transform = `translate3d(${p.x - 110}px, ${p.y - 110}px, 0)`;
      raf = requestAnimationFrame(step);
    };
    let raf = requestAnimationFrame(step);
    window.addEventListener("mousemove", onMove, { passive: true });
    return () => { cancelAnimationFrame(raf); window.removeEventListener("mousemove", onMove); };
  }, []);
  return <div ref={ref} className="mouse-glow" aria-hidden="true" />;
}

/* ----------------------------- Layout ----------------------------- */
function LangSwitcher() {
  const { lang, setLang } = useT();
  const [open, setOpen] = useState(false);
  const boxRef = useRef(null);
  useEffect(() => {
    const onClick = (e) => boxRef.current && !boxRef.current.contains(e.target) && setOpen(false);
    document.addEventListener("mousedown", onClick);
    return () => document.removeEventListener("mousedown", onClick);
  }, []);
  const current = LANGS.find((l) => l.code === lang) || LANGS[0];
  return (
    <div className="lang-switcher" ref={boxRef}>
      <button type="button" className="lang-button" onClick={() => setOpen((v) => !v)} data-testid="language-button">
        <Globe size={15} />
        <span>{current.label}</span>
        <ChevronDown size={14} />
      </button>
      {open && (
        <div className="lang-menu" role="menu" data-testid="language-menu">
          {LANGS.map((l) => (
            <button
              key={l.code}
              type="button"
              className={l.code === lang ? "selected" : ""}
              onClick={() => { setLang(l.code); setOpen(false); }}
              data-testid={`language-option-${l.code}`}
            >
              {l.label}
              {l.code === lang && <CheckCircle2 size={14} />}
            </button>
          ))}
        </div>
      )}
    </div>
  );
}I 

function Header() {
  const { t } = useT();
  const [open, setOpen] = useState(false);
  const links = [
    ["/", t.nav.home, "home"],
    ["/breed-recognition", t.nav.recognition, "breed-recognition"],
    ["/nutrition", t.nav.nutrition, "nutrition"],
    ["/veterinarians", t.nav.vet, "find-veterinarian"],
    ["/vaccinations", t.nav.vaccinations, "vaccinations"],
    ["/my-animals", t.nav.animals, "my-animals"],
  ];
  return (
    <header className="site-header">
      <div className="nav-wrap">
        <NavLink to="/" className="brand" data-testid="brand-home-link">
          <span className="brand-mark"><Beef size={20} /></span>
          <span>FieldWise<span className="brand-dot">.</span></span>
        </NavLink>
        <button className="menu-button" onClick={() => setOpen(!open)} aria-label="Menu" data-testid="mobile-menu-button">
          <Menu size={22} />
        </button>
        <nav className={open ? "nav-links open" : "nav-links"}>
          {links.map(([to, label, id]) => (
            <NavLink
              key={to}
              to={to}
              end={to === "/"}
              onClick={() => setOpen(false)}
              className={({ isActive }) => (isActive ? "active" : "")}
              data-testid={`nav-${id}-link`}
            >
              {label}
            </NavLink>
          ))}
        </nav>
        <div className="nav-right">
          <LangSwitcher />
        </div>
      </div>
    </header>
  );
}

function Footer() {
  const { t } = useT();
  return (
    <footer className="footer">
      <div className="footer-inner">
        <div>
          <div className="brand footer-brand">
            <span className="brand-mark"><Beef size={18} /></span>
            <span>FieldWise<span className="brand-dot">.</span></span>
          </div>
          <p>{t.footer.tagline}</p>
        </div>
        <div className="footer-note"><ShieldCheck size={16} /> {t.footer.disclaimer}</div>
        <span className="copyright">© 2026 FieldWise.</span>
      </div>
    </footer>
  );
}

export function Layout({ children }) {
  return (
    <>
      <MouseGlow />
      <Header />
      <main>{children}</main>
      <Footer />
    </>
  );
}

/* ----------------------------- Home ----------------------------- */
function HeroCarousel() {
  const [idx, setIdx] = useState(0);
  useEffect(() => {
    const t = setInterval(() => setIdx((i) => (i + 1) % HERO_SLIDES.length), 5000);
    return () => clearInterval(t);
  }, []);
  return (
    <div className="hero-image-wrap" data-testid="hero-carousel">
      {HERO_SLIDES.map((src, i) => (
        <div key={src} className={`hero-slide${i === idx ? " active" : ""}`}>
          <img src={src} alt="Cattle or buffalo in a farm setting" loading={i === 0 ? "eager" : "lazy"} />
        </div>
      ))}
      <div className="hero-image-glow" />
      <div className="hero-dots" role="tablist">
        {HERO_SLIDES.map((_, i) => (
          <button
            key={i}
            type="button"
            aria-label={`Show image ${i + 1}`}
            className={i === idx ? "active" : ""}
            onClick={() => setIdx(i)}
            data-testid={`hero-dot-${i}`}
          />
        ))}
      </div>
    </div>
  );
}

function Home() {
  const { t } = useT();
  return (
    <Layout>
      <section className="hero">
        <div className="hero-inner">
          <div className="hero-copy">
            <span className="hero-pill" data-testid="hero-pill"><Leaf size={14} /> {t.hero.pill}</span>
            <h1>
              {t.hero.title_a} {t.hero.title_b && <>{t.hero.title_b} </>}
              <span className="accent">{t.hero.title_c}</span>
            </h1>
            <p>{t.hero.body}</p>
            <div className="hero-actions">
              <NavLink to="/breed-recognition" className="button primary" data-testid="hero-get-started-button">
                {t.hero.cta} <ArrowRight size={16} />
              </NavLink>
              <NavLink to="/nutrition" className="text-link" data-testid="hero-nutrition-link">
                {t.hero.cta_secondary} <ArrowRight size={15} />
              </NavLink>
            </div>
          </div>
          <HeroCarousel />
        </div>
        <div className="hero-features">
          <FeatureCard
            icon={<Camera size={22} />}
            title={t.features.recognition_title}
            body={t.features.recognition_body}
            to="/breed-recognition"
            open={t.features.open}
            testid="feature-recognition-card"
          />
          <FeatureCard
            icon={<Leaf size={22} />}
            title={t.features.nutrition_title}
            body={t.features.nutrition_body}
            to="/nutrition"
            open={t.features.open}
            testid="feature-nutrition-card"
          />
          <FeatureCard
            icon={<Stethoscope size={22} />}
            title={t.features.vet_title}
            body={t.features.vet_body}
            to="/veterinarians"
            open={t.features.open}
            testid="feature-vet-card"
          />
        </div>
      </section>

      <section className="about-section">
        <div className="about-copy">
          <div className="eyebrow"><span className="eyebrow-line" /> ABOUT FIELDWISE.</div>
          <h2>Supporting farmers<br /><em>with smarter solutions.</em></h2>
          <p>{t.hero.body}</p>
          <NavLink to="/nutrition" className="text-link" data-testid="about-nutrition-link">
            {t.hero.cta_secondary} <ArrowRight size={15} />
          </NavLink>
        </div>
        <div className="about-image" data-testid="about-image">
          <img src={ABOUT_IMAGE} alt="Cattle grazing in an open pasture" />
        </div>
      </section>

      <section className="trust-band">
        <div className="trust-inner">
          <span className="trust-symbol"><CheckCircle2 /></span>
          <div>
            <strong>{t.trust.strong}</strong>
            <span> {t.trust.body}</span>
          </div>
          <NavLink to="/veterinarians" className="text-link" data-testid="trust-vet-link">
            {t.trust.link} <ArrowRight size={16} />
          </NavLink>
        </div>
      </section>
    </Layout>
  );
}

function FeatureCard({ icon, title, body, to, open, testid }) {
  return (
    <NavLink to={to} className="feature-card" data-testid={testid}>
      <span className="feature-icon">{icon}</span>
      <div className="feature-body">
        <h3>{title}</h3>
        <p>{body}</p>
      </div>
      <span className="feature-arrow" aria-hidden="true"><ArrowRight size={18} /></span>
    </NavLink>
  );
}

export function PageIntro({ eyebrow, title, text }) {
  return (
    <section className="page-intro">
      <div className="inner">
        <div className="eyebrow"><span className="eyebrow-line" /> {eyebrow.toUpperCase()}</div>
        <h1>{title}</h1>
        <p>{text}</p>
      </div>
    </section>
  );
}

export function EmptyState({ icon, title, text, testid }) {
  return (
    <div className="empty-state" data-testid={testid}>
      <span className="empty-icon">{icon}</span>
      <h3>{title}</h3>
      <p>{text}</p>
    </div>
  );
}

/* ----------------------------- Breed Recognition ----------------------------- */
const naOrValue = (v, na) => (!v || (typeof v === "string" && v.trim().toLowerCase().startsWith("placeholder")) ? na : v);

const IMAGE_TYPES = ["image/jpeg", "image/png", "image/webp"];
const VIDEO_TYPES = ["video/mp4", "video/quicktime", "video/webm"];
const ACCEPT_ATTR = ".jpg,.jpeg,.png,.webp,.mp4,.mov,.webm,image/jpeg,image/png,image/webp,video/mp4,video/quicktime,video/webm";

function extractFrame(file) {
  return new Promise((resolve, reject) => {
    const url = URL.createObjectURL(file);
    const video = document.createElement("video");
    video.preload = "metadata";
    video.muted = true;
    video.playsInline = true;
    video.src = url;
    let done = false;
    const cleanup = () => { URL.revokeObjectURL(url); };
    video.onloadedmetadata = () => {
      const t = Math.min(1.0, (video.duration || 0) / 2);
      video.currentTime = isFinite(t) ? t : 0;
    };
    video.onseeked = () => {
      if (done) return;
      done = true;
      const canvas = document.createElement("canvas");
      canvas.width = video.videoWidth || 640;
      canvas.height = video.videoHeight || 360;
      const ctx = canvas.getContext("2d");
      ctx.drawImage(video, 0, 0, canvas.width, canvas.height);
      canvas.toBlob(
        (blob) => { cleanup(); blob ? resolve(new File([blob], "frame.jpg", { type: "image/jpeg" })) : reject(new Error("frame")); },
        "image/jpeg", 0.9
      );
    };
    video.onerror = () => { cleanup(); reject(new Error("frame")); };
  });
}

function BreedRecognition() {
  const { t } = useT();
  const nav = useNavigate();
  const [items, setItems] = useState([]); // {id, file, preview, kind, status, result, error}
  const [processing, setProcessing] = useState(false);
  const [globalError, setGlobalError] = useState("");

  const addFiles = useCallback((fileList) => {
    setGlobalError("");
    const next = [];
    for (const f of Array.from(fileList || [])) {
      const isImage = IMAGE_TYPES.includes(f.type);
      const isVideo = VIDEO_TYPES.includes(f.type);
      if (!isImage && !isVideo) {
        setGlobalError(`Unsupported file type: ${f.name}. Please upload a JPG, PNG, WEBP, MP4, MOV or WEBM file.`);
        continue;
      }
      if (f.size > 60 * 1024 * 1024) {
        setGlobalError(`${f.name} is over 60 MB. Please pick a smaller file.`);
        continue;
      }
      next.push({
        id: `${Date.now()}-${Math.random().toString(36).slice(2, 8)}`,
        file: f,
        preview: URL.createObjectURL(f),
        kind: isVideo ? "video" : "image",
        status: "idle",
        result: null,
        error: "",
      });
    }
    if (next.length) setItems((prev) => [...prev, ...next]);
  }, []);

  const removeItem = (id) => {
    setItems((prev) => {
      const target = prev.find((x) => x.id === id);
      if (target) URL.revokeObjectURL(target.preview);
      return prev.filter((x) => x.id !== id);
    });
  };

  const clearAll = () => {
    items.forEach((x) => URL.revokeObjectURL(x.preview));
    setItems([]); setGlobalError("");
  };

  useEffect(() => () => items.forEach((x) => URL.revokeObjectURL(x.preview)), []); // eslint-disable-line react-hooks/exhaustive-deps

  const onInputChange = (e) => { addFiles(e.target.files); e.target.value = ""; };
  const onDrop = (e) => { e.preventDefault(); addFiles(e.dataTransfer.files); };
  const onDragOver = (e) => e.preventDefault();

  const recognizeAll = async () => {
    if (!items.length) { setGlobalError(t.recognition.invalid_no_file); return; }
    setProcessing(true);
    const queue = items.filter((x) => x.status !== "done");
    for (const it of queue) {
      setItems((prev) => prev.map((x) => x.id === it.id ? { ...x, status: "processing", error: "", result: null } : x));
      try {
        let payload = it.file;
        if (it.kind === "video") {
          payload = await extractFrame(it.file);
        }
        const form = new FormData();
        form.append("file", payload);
        const { data } = await axios.post(`${API}/recognize`, form);
        setItems((prev) => prev.map((x) => x.id === it.id
          ? { ...x, status: data.breed_info ? "done" : "unsupported", result: data }
          : x
        ));
      } catch (e) {
        const msg = e.response?.data?.detail || e.message || t.recognition.failure_title;
        setItems((prev) => prev.map((x) => x.id === it.id ? { ...x, status: "error", error: msg } : x));
      }
    }
    setProcessing(false);
  };

  const anyDone = items.some((x) => x.status === "done" || x.status === "unsupported" || x.status === "error");
  const hasItems = items.length > 0;

  return (
    <Layout>
      <PageIntro
        eyebrow={t.recognition.intro_eyebrow}
        title={<>{t.recognition.intro_title_a}<br /><em>{t.recognition.intro_title_b}</em></>}
        text={t.recognition.intro_body}
      />
      <section className="tool-section recognition-layout">
        <div className="panel upload-panel">
          <div className="panel-kicker"><span>01</span> {t.recognition.step1.toUpperCase()}</div>

          {!hasItems && (
            <label className="dropzone" onDrop={onDrop} onDragOver={onDragOver} data-testid="image-upload-area">
              <input type="file" accept={ACCEPT_ATTR} multiple onChange={onInputChange} data-testid="breed-image-input" />
              <span className="dropzone-icon"><UploadCloud size={30} /></span>
              <strong>Add cattle or buffalo images/videos here</strong>
              <span className="dropzone-body">Drag &amp; drop or click to browse · Images and videos supported</span>
            </label>
          )}

          {hasItems && (
            <>
              <div className="media-grid" data-testid="media-grid">
                {items.map((it) => (
                  <div key={it.id} className="media-tile" data-testid={`media-tile-${it.id}`}>
                    {it.kind === "image" ? (
                      <img src={it.preview} alt={it.file.name} />
                    ) : (
                      <>
                        <video src={it.preview} muted playsInline />
                        <span className="media-play"><span><Sparkles size={18} /></span></span>
                      </>
                    )}
                    <span className="media-badge">{it.kind === "image" ? "IMG" : "VIDEO"}</span>
                    <button
                      type="button"
                      className="remove-image"
                      onClick={() => removeItem(it.id)}
                      data-testid={`media-remove-${it.id}`}
                      aria-label="Remove"
                    >
                      <X size={14} />
                    </button>
                  </div>
                ))}
              </div>
              <div className="media-toolbar">
                <span className="media-count"><strong>{items.length}</strong> file{items.length === 1 ? "" : "s"} ready</span>
                <label className="add-more-button" data-testid="add-more-button">
                  <input type="file" accept={ACCEPT_ATTR} multiple onChange={onInputChange} />
                  <Plus size={14} /> Add more
                </label>
              </div>
            </>
          )}

          <div className="upload-actions">
            <button
              className="button primary"
              onClick={recognizeAll}
              disabled={processing || !hasItems}
              data-testid="recognize-image-button"
            >
              {processing ? <><Loader2 className="spin" size={17} /> {t.recognition.processing}</> : <><Sparkles size={17} /> {t.recognition.button}</>}
            </button>
            {hasItems && !processing && (
              <button type="button" className="button outline" onClick={clearAll} data-testid="clear-all-button">
                <X size={15} /> Clear
              </button>
            )}
          </div>
          {globalError && (
            <div className="alert error" data-testid="recognition-error">
              <CircleAlert size={17} />{globalError}
            </div>
          )}
        </div>

        <div className="panel result-panel">
          <div className="panel-kicker"><span>02</span> {t.recognition.step2.toUpperCase()}</div>
          {!hasItems ? (
            <EmptyState icon={<Search />} title={t.recognition.empty_title} text={t.recognition.empty_body} testid="recognition-empty-state" />
          ) : !anyDone && !processing ? (
            <EmptyState icon={<Search />} title={t.recognition.empty_title} text={t.recognition.empty_body} testid="recognition-empty-state" />
          ) : (
            <div className="recognition-list" data-testid="recognition-results">
              {items.map((it) => (
                <RecognitionItem
                  key={it.id}
                  item={it}
                  onNutrition={(r) => nav(`/nutrition?animal=${encodeURIComponent(r.animal_type)}&breed=${encodeURIComponent(r.breed)}`)}
                />
              ))}
            </div>
          )}
        </div>
      </section>
    </Layout>
  );
}

function RecognitionItem({ item, onNutrition }) {
  const { t } = useT();
  const NA = t.recognition.info_na;
  const statusLabel = ({
    idle: "Ready",
    processing: t.recognition.processing,
    done: t.recognition.match,
    unsupported: t.recognition.unsupported_title,
    error: t.recognition.failure_title,
  })[item.status] || "";
  const statusClass = ({
    processing: "status-processing",
    done: "status-done",
    unsupported: "status-error",
    error: "status-error",
  })[item.status] || "status-idle";

  return (
    <article className="recognition-list-item" data-testid={`recognition-item-${item.id}`}>
      <div className="item-head">
        <div className="item-thumb">
          {item.kind === "image" ? <img src={item.preview} alt="" /> : <video src={item.preview} muted playsInline />}
        </div>
        <div className="item-meta">
          <strong>{item.file.name}</strong>
          <span>{item.kind === "image" ? "Image" : "Video"} · {(item.file.size / (1024 * 1024)).toFixed(1)} MB</span>
        </div>
        <span className={`item-status ${statusClass}`} data-testid={`item-status-${item.id}`}>
          {item.status === "processing" && <Loader2 className="spin" size={12} style={{ marginRight: 4, verticalAlign: -1 }} />}
          {statusLabel}
        </span>
      </div>
      {item.status === "done" && item.result && (
        <>
          <div className="item-body">
            <span className="item-animal">{t.recognition.animal_type}: {item.result.animal_type} · {Math.round(item.result.confidence)}{t.recognition.confidence}</span>
            <h4 data-testid={`item-breed-${item.id}`}>{item.result.breed}</h4>
            <p>{item.result.breed_info?.description || NA}</p>
          </div>
          <div className="item-actions">
            <button className="button small primary" onClick={() => onNutrition(item.result)} data-testid={`item-view-nutrition-${item.id}`}>
              <Leaf size={14} /> {t.recognition.view_nutrition}
            </button>
          </div>
        </>
      )}
      {item.status === "unsupported" && (
        <div className="item-body">
          <p>No cattle or buffalo detected. Please upload a clear cattle or buffalo image/video.</p>
        </div>
      )}
      {item.status === "error" && (
        <div className="item-body">
          <p>{item.error}</p>
        </div>
      )}
    </article>
  );
}

/* ----------------------------- Nutrition ----------------------------- */
function Nutrition() {
  const { t } = useT();
  const location = useLocation();
  const params = useMemo(() => new URLSearchParams(location.search), [location.search]);
  const saved = useMemo(() => { try { return JSON.parse(localStorage.getItem("fw_nutrition_form")) || {}; } catch { return {}; } }, []);
  const fromUrl = params.get("breed");
  const initialAnimal = fromUrl ? (params.get("animal") === "Buffalo" ? "Buffalo" : "Cattle") : (saved.animal === "Buffalo" ? "Buffalo" : "Cattle");
  const initialBreed = fromUrl || saved.breed || "";

  const [breeds, setBreeds] = useState([]);
  const [loading, setLoading] = useState(true);
  const [loadError, setLoadError] = useState("");
  const [animal, setAnimal] = useState(initialAnimal);
  const [breed, setBreed] = useState(initialBreed);
  const [details, setDetails] = useState({ ...EMPTY_DETAILS, ...(saved.details || {}) });
  const [plan, setPlan] = useState(null);
  const [planState, setPlanState] = useState("idle");
  const [stale, setStale] = useState(false);
  const [planError, setPlanError] = useState("");

  useEffect(() => {
    let alive = true;
    setLoading(true); setLoadError("");
    axios.get(`${API}/breeds`).then((r) => {
      if (!alive) return;
      setBreeds(r.data);
      if (!initialBreed) {
        const first = r.data.find((x) => x.animal_type === initialAnimal);
        if (first) setBreed(first.name);
      }
    }).catch(() => alive && setLoadError(t.admin.load_error)).finally(() => alive && setLoading(false));
    return () => { alive = false; };
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  const choices = breeds.filter((x) => x.animal_type === animal);
  const selected = breeds.find((x) => x.name === breed && x.animal_type === animal);

  // eslint-disable-next-line react-hooks/exhaustive-deps
  useEffect(() => { if (plan) setStale(true); }, [details, breed, animal]);

  const submit = async (e) => {
    e && e.preventDefault();
    if (!selected) return;
    localStorage.setItem("fw_nutrition_form", JSON.stringify({ animal, breed, details, submitted: true }));
    setPlanState("loading"); setPlanError("");
    try {
      const r = await axios.post(`${API}/nutrition/plan`, buildPayload(animal, breed, details));
      setPlan(r.data); setPlanState("done"); setStale(false);
    } catch (err) {
      setPlanState("error");
      setPlanError(err.response?.data?.detail && typeof err.response.data.detail === "string" ? err.response.data.detail : t.nutrition.plan.error);
    }
  };

  useEffect(() => {
    if (saved.submitted && selected && planState === "idle") submit();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [selected]);

  const switchAnimal = (type) => {
    setAnimal(type);
    const first = breeds.find((x) => x.animal_type === type);
    setBreed(first ? first.name : "");
  };

  return (
    <Layout>
      <PageIntro
        eyebrow={t.nutrition.intro_eyebrow}
        title={<>{t.nutrition.intro_title_a}<br /><em>{t.nutrition.intro_title_b}</em></>}
        text={t.nutrition.intro_body}
      />
      <section className="tool-section nutrition-layout">
        <form className="panel nutrition-controls" onSubmit={submit} data-testid="nutrition-form">
          <div className="panel-kicker"><span>01</span> {t.nutrition.step1.toUpperCase()}</div>
          <div className="segmented" data-testid="animal-type-selector">
            {[["Cattle", t.nutrition.cattle, t.nutrition.cattle_hint], ["Buffalo", t.nutrition.buffalo, t.nutrition.buffalo_hint]].map(([type, label, hint]) => (
              <button
                key={type}
                type="button"
                className={animal === type ? "selected" : ""}
                onClick={() => switchAnimal(type)}
                data-testid={`animal-${type.toLowerCase()}-button`}
              >
                {label}<span>{hint}</span>
              </button>
            ))}
          </div>
          <label className="field-label">
            {t.nutrition.breed}
            <select value={breed} onChange={(e) => setBreed(e.target.value)} data-testid="nutrition-breed-select" disabled={loading || !choices.length}>
              <option value="">{loading ? "…" : t.nutrition.select_breed}</option>
              {choices.map((b) => <option key={b.id} value={b.name}>{b.name}</option>)}
            </select>
          </label>
          {loadError && <div className="alert error" data-testid="nutrition-load-error"><CircleAlert size={17} />{loadError}</div>}

          <div className="panel-kicker details-kicker"><span>02</span> {t.nutrition.step2.toUpperCase()}</div>
          <AnimalDetailsForm details={details} setDetails={setDetails} />
          {planError && <div className="alert error" data-testid="nutrition-plan-error"><CircleAlert size={17} />{planError}</div>}
          <button type="submit" className="button primary full" disabled={!selected || planState === "loading"} data-testid="nutrition-submit-button">
            {planState === "loading" ? <><Loader2 size={16} className="spin" /> {t.nutrition.plan.loading}</> : <><Leaf size={16} /> {t.nutrition.plan.submit}</>}
          </button>
        </form>

        <div className="panel nutrition-content">
          {loading ? (
            <EmptyState icon={<Loader2 className="spin" />} title={t.nutrition.empty_title} text={t.nutrition.empty_body} testid="nutrition-loading-state" />
          ) : !selected ? (
            <EmptyState icon={<Leaf />} title={t.nutrition.empty_title} text={t.nutrition.empty_body} testid="nutrition-empty-state" />
          ) : plan ? (
            <NutritionResult plan={plan} stale={stale} />
          ) : (
            <EmptyState icon={planState === "loading" ? <Loader2 className="spin" /> : <Leaf />} title={t.nutrition.plan.ready_title} text={t.nutrition.plan.ready_body} testid="nutrition-ready-state" />
          )}
        </div>
      </section>
    </Layout>
  );
}

const EMPTY_DETAILS = { ageValue: "", ageUnit: "years", sex: "", weight: "", pregnancy: "", pregnancyStage: "", lactation: "", milk: "" };
const canBreedAt = (d) => { const a = num(d.ageValue); return a === null || a * (d.ageUnit === "years" ? 12 : 1) >= 15; };
const num = (v) => (v === "" || v === null || isNaN(Number(v)) ? null : Number(v));

function buildPayload(animal, breed, d) {
  const female = d.sex === "Female" && canBreedAt(d);
  const pregnant = female && d.pregnancy === "Pregnant";
  const lactating = female && d.lactation === "Lactating";
  return {
    animal_type: animal, breed,
    age_value: num(d.ageValue), age_unit: d.ageUnit,
    sex: d.sex || null, weight_kg: num(d.weight),
    pregnancy: female ? d.pregnancy || null : "Not applicable",

    pregnancy_stage: pregnant ? d.pregnancyStage || null : null,
    lactation: female ? d.lactation || null : "Not applicable",
    milk_litres: lactating ? num(d.milk) : null,
  };
}

function AnimalDetailsForm({ details: d, setDetails }) {
  const { t } = useT();
  const p = t.nutrition.plan;
  const set = (k) => (e) => setDetails((prev) => ({ ...prev, [k]: e.target.value }));
  const setSex = (e) => setDetails((prev) => ({ ...prev, sex: e.target.value, ...(e.target.value !== "Female" ? { pregnancy: "", pregnancyStage: "", lactation: "", milk: "" } : {}) }));
  const canBreed = d.sex === "Female" && canBreedAt(d);
  return (
    <div className="details-grid">
      <label className="field-label">{t.nutrition.age}
        <div className="input-combo">
          <input type="number" min="0" step="any" value={d.ageValue} onChange={set("ageValue")} placeholder={p.age_ph} data-testid="nutrition-age-input" />
          <select value={d.ageUnit} onChange={set("ageUnit")} data-testid="nutrition-age-unit-select">
            <option value="years">{p.years}</option><option value="months">{p.months}</option>
          </select>
        </div>
      </label>
      <label className="field-label">{t.nutrition.sex}
        <select value={d.sex} onChange={setSex} data-testid="nutrition-sex-select">
          <option value="">{t.nutrition.unspecified}</option><option value="Female">{p.female}</option><option value="Male">{p.male}</option>
        </select>
      </label>
      <label className="field-label">{p.weight_kg}
        <input type="number" min="0" step="any" value={d.weight} onChange={set("weight")} placeholder={t.nutrition.weight_ph} data-testid="nutrition-weight-input" />
      </label>
      {canBreed && (
        <label className="field-label">{t.nutrition.pregnancy}
          <select value={d.pregnancy} onChange={set("pregnancy")} data-testid="nutrition-pregnancy-select">
            <option value="">{t.nutrition.unspecified}</option><option value="Pregnant">{t.nutrition.pregnant}</option><option value="Not pregnant">{t.nutrition.not_pregnant}</option>
          </select>
        </label>
      )}
      {canBreed && d.pregnancy === "Pregnant" && (
        <label className="field-label">{p.preg_stage}
          <select value={d.pregnancyStage} onChange={set("pregnancyStage")} data-testid="nutrition-pregnancy-stage-select">
            <option value="">{t.nutrition.unspecified}</option><option value="Early">{p.early}</option><option value="Mid">{p.mid}</option><option value="Late">{p.late}</option>
          </select>
        </label>
      )}
      {canBreed && (
        <label className="field-label">{t.nutrition.lactation}
          <select value={d.lactation} onChange={set("lactation")} data-testid="nutrition-lactation-select">
            <option value="">{t.nutrition.unspecified}</option><option value="Lactating">{t.nutrition.lactating}</option><option value="Not lactating">{t.nutrition.not_lactating}</option>
          </select>
        </label>
      )}
      {canBreed && d.lactation === "Lactating" && (
        <label className="field-label">{p.milk_l}
          <input type="number" min="0" step="any" value={d.milk} onChange={set("milk")} placeholder={p.milk_ph} data-testid="nutrition-milk-input" />
        </label>
      )}
      {d.sex === "Male" && <p className="field-hint wide" data-testid="nutrition-male-note">{p.male_note}</p>}
    </div>
  );
}

const SECTION_KEYS = ["general", "green", "dry", "concentrate", "protein", "energy", "minerals", "vitamins", "water", "special"];

function NutritionResult({ plan, stale }) {
  const { t } = useT();
  const p = t.nutrition.plan;
  const pr = plan.profile;
  const rows = [
    [t.nutrition.animal_type, pr.animal_type === "Cattle" ? t.nutrition.cattle : t.nutrition.buffalo, "type"],
    [t.nutrition.breed, pr.breed, "breed"], [t.nutrition.age, pr.age, "age"], [p.life_stage, pr.life_stage, "stage"],
    [t.nutrition.sex, pr.sex, "sex"], [p.weight_kg, pr.weight, "weight"],
    pr.pregnancy !== null && [t.nutrition.pregnancy, pr.pregnancy, "pregnancy"],
    pr.lactation !== null && [t.nutrition.lactation, pr.lactation, "lactation"],
    pr.milk !== null && [p.milk_l, pr.milk, "milk"],
  ].filter(Boolean);
  return (
    <div className="nutrition-result" data-testid="nutrition-result">
      <div className="result-top">
        <span className="status-pill"><Leaf size={14} /> {p.report}</span>
        <span className="animal-tag">{plan.breed_group}</span>
      </div>
      <h2 className="nutrition-title" data-testid="nutrition-result-title">{pr.breed} — {t.nutrition.guide_title}</h2>
      {stale && <div className="alert" data-testid="nutrition-stale-note"><RefreshCw size={16} />{p.stale}</div>}
      {plan.warnings.length > 0 && <NoteList title={p.warnings} items={plan.warnings} testid="nutrition-warnings" tone="warn" />}

      <h3 className="report-heading">{p.profile}</h3>
      <dl className="profile-grid" data-testid="nutrition-profile">
        {rows.map(([k, v, id]) => <div key={id}><dt>{k}</dt><dd data-testid={`profile-${id}`}>{v}</dd></div>)}
      </dl>

      <h3 className="report-heading">{p.qty}</h3>
      {plan.quantities_available ? (
        <div className="qty-table-wrap"><table className="qty-table" data-testid="nutrition-quantity-table">
          <thead><tr><th>{p.item}</th><th>{p.estimate}</th><th>{p.basis}</th></tr></thead>
          <tbody>{plan.quantities.map((q) => (
            <tr key={q.key} data-testid={`qty-row-${q.key}`}><td>{q.label}</td><td className="qty-value">{q.value}</td><td>{q.basis}</td></tr>
          ))}</tbody>
        </table></div>
      ) : <p className="lead" data-testid="nutrition-no-quantities">{p.qty_none}</p>}

      <div className="nutrition-sections">
        {SECTION_KEYS.map((k) => (
          <div className={`guide-item${k === "general" || k === "special" ? " wide" : ""}`} key={k} data-testid={`nutrition-section-${k}`}>
            <div><h4>{p[`s_${k}`]}</h4><p>{plan.sections[k]}</p></div>
          </div>
        ))}
      </div>

      <NoteList title={p.breed_notes} items={plan.breed_considerations} testid="nutrition-breed-notes" />
      <NoteList title={p.why} items={plan.why} testid="nutrition-why" />
      {plan.missing_info.length > 0 && <NoteList title={p.missing} items={plan.missing_info} testid="nutrition-missing-info" tone="warn" />}

      <div className="guidance-note" data-testid="nutrition-disclaimer">
        <ShieldCheck size={18} />
        <span><strong>{p.disclaimer_title}</strong> {plan.disclaimer}</span>
      </div>
    </div>
  );
}

function NoteList({ title, items, testid, tone }) {
  return (
    <div className={`note-list${tone ? ` ${tone}` : ""}`} data-testid={testid}>
      <h3 className="report-heading">{title}</h3>
      <ul>{items.map((x, i) => <li key={i}>{x}</li>)}</ul>
    </div>
  );
}

/* ----------------------------- Veterinarians ----------------------------- */
function Veterinarians() {
  const { t } = useT();
  const [state, setState] = useState("idle"); // idle | requesting | searching | results | empty | denied | unavailable | failure
  const [results, setResults] = useState([]);
  const [center, setCenter] = useState(null);
  const [expandedNotice, setExpandedNotice] = useState(false);
  const [query, setQuery] = useState("");
  const [error, setError] = useState("");
  const [errorCode, setErrorCode] = useState("");
  const [meta, setMeta] = useState({ label: null, partial: false });
  const [source, setSource] = useState(null);
  const lastRequest = useRef(null);

  const search = useCallback(async (payload) => {
    lastRequest.current = payload;
    setState("searching"); setError(""); setErrorCode(""); setExpandedNotice(false);
    try {
      const { data } = await axios.post(`${API}/veterinarians/search`, payload);
      setResults(data.results || []);
      setCenter(data.center || null);
      setExpandedNotice(!!data.expanded);
      setMeta({ label: data.location_label || null, partial: !!data.partial_source, source: data.source, googleMessage: data.google_message });
      setState(data.results?.length ? "results" : "empty");
    } catch (e) {
      setState("failure");
      const detail = e.response?.data?.detail;
      setCenter(null);
      if (!e.response) { setErrorCode("network"); setError(t.vet.network_body); return; }
      const code = detail?.code || (e.response.status === 503 ? "geocoding_unavailable" : e.response.status === 404 ? "location_not_found" : e.response.status === 400 ? "invalid_input" : "vet_search_unavailable");
      setErrorCode(code);
      setError(detail?.message || (code === "geocoding_unavailable" ? t.vet.geo_body : t.vet.failure_body));
    }
  }, [t]);

  const locate = useCallback(() => {
    if (!navigator.geolocation) { setState("unavailable"); return; }
    setState("requesting"); setError("");
    navigator.geolocation.getCurrentPosition(
      (p) => { setSource("gps"); search({ lat: p.coords.latitude, lon: p.coords.longitude }); },
      (err) => { setState(err.code === 1 ? "denied" : "unavailable"); },
      { enableHighAccuracy: true, timeout: 12000, maximumAge: 60000 }
    );
  }, [search]);

  const retry = () => { if (lastRequest.current) search(lastRequest.current); };

  const submitManual = () => { const q = query.trim(); if (q) { setSource("manual"); search({ query: q }); } };

  const mapUrl = center
    ? `https://www.openstreetmap.org/export/embed.html?bbox=${center.lon - 0.05}%2C${center.lat - 0.05}%2C${center.lon + 0.05}%2C${center.lat + 0.05}&layer=mapnik&marker=${center.lat}%2C${center.lon}`
    : null;

  return (
    <Layout>
      <PageIntro
        eyebrow={t.vet.intro_eyebrow}
        title={<>{t.vet.intro_title_a}<br /><em>{t.vet.intro_title_b}</em></>}
        text={t.vet.intro_body}
      />
      <section className="tool-section vet-layout">
        <div className="panel vet-search">
          <div className="panel-kicker"><span>01</span> {t.vet.step1.toUpperCase()}</div>
          <div className="location-card">
            <span className="location-icon"><Compass /></span>
            <div>
              <strong>
                {state === "requesting" ? t.vet.requesting :
                 state === "denied" || state === "unavailable" ? t.vet.use_current :
                 center && source === "gps" ? t.vet.granted : t.vet.use_current}
              </strong>
              <p>
                {state === "denied" ? t.vet.denied_help :
                 state === "unavailable" ? t.vet.unavailable :
                 t.vet.help_text}
              </p>
            </div>
            <button className="icon-button" onClick={locate} data-testid="request-location-button" aria-label={t.vet.use_current}>
              <MapPin size={18} />
            </button>
          </div>
          {center && source === "gps" && state === "results" && (
            <button type="button" className="refresh-link" onClick={locate} data-testid="refresh-location-button">
              <RefreshCw size={14} /> {t.vet.refresh}
            </button>
          )}
          <div className="or-divider"><span>{t.vet.or_search}</span></div>
          <div className="manual-search">
            <Search size={18} />
            <input
              value={query}
              onChange={(e) => setQuery(e.target.value)}
              onKeyDown={(e) => e.key === "Enter" && submitManual()}
              placeholder={t.vet.manual_ph2}
              data-testid="manual-location-input"
              maxLength={80}
            />
            <button onClick={submitManual} data-testid="manual-location-search-button">{t.vet.manual_search}</button>
          </div>
          {(state === "denied" || state === "unavailable") && (
            <div className="alert error" data-testid="vet-location-alert">
              <CircleAlert size={17} />{state === "denied" ? t.vet.location_denied_alert : t.vet.unavailable}
            </div>
          )}
          <div className="map-holder" data-testid="map-container">
            {mapUrl ? (
              <iframe
                title={t.vet.map_title}
                src={mapUrl}
                className="map-frame"
                data-testid="vet-map-frame"
                loading="lazy"
              />
            ) : (
              <div className="map-placeholder">
                <div className="map-grid" />
                <span className="map-pin"><MapPin size={22} /></span>
                <div><strong>{t.vet.map_title}</strong><small>{t.vet.map_body}</small></div>
              </div>
            )}
          </div>
        </div>

        <div className="panel vet-results">
          <div className="panel-kicker"><span>02</span> {t.vet.step2.toUpperCase()}</div>
          {state === "searching" || state === "requesting" ? (
            <EmptyState icon={<Loader2 className="spin" />} title={t.vet.searching_title} text={t.vet.searching_body} testid="vet-searching-state" />
          ) : state === "empty" ? (
            <EmptyState icon={<MapPin />} title={t.vet.empty_title} text={meta.label ? `${t.vet.showing_near} ${meta.label}. ${t.vet.empty_body}` : t.vet.empty_body} testid="vet-empty-state" />
          ) : state === "failure" ? (
            <div>
              <EmptyState icon={<CircleAlert />} title={t.vet[`err_${errorCode}`] || t.vet.failure_title} text={error || t.vet.failure_body} testid={`vet-failure-state`} />
              <span className="sr-only" data-testid="vet-error-code">{errorCode}</span>
              {lastRequest.current && !["invalid_input", "location_not_found"].includes(errorCode) && (
                <button className="button outline try-again" onClick={retry} data-testid="vet-try-again-button">
                  <RefreshCw size={15} /> {t.vet.try_again}
                </button>
              )}
            </div>
          ) : state === "idle" || state === "denied" || state === "unavailable" ? (
            <EmptyState icon={<MapPin />} title={t.vet.idle_title} text={t.vet.idle_body} testid="vet-idle-state" />
          ) : (
            <div>
              {meta.label && <div className="notice" data-testid="vet-location-label">{t.vet.showing_near} <strong>{meta.label}</strong></div>}
              {expandedNotice && <div className="notice" data-testid="vet-expanded-notice">{t.vet.expanded_notice}</div>}
              {meta.partial && <div className="notice" data-testid="vet-partial-notice">{t.vet.partial_note}</div>}
              <div className="notice" data-testid="vet-source-notice">
                {meta.source === "google" ? t.vet.source_google : t.vet.source_osm}
                {meta.source !== "google" && meta.googleMessage && <> {t.vet.google_fallback_reason} {meta.googleMessage}</>}
              </div>
              <div className="vet-list" data-testid="vet-results-list">
                {results.map((v) => <VetCard key={v.id} vet={v} />)}
              </div>
              <p className="data-source">{t.vet.data_source}</p>
            </div>
          )}
        </div>
      </section>
    </Layout>
  );
}

function VetCard({ vet }) {
  const { t } = useT();
  const NA = t.recognition.info_na;
  return (
    <article className="vet-card" data-testid={`vet-result-${vet.id}`}>
      <div className="vet-card-head">
        <span className="vet-marker"><MapPin size={17} /></span>
        <div>
          <h3>{vet.name}</h3>
          <span className="distance">{vet.distance_km} {t.vet.distance_away}</span>
        </div>
      </div>
      <p className="vet-address">{vet.address && vet.address !== "Information not available" ? vet.address : t.vet.address_na}</p>
      {vet.opening_hours && <p className="vet-meta"><span>{t.vet.hours}</span> {vet.opening_hours}</p>}
      {vet.phone && <p className="vet-meta"><span>{t.vet.phone}</span> {vet.phone}</p>}
      {vet.rating != null && <p className="vet-meta" data-testid={`vet-rating-${vet.id}`}><span>{t.vet.rating}</span> {vet.rating} ★{vet.rating_count ? ` (${vet.rating_count})` : ""}</p>}
      <div className="vet-actions">
        {vet.phone ? (
          <a href={`tel:${vet.phone.replace(/[^\d+]/g, "")}`} className="button small outline" data-testid={`vet-call-${vet.id}`}>
            <Phone size={15} /> {t.vet.call}
          </a>
        ) : (
          <span className="unavailable-label">{t.vet.phone_na}</span>
        )}
        <a href={vet.directions_url} target="_blank" rel="noreferrer" className="button small primary" data-testid={`vet-directions-${vet.id}`}>
          <Compass size={15} /> {t.vet.directions}
        </a>
      </div>
    </article>
  );
}

/* ----------------------------- Admin ----------------------------- */
const ADMIN_KEY = "fw_admin_token";
const EMPTY_BREED = {
  name: "", animal_type: "Cattle", origin: "", description: "",
  physical_characteristics: "", expected_lifespan: "", average_milk_production: "",
  market_price_range: "", general_uses: "", image: "", nutrition_reference: "General nutrition guidance."
};

function Admin() {
  const { t } = useT();
  const [token, setToken] = useState(() => localStorage.getItem(ADMIN_KEY) || "");
  const [authed, setAuthed] = useState(false);
  const [checking, setChecking] = useState(!!token);
  const [signInError, setSignInError] = useState("");
  const [pendingToken, setPendingToken] = useState("");

  useEffect(() => {
    if (!token) { setChecking(false); return; }
    axios.post(`${API}/admin/verify`, {}, { headers: { "X-Admin-Token": token } })
      .then(() => setAuthed(true))
      .catch(() => { setAuthed(false); localStorage.removeItem(ADMIN_KEY); setToken(""); })
      .finally(() => setChecking(false));
  }, [token]);

  const signIn = async (e) => {
    e.preventDefault();
    setSignInError("");
    try {
      await axios.post(`${API}/admin/verify`, {}, { headers: { "X-Admin-Token": pendingToken } });
      localStorage.setItem(ADMIN_KEY, pendingToken);
      setToken(pendingToken); setAuthed(true); setPendingToken("");
    } catch {
      setSignInError(t.admin.invalid_token);
    }
  };

  const signOut = () => { localStorage.removeItem(ADMIN_KEY); setToken(""); setAuthed(false); };

  return (
    <Layout>
      <PageIntro eyebrow="Admin" title={<>{t.admin.title}</>} text={t.admin.subtitle} />
      <section className="tool-section admin-layout">
        {checking ? (
          <div className="panel admin-panel"><EmptyState icon={<Loader2 className="spin" />} title="…" text="" testid="admin-checking" /></div>
        ) : !authed ? (
          <div className="panel admin-panel admin-signin">
            <form onSubmit={signIn}>
              <label className="field-label">
                {t.admin.token_label}
                <input
                  type="password"
                  value={pendingToken}
                  onChange={(e) => setPendingToken(e.target.value)}
                  placeholder={t.admin.token_ph}
                  data-testid="admin-token-input"
                  autoFocus
                />
              </label>
              {signInError && <div className="alert error" data-testid="admin-signin-error"><CircleAlert size={17} />{signInError}</div>}
              <button type="submit" className="button primary full" data-testid="admin-signin-button">
                {t.admin.signin}
              </button>
            </form>
          </div>
        ) : (
          <AdminDashboard token={token} onSignOut={signOut} />
        )}
      </section>
    </Layout>
  );
}

function AdminDashboard({ token, onSignOut }) {
  const { t } = useT();
  const [breeds, setBreeds] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [flash, setFlash] = useState("");
  const [editing, setEditing] = useState(null); // breed object or "new" or null

  const auth = useMemo(() => ({ headers: { "X-Admin-Token": token } }), [token]);

  const load = useCallback(async () => {
    setLoading(true); setError("");
    try {
      const { data } = await axios.get(`${API}/breeds`);
      setBreeds(data);
    } catch {
      setError(t.admin.load_error);
    } finally { setLoading(false); }
  }, [t]);

  useEffect(() => { load(); }, [load]);

  const startAdd = () => setEditing({ ...EMPTY_BREED });
  const startEdit = (b) => setEditing({ ...b });
  const cancelEdit = () => setEditing(null);

  const save = async (form) => {
    if (!form.name.trim()) { throw new Error(t.admin.required); }
    if (form.id) {
      await axios.put(`${API}/admin/breeds/${form.id}`, form, auth);
    } else {
      await axios.post(`${API}/admin/breeds`, form, auth);
    }
    setEditing(null);
    setFlash(t.admin.saved);
    load();
  };

  const remove = async (b) => {
    if (!window.confirm(t.admin.confirm_delete)) return;
    try {
      await axios.delete(`${API}/admin/breeds/${b.id}`, auth);
      setFlash(t.admin.deleted); load();
    } catch (e) {
      setError(e.response?.data?.detail || t.admin.delete_error);
    }
  };

  useEffect(() => { if (!flash) return; const id = setTimeout(() => setFlash(""), 2500); return () => clearTimeout(id); }, [flash]);

  return (
    <div className="admin-shell">
      <div className="admin-toolbar">
        <div>
          <div className="panel-kicker"><span>01</span> BREED MANAGEMENT</div>
          <p className="admin-hint">{t.admin.subtitle}</p>
        </div>
        <div className="admin-toolbar-actions">
          <button type="button" className="button primary" onClick={startAdd} data-testid="admin-add-breed-button">
            <Plus size={16} /> {t.admin.add_breed}
          </button>
          <button type="button" className="button outline" onClick={onSignOut} data-testid="admin-signout-button">
            <LogOut size={15} /> {t.admin.signout}
          </button>
        </div>
      </div>
      {flash && <div className="alert success" data-testid="admin-flash"><CheckCircle2 size={17} />{flash}</div>}
      {error && <div className="alert error" data-testid="admin-error"><CircleAlert size={17} />{error}</div>}

      {editing && <AdminEditor initial={editing} onCancel={cancelEdit} onSave={save} />}

      <div className="admin-list">
        {loading ? (
          <EmptyState icon={<Loader2 className="spin" />} title="…" text="" testid="admin-loading" />
        ) : (
          breeds.map((b) => (
            <article key={b.id} className="admin-row" data-testid={`admin-breed-row-${b.id}`}>
              <div className="admin-row-image">
                {b.image ? <img src={b.image} alt={b.name} /> : <span className="placeholder-thumb"><Beef size={22} /></span>}
              </div>
              <div className="admin-row-body">
                <div className="admin-row-header">
                  <h3>{b.name}</h3>
                  <span className={`animal-tag ${b.animal_type.toLowerCase()}`}>{b.animal_type}</span>
                </div>
                <p>{b.description}</p>
                <span className="admin-row-meta">{b.origin}</span>
              </div>
              <div className="admin-row-actions">
                <button type="button" className="icon-btn" onClick={() => startEdit(b)} data-testid={`admin-edit-${b.id}`}><Pencil size={15} /></button>
                <button type="button" className="icon-btn danger" onClick={() => remove(b)} data-testid={`admin-delete-${b.id}`}><Trash2 size={15} /></button>
              </div>
            </article>
          ))
        )}
      </div>
    </div>
  );
}

function AdminEditor({ initial, onCancel, onSave }) {
  const { t } = useT();
  const [form, setForm] = useState(initial);
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState("");
  const set = (k) => (e) => setForm({ ...form, [k]: e.target.value });

  const submit = async (e) => {
    e.preventDefault();
    setError(""); setSaving(true);
    try { await onSave(form); }
    catch (err) { setError(err.response?.data?.detail || err.message || t.admin.save_error); }
    finally { setSaving(false); }
  };

  return (
    <form className="admin-editor" onSubmit={submit} data-testid="admin-editor">
      <h3>{form.id ? t.admin.edit_breed : t.admin.add_breed}</h3>
      <div className="editor-grid">
        <label className="field-label">{t.admin.fields.name}<input required value={form.name} onChange={set("name")} data-testid="admin-field-name" /></label>
        <label className="field-label">{t.admin.fields.animal_type}
          <select value={form.animal_type} onChange={set("animal_type")} data-testid="admin-field-animal-type">
            <option value="Cattle">Cattle</option>
            <option value="Buffalo">Buffalo</option>
          </select>
        </label>
        <label className="field-label">{t.admin.fields.origin}<input value={form.origin} onChange={set("origin")} data-testid="admin-field-origin" /></label>
        <label className="field-label">{t.admin.fields.expected_lifespan}<input value={form.expected_lifespan} onChange={set("expected_lifespan")} data-testid="admin-field-lifespan" /></label>
        <label className="field-label">{t.admin.fields.average_milk_production}<input value={form.average_milk_production} onChange={set("average_milk_production")} data-testid="admin-field-milk" /></label>
        <label className="field-label">{t.admin.fields.market_price_range}<input value={form.market_price_range} onChange={set("market_price_range")} data-testid="admin-field-price" /></label>
        <label className="field-label wide">{t.admin.fields.general_uses}<input value={form.general_uses} onChange={set("general_uses")} data-testid="admin-field-uses" /></label>
        <label className="field-label wide">{t.admin.fields.image}<input value={form.image} onChange={set("image")} placeholder="https://…" data-testid="admin-field-image" /></label>
        <label className="field-label wide">{t.admin.fields.physical_characteristics}<textarea rows={2} value={form.physical_characteristics} onChange={set("physical_characteristics")} data-testid="admin-field-characteristics" /></label>
        <label className="field-label wide">{t.admin.fields.description}<textarea rows={3} value={form.description} onChange={set("description")} data-testid="admin-field-description" /></label>
        <label className="field-label wide">{t.admin.fields.nutrition_reference}<textarea rows={2} value={form.nutrition_reference} onChange={set("nutrition_reference")} data-testid="admin-field-nutrition" /></label>
      </div>
      {error && <div className="alert error" data-testid="admin-editor-error"><CircleAlert size={17} />{error}</div>}
      <div className="editor-actions">
        <button type="button" className="button outline" onClick={onCancel} data-testid="admin-cancel-button">{t.admin.cancel}</button>
        <button type="submit" className="button primary" disabled={saving} data-testid="admin-save-button">
          {saving ? <Loader2 className="spin" size={16} /> : <CheckCircle2 size={16} />} {t.admin.save}
        </button>
      </div>
    </form>
  );
}

/* ----------------------------- App ----------------------------- */
function App() {
  return (
    <I18nProvider>
      <BrowserRouter>
        <Routes>
          <Route path="/" element={<Home />} />
          <Route path="/breed-recognition" element={<BreedRecognition />} />
          <Route path="/nutrition" element={<Nutrition />} />
          <Route path="/veterinarians" element={<Veterinarians />} />
          <Route path="/vaccinations" element={<Vaccinations />} />
          <Route path="/my-animals" element={<MyAnimals />} />
          <Route path="/admin" element={<Admin />} />
          <Route path="*" element={<Home />} />
        </Routes>
      </BrowserRouter>
      <Toaster position="top-center" richColors closeButton />
    </I18nProvider>
  );
}

export default App;
