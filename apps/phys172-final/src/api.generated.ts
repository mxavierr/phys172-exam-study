// Generated from backend/app/contracts.py by npm run api:generate.
export interface components {
  schemas: {
    AnswerRequest: {
      "id": string;
      "choice": number;
      "ms"?: number | null;
      "guided"?: boolean;
    };
    AnswerResponse: {
      "correct": boolean;
      "guided"?: boolean;
      "choice": number;
      "correctIndex": number;
      "worked": string;
      "mistake": string | null;
      "trap": string | null;
      "solution": components["schemas"]["Solution"];
      "lever": number;
      "variant": string;
      "video": string | null;
      "videoDark"?: string | null;
      "reveal": Record<string, unknown> | null;
      "delta": components["schemas"]["MasteryDelta"] | null;
      "state": components["schemas"]["ProgressResponse"];
    };
    ArchetypeInfo: {
      "id": string;
      "topic": string;
      "name": string;
      "variant": string;
      "lever": number;
      "video"?: string | null;
    };
    CurrentStudyRank: {
      "rank": number;
      "label": string;
      "pf": Array<number>;
      "built": boolean;
      "mastered": boolean;
      "lever0": number | null;
      "tweaks": number | null;
      "of": number;
      "step": number;
    };
    ExamProgress: {
      "phase": "pass" | "fix" | "done";
      "total": number;
      "seats": Array<number>;
      "answered": Array<number>;
      "correct": Array<number>;
      "missed": Array<number>;
      "guided": Array<number>;
      "fixed": Array<number>;
      "streaks": Record<string, number>;
      "fixStreak": number;
    };
    Grade: {
      "correct": boolean;
      "guided"?: boolean;
      "choice": number;
      "correctIndex": number;
      "worked": string;
      "mistake": string | null;
      "trap": string | null;
      "solution": components["schemas"]["Solution"];
      "lever": number;
      "variant": string;
      "video": string | null;
      "videoDark"?: string | null;
      "reveal": Record<string, unknown> | null;
      "delta": components["schemas"]["MasteryDelta"] | null;
    };
    HistoryEntry: {
      "q": components["schemas"]["QuestionResponse"];
      "sel": number;
      "res": components["schemas"]["Grade"];
      "n": number;
    };
    LeverProgress: {
      "lever": number;
      "name": string;
      "n": number;
      "correct": number;
      "acc": number | null;
      "est": number;
    };
    MasteryDelta: {
      "before": number;
      "after": number;
      "streak": number;
    };
    Plot2D: {
      "kind": "plot2d";
      "xr": [number, number];
      "yr": [number, number];
      "paths": Array<components["schemas"]["PlotPath"]>;
      "labels": Array<components["schemas"]["PlotLabel2D"]>;
    };
    Plot3D: {
      "kind": "plot3d";
      "paths": Array<components["schemas"]["PlotPath"]>;
      "labels": Array<components["schemas"]["PlotLabel3D"]>;
      "axes": number;
    };
    PlotLabel2D: {
      "x": number;
      "y": number;
      "t": string;
      "role": "given" | "find" | "correct" | "object" | "ink" | "muted";
    };
    PlotLabel3D: {
      "p": Array<number>;
      "t": string;
      "role": "given" | "find" | "correct" | "object" | "ink" | "muted";
    };
    PlotPath: {
      "pts": Array<Array<number>>;
      "role": "given" | "find" | "correct" | "object" | "ink" | "muted";
      "fill"?: boolean | null;
      "closed"?: boolean | null;
      "dash"?: boolean | null;
      "arrow"?: boolean | null;
    };
    ProgressResponse: {
      "topics": Array<components["schemas"]["TopicProgress"]>;
      "levers": Array<components["schemas"]["LeverProgress"]>;
      "recent": Array<boolean>;
      "streak": number;
      "answered": number;
      "correct": number;
      "reviewQueue": number;
      "diagnostic": boolean;
      "study": components["schemas"]["StudyProgress"];
      "exam": components["schemas"]["ExamProgress"];
      "sections": Array<number>;
    };
    QuestionResponse: {
      "id": string;
      "archetype": string;
      "archetypeName": string;
      "topic": string;
      "topicName": string;
      "slot": number;
      "variant": string;
      "lever": number;
      "leverName": string;
      "stem": string;
      "code": string | null;
      "given": Array<string>;
      "find": string;
      "options": Array<string>;
      "optionFigs": Array<components["schemas"]["Plot2D"] | components["schemas"]["Plot3D"] | components["schemas"]["Quiver"] | components["schemas"]["Tables"] | null> | null;
      "figure": components["schemas"]["Plot2D"] | components["schemas"]["Plot3D"] | components["schemas"]["Quiver"] | components["schemas"]["Tables"] | null;
      "isReview": boolean;
      "studyReason"?: string | null;
      "examPhase"?: "pass" | "fix" | null;
      "hint"?: string | null;
      "video": string | null;
      "videoDark"?: string | null;
      "mode"?: string | null;
    };
    Quiver: {
      "kind": "quiver";
      "r": number;
      "vecs": Array<[number, number, number, number]>;
      "scale": number;
    };
    SectionsRequest: {
      "sections": Array<number>;
    };
    Solution: {
      "method": Array<string>;
      "twist": string;
      "traps": Array<components["schemas"]["Trap"]>;
      "source"?: string;
      "takeaway"?: string | null;
    };
    StudyProgress: {
      "current": components["schemas"]["CurrentStudyRank"] | null;
      "ranks": Array<components["schemas"]["StudyRank"]>;
    };
    StudyRank: {
      "rank": number;
      "label": string;
      "pf": Array<number>;
      "built": boolean;
      "mastered": boolean;
      "lever0": number | null;
      "tweaks": number | null;
    };
    Table: {
      "title": string;
      "head": Array<string>;
      "rows": Array<Array<string>>;
    };
    Tables: {
      "kind": "tables";
      "tables": Array<components["schemas"]["Table"]>;
    };
    TopicProgress: {
      "code": string;
      "name": string;
      "mastery": number;
      "n": number;
      "num": number;
      "sections": string;
      "archetypes": number;
      "period": number;
    };
    Trap: {
      "letter": string;
      "why": string;
    };
  };
}
