import type { PyodideInterface } from "pyodide";
import type { Request, Reply } from "./commands";

const dbPath = "/tmp/phys172-final.sqlite3";
const mutations = new Set([
  "next", "answer", "newPass", "sections", "import", "diagnostic",
  "mockStart", "mockSave", "mockSubmit",
]);

function openProgress(): Promise<IDBDatabase> {
  return new Promise((resolve, reject) => {
    const request = indexedDB.open("phys172-final", 1);
    request.onupgradeneeded = () => request.result.createObjectStore("progress");
    request.onsuccess = () => resolve(request.result);
    request.onerror = () => reject(request.error);
  });
}

async function start() {
  const runtime = new URL("../runtime/", self.location.href);
  const { loadPyodide } = await import(/* @vite-ignore */ new URL("pyodide.mjs", runtime).href);
  const config = await fetch(new URL("../engine.json", self.location.href));
  if (!config.ok) throw new Error("Study engine configuration could not load.");
  const { archive } = await config.json();
  const code = await fetch(new URL(archive, runtime));
  if (!code.ok) throw new Error("Study engine could not load.");
  const py: PyodideInterface = await loadPyodide({
    indexURL: runtime.href,
    packages: ["sqlite3", "sympy"],
  });
  py.unpackArchive(await code.arrayBuffer(), "zip", { extractDir: "/study" });
  py.runPython("import sys\nsys.path.insert(0, '/study')\nfrom app.browser import run");
  const run = py.globals.get("run") as (action: string, raw: string) => string;
  return { py, run, db: await openProgress() };
}

let startup: ReturnType<typeof start> | undefined;
async function execute({ id, action, data }: Request): Promise<Reply> {
  const { db, py, run } = await (startup ??= start().catch((error) => {
    startup = undefined;
    throw error;
  }));
  const write = mutations.has(action);
  return new Promise((resolve, reject) => {
    const tx = db.transaction("progress", write ? "readwrite" : "readonly");
    const store = tx.objectStore("progress");
    let response: Reply;
    let failure: unknown;
    tx.oncomplete = () => resolve(response);
    tx.onabort = () => reject(failure ?? tx.error ?? new Error("Progress could not be saved."));
    const read = store.get("sqlite");
    read.onsuccess = () => {
      try {
        // The read and write share a transaction, so other tabs never grade a stale snapshot.
        if (py.FS.analyzePath(dbPath).exists) py.FS.unlink(dbPath);
        if (read.result) py.FS.writeFile(dbPath, read.result);
        const result = JSON.parse(run(action, JSON.stringify(data ?? null)));
        if (write) store.put(py.FS.readFile(dbPath), "sqlite");
        response = { id, ...result };
      } catch (error) {
        failure = error;
        tx.abort();
      }
    };
  });
}

self.onmessage = async ({ data }: MessageEvent<Request>) => {
  try {
    self.postMessage(await execute(data));
  } catch (error) {
    self.postMessage({ id: data.id, error: String(error).trim().split("\n").at(-1) } satisfies Reply);
  }
};
