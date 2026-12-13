import { useCallback, useEffect, useRef, useState } from "react";
import { api, type Arch, type HistoryEntry, type Lever, type Question, type Result, type StudyOrder, type State, type Topic, pickVideo } from "./api";
import { QuestionBody, AnswerChoices, SolutionPanel } from "./QuestionView";
import { FigureView } from "./Figure";
import * as I from "./Icons";
import { Rich } from "./Rich";

const PERIOD_LABEL: Record<number, string> = { 1: "Module 1 · Exam 1", 2: "Module 2 · Exam 2", 3: "Module 3 · Exam 3 + final" };
const ORDER_LABEL = { exam: "Exam review", study: "Easiest first", weakest: "Weakest first" };
const THEME_KEY = "phys172-final:theme";

function useTheme() {
  const [theme, setTheme] = useState<"light" | "dark">(() => {
    let saved: string | null = null;
    try { saved = localStorage.getItem(THEME_KEY); } catch { /* storage blocked */ }
    if (saved === "light" || saved === "dark") return saved;
    return matchMedia("(prefers-color-scheme: dark)").matches ? "dark" : "light";
  });
  useEffect(() => {
    document.documentElement.dataset.theme = theme;
    try { localStorage.setItem(THEME_KEY, theme); } catch { /* storage blocked */ }
  }, [theme]);
  return [theme, () => setTheme((t) => (t === "dark" ? "light" : "dark"))] as const;
}

export default function App({ navigation, initialTopic = null }: { navigation?: React.ReactNode; initialTopic?: string | null }) {
  const [theme, toggleTheme] = useTheme();
  const [st, setSt] = useState<State | null>(null);
  const [q, setQ] = useState<Question | null>(null);
  const [sel, setSel] = useState<number | null>(null);
  const [res, setRes] = useState<Result | null>(null);
  const [filter, setFilter] = useState<string | null>(initialTopic);
  const [lever, setLever] = useState<number | null>(null);
  const [order, setOrder] = useState<StudyOrder>(() => {
    try {
      const saved = localStorage.getItem("phys172-final:order");
      return saved === "study" || saved === "weakest" ? saved : "exam";
    } catch { return "exam"; }
  });
  const [archs, setArchs] = useState<Arch[]>([]);
  const [pin, setPin] = useState<string | null>(null); // one question type inside the chosen topic
  const [showVideo, setShowVideo] = useState(false);
  const [busy, setBusy] = useState(false);
  const [err, setErr] = useState<string | null>(null);
  const [note, setNote] = useState<string | null>(null);
  const [hintOpen, setHintOpen] = useState(false);
  const [loading, setLoading] = useState(false);
  const request = useRef(0);
  const loadingNext = useRef(false);
  const grading = useRef(false);
  const t0 = useRef(Date.now());
  const skipped = useRef<string[]>([]); // types skipped since the last answer; the scheduler avoids them
  // Answered drill questions (loaded from browser storage, then appended), oldest first; `view` indexes into it while
  // reviewing (null = the live question).
  const [history, setHistory] = useState<HistoryEntry[]>([]);
  const [view, setView] = useState<number | null>(null);
  const videoRef = useRef<HTMLVideoElement | null>(null);
  const fileRef = useRef<HTMLInputElement | null>(null);

  const loadNext = useCallback(async (opts: { mode?: StudyOrder; archetype?: string | null; topic?: string | null; lever?: number | null; skip?: string | null } = {}) => {
    if (grading.current || (loadingNext.current && !("mode" in opts || "topic" in opts || "lever" in opts || "archetype" in opts))) return;
    const version = ++request.current;
    loadingNext.current = true;
    setLoading(true);
    setView(null);
    try {
      const nq = await api.next({
        topic: opts.topic !== undefined ? opts.topic : filter,
        lever: opts.lever !== undefined ? opts.lever : lever,
        archetype: opts.archetype !== undefined ? opts.archetype : pin,
        mode: opts.mode ?? order,
        skip: opts.skip ? (skipped.current = [...skipped.current.filter((s) => s !== opts.skip), opts.skip].slice(-8)).join(",") : null,
      });
      if (version !== request.current) return;
      setQ(nq); setSel(null); setRes(null); setHintOpen(false); setShowVideo(false); setErr(null);
      t0.current = Date.now();
      window.scrollTo({ top: 0 });
    } catch (e) {
      if (version === request.current) setErr(String(e));
    } finally {
      if (version === request.current) {
        loadingNext.current = false;
        setLoading(false);
      }
    }
  }, [filter, lever, pin, order]);

  useEffect(() => {
    let alive = true;
    api.state().then((state) => {
      if (!alive) return;
      setSt(state);
      api.archetypes().then((items) => { if (alive) setArchs(items); }).catch(() => {});
      api.history().then((h) => { if (alive) {
        setHistory((cur) => [...h.filter((e) => !cur.some((c) => c.q.id === e.q.id)), ...cur]);
      } }).catch(() => {});
      loadNext({ archetype: new URLSearchParams(location.search).get("type") ?? undefined });
    }).catch((error) => { if (alive) setErr(String(error)); });
    return () => { alive = false; };
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  const submit = useCallback(async (choice?: number, workedExample = false) => {
    const c = workedExample ? -1 : (choice ?? sel);
    if (!q || res || c === null || grading.current || loadingNext.current) return;
    grading.current = true;
    setBusy(true);
    try {
      const r = await api.answer(q.id, c, Date.now() - t0.current, workedExample || hintOpen);
      skipped.current = [];
      setSel(r.choice); setRes(r); setSt(r.state);
      if (!r.guided) setHistory((h) => [...h, { q, sel: r.choice, res: r, n: r.state.answered }].slice(-300));
      if (!r.correct && r.video) setShowVideo(true);
    } catch (e) {
      setErr(String(e));
    } finally {
      grading.current = false;
      setBusy(false);
    }
  }, [q, res, sel, hintOpen]);

  const toggleSection = async (p: number) => {
    if (!st || grading.current) return;
    const next = st.sections.includes(p) ? st.sections.filter((x) => x !== p) : [...st.sections, p].sort();
    if (!next.length) return;
    try {
      setSt(await api.setSections(next));
      if (!res) loadNext({}); // replace an unanswered question that may now be out of scope
    } catch (e) {
      setErr(String(e));
    }
  };

  const startNewPass = async () => {
    if (grading.current) return;
    if (st?.exam.phase === "pass" && !confirm("Start the pass over? Results so far in this pass are cleared (mastery and history are kept).")) return;
    try {
      setSt(await api.newExamPass());
      loadNext({ mode: "exam" });
    } catch (e) {
      setErr(String(e));
    }
  };

  const trySimilar = useCallback(() => q && loadNext({ archetype: q.archetype }), [q, loadNext]);

  // Position in [answered history..., live question if still unanswered]. An answered live question is history's last entry.
  const livePos = res && !res.guided ? history.length - 1 : history.length;
  const pos = view ?? livePos;
  const goTo = useCallback((p: number) => {
    if (p < 0 || p > livePos) return;
    setView(p === livePos ? null : p);
    window.scrollTo({ top: 0 });
  }, [livePos]);

  const pickOrder = (o: StudyOrder) => {
    if (grading.current || o === order) return;
    try { localStorage.setItem("phys172-final:order", o); } catch { /* storage blocked */ }
    setOrder(o); setFilter(null); setLever(null); setPin(null);
    loadNext({ mode: o, topic: null, lever: null, archetype: null });
  };

  const pickTopic = (t: Topic) => {
    if (grading.current) return;
    if (!t.archetypes) return;
    const nf = filter === t.code ? null : t.code;
    setFilter(nf); setLever(null); setPin(null);
    loadNext({ topic: nf, lever: null, archetype: null });
  };
  const pickLever = (l: Lever) => {
    if (grading.current) return;
    const nl = lever === l.lever ? null : l.lever;
    setLever(nl); setFilter(null); setPin(null);
    loadNext({ lever: nl, topic: null, archetype: null });
  };
  const pickType = (id: string | null) => {
    if (grading.current) return;
    setPin(id);
    loadNext({ archetype: id });
  };
  const topicTypes = filter ? archs.filter((a) => a.topic === filter) : [];
  const topicSections = filter ? st?.topics.find((t) => t.code === filter)?.sections : undefined;

  // keyboard: 1-5 / A-E choose, Enter submit, N next, Space play/pause, ←/→ step through answered questions
  useEffect(() => {
    const onKey = (e: KeyboardEvent) => {
      if (e.repeat || e.metaKey || e.ctrlKey || e.altKey || (e.target as HTMLElement)?.tagName === "SUMMARY") return;
      const k = e.key.toLowerCase();
      if (k === "arrowleft") { e.preventDefault(); goTo(pos - 1); return; }
      if (k === "arrowright") { e.preventDefault(); goTo(pos + 1); return; }
      if (view !== null) { // reviewing a past question: Enter / Esc return to the current one
        if (k === "enter" || k === "escape") { e.preventDefault(); setView(null); }
        return;
      }
      const idx = "12345".indexOf(k) >= 0 ? "12345".indexOf(k) : "abcde".indexOf(k);
      if (idx >= 0 && k.length === 1 && q && !res && idx < q.options.length) { e.preventDefault(); setSel(idx); return; }
      if (k === "enter") {
        e.preventDefault();
        if (!res) submit();
        else loadNext();
        return;
      }
      if (k === "n") { e.preventDefault(); loadNext(res ? {} : { skip: q?.archetype }); return; }
      if (k === " " && showVideo && videoRef.current) {
        e.preventDefault();
        const v = videoRef.current;
        if (v.paused) v.play(); else v.pause();
      }
    };
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  }, [q, res, submit, loadNext, showVideo, view, pos, goTo]);

  /** One Import button: progress exports, or a diagnostic result (.json with format phys172-diagnostic, or .md notes). */
  const exportProgress = async () => {
    try {
      const data = await api.export();
      const url = URL.createObjectURL(new Blob([JSON.stringify(data)], { type: "application/json" }));
      const link = document.createElement("a");
      link.href = url;
      link.download = "phys172-final-progress.json";
      link.click();
      window.setTimeout(() => URL.revokeObjectURL(url), 1000);
    } catch (e) {
      setErr(String(e));
    }
  };

  const onImport = async (f: File | undefined) => {
    if (!f || grading.current || loadingNext.current) return;
    try {
      const text = await f.text();
      let data: unknown = text;
      try { data = JSON.parse(text); } catch { /* markdown */ }
      const isDiag = typeof data === "string" || (data as { format?: string })?.format === "phys172-diagnostic";
      const r = isDiag ? await api.diagnostic(data) : await api.import(data);
      setSt(r.state);
      if (!isDiag) setHistory(await api.history());
      setNote(isDiag ? `Diagnostic applied: ${(r as unknown as { applied: { archetypes: number } }).applied.archetypes} question types re-weighted` : "Progress imported");
      loadNext();
    } catch (e) {
      setErr(String(e));
    } finally {
      if (fileRef.current) fileRef.current.value = "";
    }
  };

  const recent = st?.recent ?? [];
  const shown = recent.slice(-19);
  const squares = [...shown.map((ok) => (ok ? "done" : "miss")), "cur", ...Array(Math.max(0, 19 - shown.length)).fill("")];
  const title = pin ? archs.find((a) => a.id === pin)?.name : filter ? st?.topics.find((t) => t.code === filter)?.name : lever !== null ? st?.levers.find((l) => l.lever === lever)?.name : ORDER_LABEL[order];
  const pinned = !!(pin || filter || lever !== null);
  const study = st?.study;
  const ex = st?.exam;
  const cur = study?.current;
  // What the main panel shows: a past answered question while reviewing, otherwise the live one.
  const past = view !== null ? history[view] : null;
  const dq = past ? past.q : q;
  const dsel = past ? past.sel : sel;
  const dres = past ? past.res : res;
  const qn = String(past ? past.n : (st?.answered ?? 0) + (res && !res.guided ? 0 : 1)).padStart(2, "0");
  const pics = dq?.optionFigs ?? null;
  const video = showVideo && !past;

  return (
    <div className="wrap">
      <header className="hdr">
        <div className="brand">
          <I.Logo />
          <div className="brand-txt">
            <span className="mono-label">PHYS 172 · Final Exam</span>
            <span className="brand-name">{title}</span>
          </div>
        </div>
        <div className="hdr-right">
          {navigation}
          <span className="pill" title="Correct in a row"><I.Flame />{st?.streak ?? 0}</span>
          <button className="icon-btn" type="button" onClick={exportProgress} aria-label="Export progress" title="Export progress"><I.Download /></button>
          <button className="icon-btn" type="button" onClick={() => fileRef.current?.click()} aria-label="Import progress or diagnostic" title="Import progress or a diagnostic result (.json / .md)"><I.Upload /></button>
          <input ref={fileRef} type="file" accept="application/json,.json,.md,text/markdown,text/plain" className="sr" onChange={(e) => onImport(e.target.files?.[0])} />
          <button className="icon-btn" type="button" onClick={toggleTheme} aria-label="Toggle dark mode" title="Theme">{theme === "dark" ? <I.Sun /> : <I.Moon />}</button>
        </div>
      </header>

      <nav className="rings" aria-label="Slot mastery">
        {[1, 2, 3].map((p) => (
          <div key={p} className={`ring-group ${st && !st.sections.includes(p) ? "off" : ""}`}>
            <button type="button" className="section-toggle mono-label" aria-pressed={!!st?.sections.includes(p)}
              disabled={!st || (st.sections.length === 1 && st.sections.includes(p))}
              title={st?.sections.includes(p) ? "Practising this section · click to leave it out" : "Left out · click to practise this section"}
              onClick={() => toggleSection(p)}>
              <span className="sec-box" aria-hidden="true">{st?.sections.includes(p) ? "✓" : ""}</span>{PERIOD_LABEL[p]}
            </button>
            <div className="ring-row">
              {st?.topics.filter((t) => t.period === p).map((t) => <Ring key={t.code} t={t} on={filter === t.code} onClick={() => pickTopic(t)} />)}
            </div>
          </div>
        ))}
      </nav>

      {filter && topicTypes.length > 0 && (
        <nav className="types" aria-label="Question types in this topic">
          <span className="mono-label">{filter}{topicSections ? ` · §${topicSections}` : ""} · {topicTypes.length} types</span>
          <div className="type-row">
            <button type="button" className={`type-chip ${pin === null ? "on" : ""}`} onClick={() => pickType(null)}>All types</button>
            {topicTypes.map((a) => (
              <button key={a.id} type="button" className={`type-chip ${pin === a.id ? "on" : ""}`} onClick={() => pickType(pin === a.id ? null : a.id)}
                title={a.lever ? `Twisted (lever ${a.lever})` : "Standard"}>
                <span className="tc-lv">{a.lever ? `L${a.lever}` : "S"}</span>{a.name}
              </button>
            ))}
          </div>
        </nav>
      )}

      <nav className="levers" aria-label="Accuracy by twist lever">
        {st?.levers.map((l) => (
          <button key={l.lever} type="button" className={`lever ${lever === l.lever ? "on" : ""}`} onClick={() => pickLever(l)}
            title={`${l.name}: ${l.n ? `${l.correct}/${l.n} correct` : "no attempts yet"} · estimate ${Math.round(l.est * 100)}%`}>
            <span className="lv-n">{l.lever === 0 ? "S" : `L${l.lever}`}</span>
            <span className="lv-name">{l.name}</span>
            <span className="track"><span className="fill" style={{ width: `${l.est * 100}%`, background: l.est >= 0.8 ? "var(--correct)" : l.est >= 0.5 ? "var(--amber)" : "var(--revisit)" }} /></span>
            <span className="lv-acc">{l.n ? `${l.correct}/${l.n}` : "—"}</span>
          </button>
        ))}
      </nav>

      <div className="order-bar">
        <span className="seg" role="group" aria-label="Question order">
          {(Object.keys(ORDER_LABEL) as StudyOrder[]).map((mode) => (
            <button key={mode} type="button" className={order === mode ? "on" : ""} aria-pressed={order === mode}
              onClick={() => pickOrder(mode)}>{ORDER_LABEL[mode]}</button>
          ))}
        </span>
        {order === "exam" && !pinned && ex && (
          <>
            <span className="mono-label">
              {ex.phase === "pass"
                ? `Pass · ${ex.answered.length} of ${ex.total} answered · ${ex.correct.length} right`
                : `Pass done · ${ex.correct.length}/${ex.total} right · ${ex.phase === "fix" ? `studying ${ex.missed.length - ex.fixed.length} missed` : ex.missed.length ? "every missed problem fixed · mixed practice" : "nothing missed · mixed practice"}`}
            </span>
            {ex.phase === "pass" ? (
              <span className="steps" aria-label="Exam pass progress">
                {ex.seats.map((n) => (
                  <span key={n} className={`step ${ex.correct.includes(n) ? "done" : ex.missed.includes(n) ? "miss" : ""}`}
                    title={`P${n}${ex.correct.includes(n) ? " (right)" : ex.missed.includes(n) ? (ex.guided.includes(n) ? " (missed: used help)" : " (missed)") : ""}`} />
                ))}
              </span>
            ) : ex.missed.length > 0 && (
              <span className="miss-row" aria-label="Problems missed in the pass">
                {ex.missed.map((n) => {
                  const k = Math.min(ex.streaks[n] ?? 0, ex.fixStreak);
                  return <span key={n} className={`miss-chip ${ex.fixed.includes(n) ? "fixed" : ""}`}
                    title={ex.fixed.includes(n) ? `P${n} fixed` : `P${n}: ${k} of ${ex.fixStreak} right in a row`}>P{n}{!ex.fixed.includes(n) && <span className="mc-k">{k}/{ex.fixStreak}</span>}</span>;
                })}
              </span>
            )}
            {(ex.phase !== "pass" || ex.answered.length > 0) && (
              <button type="button" className="btn secondary btn-sm" onClick={startNewPass}>New pass</button>
            )}
          </>
        )}
        {order === "study" && !pinned && study && (
          <>
            <span className="mono-label">{cur ? `Step ${cur.step} of ${cur.of} · ${cur.label}` : "All steps in these sections mastered · weakest first"}</span>
            <span className="steps" aria-label="Study progress">
              {study.ranks.map((r) => (
                <span key={r.rank} className={`step ${!r.built ? "nb" : r.mastered ? "done" : cur?.rank === r.rank ? "cur" : ""}`}
                  title={`${r.rank}. ${r.label}${!r.built ? " (not built)" : r.mastered ? " (mastered)" : ""}`} />
              ))}
            </span>
          </>
        )}
      </div>

      <nav className="squares" aria-label="Recent answers">
        {squares.map((c, i) => <span key={i} className={`sq ${c}`} />)}
      </nav>

      {!q && !err && <p role="status" className="mono-label">Loading practice…</p>}
      {err && <div className="fb no"><span className="fb-title"><I.Cross />{err}</span></div>}
      {note && <div className="fb ok" onClick={() => setNote(null)}><span className="fb-title"><I.Check />{note}</span></div>}

      {dq && (
        <main className="main">
          <section className="col">
            {history.length > 0 && (
              <div className="hist-nav" aria-label="Answered questions">
                <button className="btn secondary" type="button" disabled={pos <= 0} onClick={() => goTo(pos - 1)} title="Previous answered question (←)">
                  <kbd>←</kbd> Prev
                </button>
                <span className="mono-label">
                  {past ? `Reviewing ${view! + 1} of ${history.length} answered` : `${history.length} answered · ← to review`}
                </span>
                <button className="btn secondary" type="button" disabled={pos >= livePos} onClick={() => goTo(pos + 1)} title="Next (→)">
                  Next <kbd>→</kbd>
                </button>
              </div>
            )}

            <div className="qhead">
              <span className="qnum">{qn}</span>
              <span className="qmeta">
                <span className="mono-label">{dq.slot} · {dq.topicName}{dres && <> · {dq.archetypeName}</>}</span>
                <span className="tags">
                  {dres && dq.lever > 0 && <span className="mono-label lever-tag">L{dq.lever} · {dq.leverName}</span>}
                  {dq.studyReason && !dq.isReview && <span className="mono-label">{dq.studyReason}</span>}
                  {dq.isReview && <span className="mono-label review-tag"><I.Loop />Review</span>}
                </span>
              </span>
            </div>

            <QuestionBody question={dq} />

            {!past && !res && hintOpen && dq.hint && (
              <p className="setup-hint"><Rich text={dq.hint} /></p>
            )}

            <AnswerChoices question={dq} selected={dsel} grade={dres}
              disabled={busy || loading} onSelect={setSel} onQuickAnswer={submit} />

            {dres && (
              <div className={`fb ${dres.correct || dres.guided ? "ok" : "no"}`}>
                <span className="fb-title">
                  {dres.correct ? <I.Check size={18} /> : !dres.guided && <I.Cross size={18} />}
                  {dres.guided ? "Guided practice" : dres.correct ? "Correct" : "Revisit"}
                  {dres.mistake && <span className="mistake"><Rich text={dres.mistake} /></span>}
                </span>
                {dres.solution.takeaway && <p className="takeaway"><Rich text={dres.solution.takeaway} /></p>}
                {dres.correct && !dres.guided && <span className="fb-eq"><Rich text={dres.worked} /></span>}
              </div>
            )}
            {dres && <SolutionPanel key={dq.id} res={dres} open={!dres.correct || !!dres.guided} showWorked={!dres.correct || !!dres.guided} />}

            <div className="actions">
              {past && (
                <button className="btn primary" type="button" onClick={() => setView(null)}>Back to current question <kbd>↵</kbd></button>
              )}
              {!past && !res && (
                <>
                  <button className="btn primary" type="button" disabled={sel === null || busy || loading} onClick={() => submit()}>Check <kbd>↵</kbd></button>
                  <button className="btn secondary" type="button" onClick={() => loadNext({ skip: dq.archetype })}>Skip <kbd>N</kbd></button>
                  {dq.hint && !hintOpen && <button className="btn secondary" type="button" disabled={busy || loading} onClick={() => setHintOpen(true)}>Setup hint</button>}
                  <button className="btn secondary" type="button" disabled={busy || loading} onClick={() => submit(undefined, true)}>Show worked example</button>
                </>
              )}
              {!past && res && (
                <>
                  <button className="btn primary" type="button" disabled={loading} onClick={() => loadNext()}>Next question <kbd>↵</kbd></button>
                  {(!res.correct || res.guided) && q?.examPhase !== "pass" && <button className="btn secondary" type="button" disabled={loading} onClick={trySimilar}><I.Similar />Try a similar one</button>}
                </>
              )}
            </div>
          </section>

          {(video || dq.figure) && <aside className="col" style={{ gap: 14 }}>
            <span className="mono-label">{video ? "Worked example" : `Fig. ${qn}`}</span>
            <figure className="fig">
              {video && res?.video ? (
                <>
                  <video ref={videoRef} key={pickVideo(res)!} src={pickVideo(res)!} autoPlay muted playsInline preload="auto" />
                  <div className="fig-tools">
                    <button className="icon-btn" type="button" aria-label="Skip video" onClick={() => setShowVideo(false)}><I.Skip /></button>
                  </div>
                </>
              ) : (
                <FigureView key={dq.id} fig={dq.figure} reveal={dres?.reveal ?? null} empty={dq.optionFigs ? "Picture choices · compare the plots on the left" : undefined} />
              )}
            </figure>
          </aside>}
        </main>
      )}
    </div>
  );
}

function Ring({ t, on, onClick }: { t: Topic; on: boolean; onClick: () => void }) {
  const r = 18, c = 2 * Math.PI * r;
  const m = Math.max(0, Math.min(1, t.mastery));
  const color = m >= 0.8 ? "var(--correct)" : m >= 0.5 ? "var(--amber)" : "var(--revisit)";
  const live = t.archetypes > 0;
  return (
    <button type="button" className={`ring ${on ? "on" : ""}`} onClick={onClick} aria-disabled={!live}
      aria-pressed={on} title={`${t.num}. ${t.name} (${t.sections}) · ${Math.round(m * 100)}%`} aria-label={`${t.name}, mastery ${Math.round(m * 100)}%`}>
      <svg width="44" height="44" viewBox="0 0 44 44" aria-hidden="true">
        <circle cx="22" cy="22" r={r} fill="none" style={{ stroke: "var(--rule)" }} strokeWidth="3.5" />
        <circle className="ring-arc" cx="22" cy="22" r={r} fill="none" style={{ stroke: color }} strokeWidth="3.5"
          strokeLinecap="round" strokeDasharray={c} strokeDashoffset={c * (1 - Math.max(m, 0.02))} transform="rotate(-90 22 22)" />
      </svg>
      <span>{t.code}</span>
    </button>
  );
}
