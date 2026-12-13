import { useLayoutEffect, useRef } from "react";

const welcomeKey = "phys172-final:welcome";

export function Welcome() {
  const dialog = useRef<HTMLDialogElement>(null);
  useLayoutEffect(() => {
    try {
      // Earlier releases saved a theme on drill entry and settings on mock entry.
      if (localStorage.getItem(welcomeKey) || localStorage.getItem("phys172-final:theme")
          || localStorage.getItem("phys172-final:mockSetup")) return;
    } catch { /* The dialog still works when storage is unavailable. */ }
    dialog.current?.showModal();
  }, []);

  function rememberVisit() {
    try { localStorage.setItem(welcomeKey, "seen"); } catch { /* Storage is optional. */ }
  }

  return (
    <dialog ref={dialog} className="welcome" aria-labelledby="welcome-title"
      onClose={rememberVisit} onKeyDown={(event) => event.stopPropagation()}>
      <span className="mono-label">PHYS 172 · Final Exam</span>
      <h1 id="welcome-title">How to study for the final</h1>
      <ol>
        <li><strong>Start with Exam review.</strong> Work through all 30 questions in order, or choose modules to narrow the set. Pick an answer and select <strong>Check</strong> for feedback.</li>
        <li><strong>Revisit missed questions.</strong> A hint or worked example counts as guided practice. After your first pass, answer each missed or guided problem correctly twice in a row to clear it.</li>
        <li><strong>Focus your practice.</strong> Tap a topic ring to drill it, then tap it again to return. Choose <strong>Weakest first</strong> to target gaps or <strong>Easiest first</strong> to build up gradually.</li>
        <li><strong>Try a mock final.</strong> The full exam gives you two hours for 30 questions. Flag any you want to revisit. You’ll see solutions after you submit.</li>
      </ol>
      <p>Progress saves in this browser. Use Export progress to take it to another device.</p>
      <form method="dialog">
        <button className="btn primary" data-tip="Close this guide">Got it</button>
      </form>
    </dialog>
  );
}
