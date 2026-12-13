export const PROGRESS_KEY = "phys172-final:progress";

export type Action =
  | "state" | "archetypes" | "next" | "answer" | "newPass" | "sections"
  | "history" | "export" | "import" | "diagnostic"
  | "mockCurrent" | "mockStart" | "mockView" | "mockSave" | "mockSubmit";

export type Request = { id: number; action: Action; data: unknown };
export type Reply = { id: number; value?: unknown; best?: number | null; error?: string };
