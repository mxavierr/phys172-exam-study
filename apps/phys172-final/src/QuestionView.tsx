import { LETTERS, type Question, type Result } from "./api";
import { FigureView } from "./Figure";
import { Check, Cross } from "./Icons";
import { Rich } from "./Rich";

type Body = Pick<Question, "stem" | "code">;
type Choices = Pick<Question, "id" | "options" | "optionFigs">;
type Grade = Pick<Result, "choice" | "correctIndex">;

export function QuestionBody({ question, compact = false }: { question: Body; compact?: boolean }) {
  return (
    <>
      <p className={compact ? "stem small" : "stem"}><Rich text={question.stem} /></p>
      {question.code && <pre className="code">{question.code}</pre>}
    </>
  );
}

export function AnswerChoices({ question, selected, grade, disabled, onSelect, onQuickAnswer }: {
  question: Choices;
  selected: number | null | undefined;
  grade?: Grade | null;
  disabled?: boolean;
  onSelect: (choice: number) => void;
  onQuickAnswer?: (choice: number) => void;
}) {
  const pictures = question.optionFigs;
  return (
    <div className={`choices ${pictures ? "pics" : ""}`} role="radiogroup" aria-label="Answer choices">
      {question.options.map((option, index) => {
        const style = grade
          ? index === grade.correctIndex ? "right" : index === grade.choice ? "wrong" : "dim"
          : selected === index ? "sel" : "";
        const picture = pictures?.[index];
        return (
          <button key={`${question.id}-${index}`} type="button" role="radio" aria-checked={selected === index}
            className={`choice ${style}`} disabled={disabled || !!grade} onClick={() => onSelect(index)}
            onDoubleClick={onQuickAnswer ? () => onQuickAnswer(index) : undefined}>
            <span className="badge">{LETTERS[index]}</span>
            <span className="txt">{picture ? <FigureView fig={picture} compact /> : <Rich text={option} />}</span>
            {style === "right" && <span className="mark" style={{ color: "var(--correct)" }}><Check size={20} /></span>}
            {style === "wrong" && <span className="mark" style={{ color: "var(--revisit)" }}><Cross size={20} /></span>}
          </button>
        );
      })}
    </div>
  );
}

export function SolutionMethod({ steps, large = false }: { steps: string[]; large?: boolean }) {
  return <ol className={large ? "sol-method big" : "sol-method"}>
    {steps.map((step, index) => <li key={index}><Rich text={step} /></li>)}
  </ol>;
}

export function AnswerChoiceExplanations({ traps, choice }: { traps: Result["solution"]["traps"]; choice: number }) {
  return <ul className="sol-traps">
    {traps.map((trap) => (
      <li key={trap.letter} className={LETTERS[choice] === trap.letter ? "mine" : ""}>
        <span className="badge small">{trap.letter}</span><Rich text={trap.why} />
      </li>
    ))}
  </ul>;
}

export function SolutionPanel({ res, open, showWorked = true }: {
  res: Pick<Result, "solution" | "choice" | "worked">;
  open: boolean;
  showWorked?: boolean;
}) {
  const { solution } = res;
  return (
    <details className="solution" open={open}>
      <summary className="mono-label">Solution</summary>
      <div className="sol-body">
        <SolutionMethod steps={solution.method} />
        {showWorked && <p className="worked"><Rich text={res.worked} /></p>}
        {solution.twist && solution.twist !== "Standard version (archive-style)" && (
          <p className="sol-twist"><Rich text={solution.twist.replace(/^Lever \d+ [^:]*:\s*/, "")} /></p>
        )}
        <details>
          <summary>Answer choice explanations</summary>
          <AnswerChoiceExplanations traps={solution.traps} choice={res.choice} />
        </details>
        {solution.source && <p className="sol-source mono-label">Pattern adapted from {solution.source}</p>}
      </div>
    </details>
  );
}
