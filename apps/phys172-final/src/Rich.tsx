import katex from "katex";
import { useMemo } from "react";

const MACROS = {
  "\\G": "\\htmlClass{r-g}{#1}",
  "\\F": "\\htmlClass{r-f}{#1}",
  "\\C": "\\htmlClass{r-c}{#1}",
  "\\O": "\\htmlClass{r-o}{#1}",
};

export function tex(src: string, display = false): string {
  return katex.renderToString(src, {
    displayMode: display,
    throwOnError: false,
    trust: (ctx) => ctx.command === "\\htmlClass",
    strict: false,
    macros: { ...MACROS },
  });
}

/** Renders the generator markup: $...$ → KaTeX, `...` → inline code, **...** → bold, rest as text. */
export function Rich({ text, className }: { text: string; className?: string }) {
  const parts = useMemo(() => {
    const out: { k: "t" | "m" | "c" | "b"; s: string }[] = [];
    const re = /\$([^$]+)\$|`([^`]+)`|\*\*([^*]+)\*\*/g;
    let last = 0;
    let m: RegExpExecArray | null;
    while ((m = re.exec(text))) {
      if (m.index > last) out.push({ k: "t", s: text.slice(last, m.index) });
      out.push(m[1] !== undefined ? { k: "m", s: m[1] } : m[2] !== undefined ? { k: "c", s: m[2] } : { k: "b", s: m[3] });
      last = re.lastIndex;
    }
    if (last < text.length) out.push({ k: "t", s: text.slice(last) });
    return out;
  }, [text]);
  return (
    <span className={className}>
      {parts.map((p, i) =>
        p.k === "t" ? <span key={i}>{p.s}</span>
        : p.k === "c" ? <code key={i} className="inline">{p.s}</code>
        : p.k === "b" ? <strong key={i}>{p.s}</strong>
        : <span key={i} dangerouslySetInnerHTML={{ __html: tex(p.s) }} />,
      )}
    </span>
  );
}
