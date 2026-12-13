import { studyAction } from "./client";
import { LETTERS, pickVideo, type Question, type Solution, type State } from "./api";
import { useCallback, useEffect, useRef, useState } from "react";
import { QuestionBody, AnswerChoices, SolutionPanel } from "./QuestionView";
import { FigureView } from "./Figure";
import * as I from "./Icons";
import { Rich } from "./Rich";

type Miss = { n: number; id: string; archetype: string; topic: string; choice: number; correctIndex: number; worked: string; mistake: string | null;
  solution: Solution; lever: number; video: string | null; videoDark?: string | null };
type Bucket = { n: number; correct: number };
type Results = { score: number; total: number; unanswered?: number; elapsedS: number; topics: (Bucket & { topic: string; name: string; num: number })[];
  levers: (Bucket & { lever: number; name: string })[]; kinds: { standard: Bucket; twisted: Bucket }; misses: Miss[] };
type Exam = {
  id: string; startedAt: number; durationS: number; submitted: boolean; questions: Question[];
  answers: Record<string, number>; flags: string[]; mix: Record<string, number>; unfilled: { seat: number; slot: string; num: number; name: string }[]; results?: Results;
};
type Hist = { id: string; startedAt: number; score: number };

const hms = (s: number) => {
  s = Math.max(0, Math.floor(s));
  return `${Math.floor(s / 3600)}:${String(Math.floor((s % 3600) / 60)).padStart(2, "0")}:${String(s % 60).padStart(2, "0")}`;
};

const MOCK_KEY = "phys172-final:mockSetup";
const MULTS = [1, 1.25, 1.5, 2];
function loadSetup(): { n: number; mult: number } {
  try {
    const v = JSON.parse(localStorage.getItem(MOCK_KEY) ?? "");
    if (v.n >= 5 && v.n <= 30 && MULTS.includes(v.mult)) return v;
  } catch { /* none saved */ }
  return { n: 30, mult: 1.0 };
}

export default function Mock({ onExit }: { onExit: () => void }) {
  const [exam, setExam] = useState<Exam | null>(null);
  const [hist, setHist] = useState<Hist[]>([]);
  const [i, setI] = useState(0);
  const [now, setNow] = useState(Date.now() / 1000);
  const [confirm, setConfirm] = useState(false);
  const [busy, setBusy] = useState(false);
  const [err, setErr] = useState<string | null>(null);
  const [setup, setSetup] = useState(loadSetup);
  const plannedS = setup.n * 240 * setup.mult; // 4 min a question on the final (30 in 2:00:00), times extended time
  useEffect(() => { try { localStorage.setItem(MOCK_KEY, JSON.stringify(setup)); } catch { /* storage blocked */ } }, [setup]);
  const submitting = useRef(false);
  const [saveStatus, setSaveStatus] = useState<"saving" | "saved" | "error" | null>(null);
  const saveVersion = useRef(0);
  const pendingSave = useRef<Promise<unknown>>(Promise.resolve());
  const draft = useRef<Exam | null>(null);

  const refreshHistory = () => studyAction<{ exam: Exam | null; history: Hist[] }>("mockCurrent");
  const openExam = (ex: Exam | null) => {
    draft.current = ex;
    setExam(ex);
    setI(0);
  };

  useEffect(() => {
    refreshHistory().then((d) => { openExam(d.exam); setHist(d.history); }).catch((e) => setErr(String(e)));
  }, []);
  useEffect(() => {
    const t = setInterval(() => setNow(Date.now() / 1000), 1000);
    return () => clearInterval(t);
  }, []);

  const start = async () => {
    setBusy(true);
    try { openExam(await studyAction<Exam>("mockStart", setup)); } catch (e) { setErr(String(e)); }
    setBusy(false);
  };

  const persist = useCallback((ex: Exam) => {
    const version = ++saveVersion.current;
    setSaveStatus("saving");
    pendingSave.current = pendingSave.current.then(async () => {
      try {
        await studyAction("mockSave", { id: ex.id, answers: ex.answers, flags: ex.flags });
        if (version === saveVersion.current) setSaveStatus("saved");
      } catch (error) {
        if (version === saveVersion.current) setSaveStatus("error");
        setErr(String(error));
      }
    });
  }, []);

  const submit = useCallback(async () => {
    const current = draft.current;
    if (!current || current.submitted || submitting.current) return;
    submitting.current = true;
    setBusy(true);
    try {
      await pendingSave.current;
      const out = await studyAction<Exam & { state: State }>("mockSubmit", { id: current.id, answers: current.answers, flags: current.flags });
      openExam(out);
      refreshHistory().then((d) => setHist(d.history)).catch((e) => setErr(String(e)));
      window.scrollTo(0, 0);
    } catch (e) { setErr(String(e)); }
    setBusy(false);
    setConfirm(false);
    submitting.current = false;
  }, []);

  const left = exam && !exam.submitted ? exam.startedAt + exam.durationS - now : null;
  useEffect(() => { if (left !== null && left <= 0) submit(); }, [left, submit]);

  const updateDraft = useCallback((change: (ex: Exam, id: string) => Exam) => {
    const current = draft.current;
    if (!current || current.submitted || submitting.current) return;
    const next = change(current, current.questions[i].id);
    draft.current = next;
    setExam(next);
    persist(next);
  }, [i, persist]);

  const choose = useCallback((k: number) => updateDraft((ex, id) => ({
    ...ex, answers: { ...ex.answers, [id]: k },
  })), [updateDraft]);
  const flag = useCallback(() => updateDraft((ex, id) => ({
    ...ex, flags: ex.flags.includes(id) ? ex.flags.filter((f) => f !== id) : [...ex.flags, id],
  })), [updateDraft]);

  const viewPast = async (id: string) => {
    setBusy(true);
    setErr(null);
    try {
      openExam(await studyAction<Exam>("mockView", id));
    } catch (e) {
      setErr(String(e));
    } finally {
      setBusy(false);
    }
  };

  useEffect(() => {
    const h = (e: KeyboardEvent) => {
      if (!exam || exam.submitted || e.metaKey || e.ctrlKey || (e.target as HTMLElement)?.tagName === "INPUT") return;
      const k = e.key.toLowerCase();
      const idx = "12345".indexOf(k) >= 0 && k.length === 1 ? +k - 1 : k.length === 1 ? "abcde".indexOf(k) : -1;
      if (idx >= 0) { e.preventDefault(); choose(idx); }
      else if (k === "n" || k === "arrowright") setI((x) => Math.min(exam.questions.length - 1, x + 1));
      else if (k === "p" || k === "arrowleft") setI((x) => Math.max(0, x - 1));
      else if (k === "g") flag();
    };
    window.addEventListener("keydown", h);
    return () => window.removeEventListener("keydown", h);
  }, [exam, choose, flag]);

  const header = (
    <header className="hdr">
      <div className="brand">
        <I.Logo />
        <div className="brand-txt">
          <span className="mono-label">PHYS 172 · Mock final</span>
          <span className="brand-name">{exam?.submitted ? "Results" : exam ? `Question ${i + 1} of ${exam.questions.length}` : `${setup.n} questions · ${hms(plannedS)}`}</span>
        </div>
      </div>
      <div className="hdr-right">
        {left !== null && <span className={`pill ${left < 600 ? "warn" : ""}`} title="Time left">{hms(left)}</span>}
        {exam && !exam.submitted && <span className="pill">{Object.keys(exam.answers).length}/{exam.questions.length} answered</span>}
        {exam && !exam.submitted && saveStatus && <span role="status" className="mono-label">
          {saveStatus === "saving" ? "Saving answers…" : saveStatus === "saved" ? "Answers saved" : "Answers could not save"}
        </span>}
        {exam && !exam.submitted && <button className="btn primary" type="button" disabled={busy} onClick={() => setConfirm(true)}>Submit exam</button>}
        <button className="btn secondary" type="button" onClick={async () => { await pendingSave.current; onExit(); }}>Back to drill</button>
      </div>
    </header>
  );

  if (!exam) {
    return (
      <div className="wrap">
        {header}
        {err && <div className="fb no"><span className="fb-title"><I.Cross />{err}</span></div>}
        <main className="mock-intro">
          <p className="stem">{setup.n} questions, five choices each, {hms(plannedS)} on the clock, a non-graphing calculator is allowed, and feedback appears after you submit.</p>
          <div className="mock-setup">
            <label>
              <span className="mono-label">Questions: {setup.n}</span>
              <input type="range" min={5} max={30} step={1} value={setup.n} onChange={(e) => setSetup({ ...setup, n: Number(e.target.value) })} />
            </label>
            <label>
              <span className="mono-label">Time</span>
              <select value={setup.mult} onChange={(e) => setSetup({ ...setup, mult: Number(e.target.value) })}>
                {MULTS.map((m) => <option key={m} value={m}>{m === 1 ? "Standard (4 min / question)" : `${m}× time (${4 * m} min / question)`}</option>)}
              </select>
            </label>
          </div>
          <ul className="mock-rules">
            <li>One question per blueprint slot, in exam order, so each part of the course gets about its share of the final.
              A shorter mock takes evenly spread seats from that list and keeps the same order and mix.</li>
            <li>Most seats can draw a variation. Variations seen on more past finals receive more weight.</li>
            <li>Keys: 1–5 / A–E choose · N / → next · P / ← back · G flag.</li>
            <li>Results break down by slot and by twist lever, and update your drill weights.</li>
          </ul>
          <button className="btn primary" type="button" disabled={busy} onClick={start}>Start mock final</button>
          {hist.length > 0 && (
            <div className="mock-hist">
              <span className="mono-label">Past mocks</span>
              {hist.map((h) => <button key={h.id} className="btn secondary" type="button" disabled={busy} onClick={() => viewPast(h.id)}>{new Date(h.startedAt * 1000).toLocaleDateString()} · {Math.round(h.score * 100)}%</button>)}
            </div>
          )}
          {hist.length > 0 && <HistChart hist={hist} />}
        </main>
      </div>
    );
  }

  if (exam.submitted && exam.results) return <ResultsView exam={exam} header={header} onAgain={() => openExam(null)} />;

  const q = exam.questions[i];
  const chosen = exam.answers[q.id];
  const unanswered = exam.questions.length - Object.keys(exam.answers).length;
  return (
    <div className="wrap">
      {header}
      {err && <div className="fb no"><span className="fb-title"><I.Cross />{err}</span></div>}
      {exam.unfilled.length > 0 && <p className="mock-note mono-label">Not built yet ({exam.unfilled.length} seats): {exam.unfilled.map((u) => `Q${u.seat} ${u.slot}`).join(" · ")}</p>}
      <nav className="navgrid" aria-label="Question navigator">
        {exam.questions.map((x, k) => (
          <button key={x.id} type="button" onClick={() => setI(k)} aria-label={`Question ${k + 1}`}
            className={`nav-sq ${exam.answers[x.id] !== undefined ? "ans" : ""} ${exam.flags.includes(x.id) ? "flag" : ""} ${k === i ? "cur" : ""}`}>{k + 1}</button>
        ))}
      </nav>
      {confirm && (
        <div className="fb no confirm">
          <span className="fb-title">{unanswered ? `${unanswered} unanswered — they count as wrong.` : "Submit your answers?"} {exam.flags.length ? `${exam.flags.length} flagged.` : ""}</span>
          <span className="confirm-btns">
            <button className="btn primary" type="button" disabled={busy} onClick={submit}>Submit now</button>
            <button className="btn secondary" type="button" onClick={() => setConfirm(false)}>Keep working</button>
          </span>
        </div>
      )}
      <main className="main">
        <section className="col">
          <div className="qhead">
            <span className="qnum">{String(i + 1).padStart(2, "0")}</span>
            <span className="qmeta"><span className="mono-label">PHYS 172 final · topic shown in the results</span></span>
          </div>
          <QuestionBody question={q} />
          <AnswerChoices question={q} selected={chosen} onSelect={choose} />
          <div className="actions">
            <button className="btn secondary" type="button" disabled={i === 0} onClick={() => setI(i - 1)}>Back</button>
            <button className={`btn secondary ${exam.flags.includes(q.id) ? "flagged" : ""}`} type="button" onClick={flag}>{exam.flags.includes(q.id) ? "Unflag" : "Flag"}</button>
            {i < exam.questions.length - 1
              ? <button className="btn primary" type="button" onClick={() => setI(i + 1)}>Next<I.Arrow /></button>
              : <button className="btn primary" type="button" onClick={() => setConfirm(true)}>Review & submit</button>}
          </div>
        </section>
        {q.figure && <aside className="col">
          <span className="mono-label">Fig. {i + 1}</span>
          <figure className="fig"><FigureView fig={q.figure} /></figure>
        </aside>}
      </main>
    </div>
  );
}

function Bars({ label, rows }: { label: string; rows: { key: string; name: string; n: number; correct: number }[] }) {
  return (
    <section className="topic-bars">
      <span className="mono-label">{label}</span>
      {rows.map((t) => (
        <div key={t.key} className="tbar">
          <span className="tname">{t.name}</span>
          <span className="track"><span className="fill" style={{ width: `${(t.correct / Math.max(1, t.n)) * 100}%` }} /></span>
          <span className="mono-label">{t.correct}/{t.n}</span>
        </div>
      ))}
    </section>
  );
}

function ResultsView({ exam, header, onAgain }: { exam: Exam; header: React.ReactNode; onAgain: () => void }) {
  const r = exam.results!;
  const [open, setOpen] = useState<string | null>(null);
  const pct = Math.round((r.score / r.total) * 100);
  const unanswered = r.unanswered ?? r.misses.filter((m) => m.choice === -1).length;
  return (
    <div className="wrap">
      {header}
      <main className="mock-results">
        <section className="score-card">
          <span className="mono-label">Score</span>
          <span className="score-big">{r.score}<small>/{r.total}</small></span>
          <span className="mono-label">{pct}% · {Math.round(r.elapsedS / 60)} min</span>
          <span className="mono-label">Standard {r.kinds.standard.correct}/{r.kinds.standard.n} · Twisted {r.kinds.twisted.correct}/{r.kinds.twisted.n}</span>
          <button className="btn primary" type="button" onClick={onAgain}>New mock final</button>
        </section>
        <div className="bars-col">
          <Bars label="By twist lever" rows={r.levers.map((l) => ({ key: String(l.lever), name: l.lever ? `L${l.lever} · ${l.name}` : "Standard", n: l.n, correct: l.correct }))} />
          <Bars label="By slot" rows={r.topics.map((t) => ({ key: t.topic, name: `${t.num} · ${t.name}`, n: t.n, correct: t.correct }))} />
        </div>
        <section className="misses">
          <span className="mono-label">Misses ({r.misses.length - unanswered}) · Unanswered ({unanswered})</span>
          {r.misses.map((m) => {
            const q = exam.questions.find((x) => x.id === m.id)!;
            return (
              <article key={m.id} className="miss">
                <div className="miss-head">
                  <span className="qnum small">{String(m.n).padStart(2, "0")}</span>
                  <span className="mono-label">{q.topicName} · {q.archetypeName}</span>
                  {m.lever > 0 && <span className="mono-label lever-tag">L{m.lever} · {q.leverName}</span>}
                  {m.video && <button className="btn secondary" type="button" onClick={() => setOpen(open === m.id ? null : m.id)}><I.Video />{open === m.id ? "Hide video" : "Watch video"}</button>}
                </div>
                <QuestionBody question={q} compact />
                {q.figure && <FigureView fig={q.figure} />}
                <p className="miss-line">
                  {m.choice >= 0 ? <>You chose <b>{LETTERS[m.choice]}</b>{!q.optionFigs && <> <Rich text={q.options[m.choice]} /></>} · </> : <>Not answered · </>}
                  correct <b className="ok">{LETTERS[m.correctIndex]}</b>{!q.optionFigs && <> <Rich text={q.options[m.correctIndex]} /></>}
                </p>
                {m.mistake && m.mistake !== "not answered" && <span className="mistake"><Rich text={m.mistake} /></span>}
                <SolutionPanel res={{ solution: m.solution, worked: m.worked, choice: m.choice }} open={false} />
                {open === m.id && m.video && <video className="miss-video" src={pickVideo(m)!} controls autoPlay muted playsInline />}
              </article>
            );
          })}
        </section>
      </main>
    </div>
  );
}

/** Score per submitted mock, oldest on the left. */
function HistChart({ hist }: { hist: Hist[] }) {
  const pts = [...hist].reverse();
  const W = 560, H = 180, L = 40, R = 16, T = 14, B = 28;
  const x = (i: number) => (pts.length === 1 ? (L + W - R) / 2 : L + (i * (W - L - R)) / (pts.length - 1));
  const y = (v: number) => T + (1 - v) * (H - T - B);
  const line = pts.map((p, i) => `${i ? "L" : "M"}${x(i)} ${y(p.score)}`).join(" ");
  return (
    <figure className="mock-chart">
      <figcaption className="mono-label">Mock scores over time</figcaption>
      <svg viewBox={`0 0 ${W} ${H}`} role="img" aria-label={`Mock scores: ${pts.map((p) => Math.round(p.score * 100) + "%").join(", ")}`}>
        {[0, 0.25, 0.5, 0.75, 1].map((v) => (
          <g key={v}>
            <line x1={L} x2={W - R} y1={y(v)} y2={y(v)} style={{ stroke: "var(--rule)" }} strokeWidth={v === 0 ? 1.5 : 1} strokeDasharray={v === 0 ? undefined : "3 4"} />
            <text x={L - 8} y={y(v) + 4} textAnchor="end" className="mock-chart-tick">{v * 100}%</text>
          </g>
        ))}
        <path d={line} fill="none" style={{ stroke: "var(--given)" }} strokeWidth="2.5" strokeLinejoin="round" />
        {pts.map((p, i) => (
          <g key={p.id}>
            <circle cx={x(i)} cy={y(p.score)} r="4.5" style={{ fill: "var(--panel)", stroke: "var(--given)" }} strokeWidth="2.5">
              <title>{new Date(p.startedAt * 1000).toLocaleString()}: {Math.round(p.score * 100)}%</title>
            </circle>
            <text x={x(i)} y={H - 8} textAnchor="middle" className="mock-chart-tick">#{i + 1}</text>
          </g>
        ))}
      </svg>
    </figure>
  );
}
