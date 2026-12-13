import { studyAction } from "./client";
import type { components } from "./api.generated";

type Schemas = components["schemas"];

export type Topic = Schemas["TopicProgress"];
export type Arch = Schemas["ArchetypeInfo"];
export type Lever = Schemas["LeverProgress"];
export type StudyOrder = "exam" | "study" | "weakest";
export type State = Schemas["ProgressResponse"];
export type Path = Schemas["PlotPath"];
export type Role = Path["role"];
export type Question = Schemas["QuestionResponse"];
export type Figure = NonNullable<Question["figure"]>;
export type Solution = Schemas["Solution"];
export type Result = Schemas["AnswerResponse"];
export type Reveal = NonNullable<Result["reveal"]>;
export type HistoryEntry = Schemas["HistoryEntry"];

export const LETTERS = ["A", "B", "C", "D", "E"];

export const api = {
  state: () => studyAction<State>("state"),
  archetypes: () => studyAction<Arch[]>("archetypes"),
  next: (p: { topic?: string | null; archetype?: string | null; lever?: number | null; skip?: string | null; easy?: boolean; mode?: StudyOrder }) =>
    studyAction<Question>("next", p),
  answer: (id: string, choice: number, ms: number, guided = false) =>
    studyAction<Result>("answer", { id, choice, ms, guided } satisfies Schemas["AnswerRequest"]),
  newExamPass: () => studyAction<State>("newPass"),
  setSections: (sections: number[]) => studyAction<State>("sections", sections),
  history: (limit = 100) => studyAction<HistoryEntry[]>("history", limit),
  export: () => studyAction<unknown>("export"),
  import: (data: unknown) => studyAction<{ state: State }>("import", data),
  diagnostic: (data: unknown) => studyAction<{ state: State; applied: { archetypes: number } }>("diagnostic", data),
};

/** Dark-palette video when the page is in dark mode and a dark render exists. */
export function pickVideo(v: { video: string | null; videoDark?: string | null } | null | undefined): string | null {
  if (!v) return null;
  return (document.documentElement.dataset.theme === "dark" && v.videoDark) || v.video;
}
