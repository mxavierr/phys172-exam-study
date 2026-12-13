import { PROGRESS_KEY, type Action, type Reply, type Request } from "./commands";

let worker: Worker | undefined;
let requestId = 0;
const pending = new Map<number, { resolve: (value: unknown) => void; reject: (error: Error) => void }>();

function studyWorker() {
  if (worker) return worker;
  const instance = new Worker(new URL("./worker.ts", import.meta.url), { type: "module" });
  instance.onmessage = ({ data }: MessageEvent<Reply>) => {
    const callback = pending.get(data.id);
    if (!callback) return;
    pending.delete(data.id);
    if (data.error) {
      callback.reject(new Error(data.error));
      return;
    }
    if (data.best !== undefined) {
      try {
        localStorage.setItem(PROGRESS_KEY, JSON.stringify({ exams: data.best === null ? [] : [{ score: data.best }] }));
      } catch { /* The hub summary is optional. The result is already saved in IndexedDB. */ }
    }
    callback.resolve(data.value);
  };
  instance.onerror = () => {
    instance.terminate();
    worker = undefined;
    for (const callback of pending.values()) callback.reject(new Error("The study engine could not start. Try reloading this page."));
    pending.clear();
  };
  worker = instance;
  return instance;
}

export function studyAction<T>(action: Action, data?: unknown): Promise<T> {
  return new Promise((resolve, reject) => {
    const instance = studyWorker();
    const id = ++requestId;
    pending.set(id, { resolve: (value) => resolve(value as T), reject });
    instance.postMessage({ id, action, data } satisfies Request);
  });
}
