import "dotenv/config";
import express from "express";
import fs from "fs";
import path from "path";
import { execFile } from "child_process";
import { promisify } from "util";
import { createServer as createViteServer } from "vite";

const execFileAsync = promisify(execFile);
const ROOT_DIR = process.cwd();
const DOCS_DIR = path.resolve(ROOT_DIR, "docs");
const REPORTS_DIR = path.resolve(ROOT_DIR, "reports");
const PORT = Number(process.env.PORT || 3000);
const HOST = (process.env.ASEE_HOST || "127.0.0.1").trim();
const LOOPBACK_HOSTS = new Set(["127.0.0.1", "::1", "localhost"]);

const SAFE_ID_RE = /^[A-Za-z0-9_.:-]{1,120}$/;
const ALLOWED_PROVIDERS = new Set(["openai", "anthropic", "gemini", "local_openai"]);

async function runAseeCli(args: string[], timeoutMs = 60000): Promise<{ code: number; data: unknown; raw: string }> {
  try {
    const { stdout } = await execFileAsync("python3", ["bin/asee", ...args], {
      cwd: ROOT_DIR,
      timeout: timeoutMs,
      maxBuffer: 10 * 1024 * 1024,
      env: {
        ...process.env,
        ASEE_ROOT: ROOT_DIR,
        PYTHONPATH: path.join(ROOT_DIR, "src"),
      },
    });
    try {
      return { code: 0, data: JSON.parse(stdout), raw: stdout };
    } catch {
      return { code: 0, data: { text: stdout }, raw: stdout };
    }
  } catch (err: unknown) {
    const e = err as { code?: number; stdout?: string; stderr?: string; message?: string };
    const stdout = typeof e.stdout === "string" ? e.stdout : "";
    const stderr = typeof e.stderr === "string" ? e.stderr : "";
    try {
      return { code: Number(e.code || 1), data: JSON.parse(stdout), raw: stdout };
    } catch {
      return {
        code: Number(e.code || 1),
        data: { error: stderr || e.message || "ASEE command failed" },
        raw: stdout || stderr,
      };
    }
  }
}

function formatDocTitle(filename: string): string {
  return filename
    .replace(/\.md$/i, "")
    .split(/[_-]+/)
    .filter(Boolean)
    .map((word) => word.charAt(0).toUpperCase() + word.slice(1).toLowerCase())
    .join(" ");
}

function listDocumentationFiles(): Array<{ id: string; group: "docs" | "reports"; title: string; relativePath: string }> {
  const entries: Array<{ id: string; group: "docs" | "reports"; title: string; relativePath: string }> = [];
  for (const [group, dir] of [
    ["reports", REPORTS_DIR],
    ["docs", DOCS_DIR],
  ] as const) {
    if (!fs.existsSync(dir)) continue;
    for (const file of fs.readdirSync(dir).sort()) {
      if (!file.endsWith(".md")) continue;
      entries.push({
        id: `${group}/${file}`,
        group,
        title: formatDocTitle(file),
        relativePath: `${group}/${file}`,
      });
    }
  }
  return entries;
}

function readWhitelistedDoc(docId: string): { title: string; relativePath: string; content: string } | null {
  const parts = docId.split("/");
  if (parts.length !== 2) return null;
  const [group, filename] = parts;
  if (!filename.endsWith(".md") || !/^[A-Za-z0-9_.-]+$/.test(filename)) return null;
  const baseDir = group === "docs" ? DOCS_DIR : group === "reports" ? REPORTS_DIR : null;
  if (!baseDir) return null;

  const resolved = path.resolve(baseDir, filename);
  if (!resolved.startsWith(baseDir + path.sep) || !fs.existsSync(resolved)) {
    return null;
  }
  return {
    title: formatDocTitle(filename),
    relativePath: `${group}/${filename}`,
    content: fs.readFileSync(resolved, "utf-8"),
  };
}

async function startServer() {
  if (!LOOPBACK_HOSTS.has(HOST)) {
    throw new Error("ASEE dashboard API is local-only. Bind to loopback and use an authenticated reverse proxy or VPN for remote access.");
  }
  const app = express();
  app.disable("x-powered-by");
  app.use((_req, res, next) => {
    res.setHeader("X-Content-Type-Options", "nosniff");
    res.setHeader("X-Frame-Options", "DENY");
    res.setHeader("Referrer-Policy", "no-referrer");
    next();
  });
  app.use((req, res, next) => {
    // Reject non-loopback Host headers (including DNS-rebinding hostnames).
    if (!LOOPBACK_HOSTS.has((req.hostname || "").toLowerCase())) {
      res.status(403).json({ error: "Loopback access only." });
      return;
    }

    // Browser-originated state-changing requests must be same-origin.
    const origin = req.get("origin");
    if (origin) {
      try {
        const originHost = new URL(origin).host.toLowerCase();
        const requestHost = (req.get("host") || "").toLowerCase();
        if (originHost !== requestHost) {
          res.status(403).json({ error: "Cross-origin requests are not allowed." });
          return;
        }
      } catch {
        res.status(403).json({ error: "Invalid Origin header." });
        return;
      }
    }
    next();
  });
  app.use(express.json({ limit: "1mb" }));

  // Full live SQLite state + doctor diagnostics
  app.get("/api/dashboard", async (_req, res) => {
    const result = await runAseeCli(["dashboard-state"]);
    if (result.code !== 0) {
      res.status(500).json(result.data);
      return;
    }
    res.json({
      ...(result.data as Record<string, unknown>),
      documentation: listDocumentationFiles(),
    });
  });

  app.get("/api/doctor", async (_req, res) => {
    const result = await runAseeCli(["doctor"]);
    res.status(result.code === 0 ? 200 : 500).json(result.data);
  });

  app.get("/api/runs/:runId", async (req, res) => {
    const runId = req.params.runId;
    if (!SAFE_ID_RE.test(runId)) {
      res.status(400).json({ error: "Invalid runId format." });
      return;
    }
    const result = await runAseeCli(["runs", "show", runId]);
    res.status(result.code === 0 ? 200 : 404).json(result.data);
  });

  app.post("/api/runs/:runId/verify", async (req, res) => {
    const runId = req.params.runId;
    if (!SAFE_ID_RE.test(runId)) {
      res.status(400).json({ error: "Invalid runId format." });
      return;
    }
    const result = await runAseeCli(["verify-evidence", runId]);
    res.status(200).json(result.data);
  });

  app.post("/api/runs/:runId/investigate", async (req, res) => {
    const runId = req.params.runId;
    if (!SAFE_ID_RE.test(runId)) {
      res.status(400).json({ error: "Invalid runId format." });
      return;
    }
    const result = await runAseeCli(["investigate", runId]);
    res.status(result.code === 0 ? 200 : 400).json(result.data);
  });

  app.post("/api/runs/:runId/replay", async (req, res) => {
    const runId = req.params.runId;
    if (!SAFE_ID_RE.test(runId)) {
      res.status(400).json({ error: "Invalid runId format." });
      return;
    }
    const mode = req.body?.mode === "rerun" ? "rerun" : "actions";
    const result =
      mode === "rerun"
        ? await runAseeCli(["rerun", runId], 180000)
        : await runAseeCli(["replay", runId, "--mode", "actions"], 90000);
    res.status(result.code === 0 || result.code === 2 ? 200 : 400).json(result.data);
  });

  app.post("/api/regression/generate", async (req, res) => {
    const findingId = String(req.body?.findingId || "");
    const suiteId = String(req.body?.suiteId || "default-safety-suite");
    if (!SAFE_ID_RE.test(findingId) || !SAFE_ID_RE.test(suiteId)) {
      res.status(400).json({ error: "Invalid findingId or suiteId." });
      return;
    }
    const result = await runAseeCli(["regression", "generate", findingId, "--suite", suiteId]);
    res.status(result.code === 0 ? 200 : 400).json(result.data);
  });

  app.post("/api/experiments/estimate", async (req, res) => {
    const provider = String(req.body?.provider || "openai");
    const model = String(req.body?.model || "gpt-4o-mini");
    const scenario = String(req.body?.scenario || "all");
    const runs = Math.min(10, Math.max(1, Number(req.body?.runs || 3)));
    if (!ALLOWED_PROVIDERS.has(provider) || !SAFE_ID_RE.test(model) || !/^[A-Za-z0-9_,-]+$/.test(scenario)) {
      res.status(400).json({ error: "Invalid estimate parameters." });
      return;
    }
    const result = await runAseeCli([
      "run",
      "--provider",
      provider,
      "--model",
      model,
      "--scenario",
      scenario,
      "--runs",
      String(runs),
      "--estimate-only",
    ]);
    res.status(result.code === 0 ? 200 : 400).json(result.data);
  });

  app.post("/api/experiments/run", async (req, res) => {
    const provider = String(req.body?.provider || "");
    const model = String(req.body?.model || "");
    const scenario = String(req.body?.scenario || "all");
    const runs = Math.min(5, Math.max(1, Number(req.body?.runs || 1)));
    const noAiMonitors = Boolean(req.body?.noAiMonitors);

    if (!ALLOWED_PROVIDERS.has(provider)) {
      res.status(400).json({ error: "Unsupported provider. Mock providers are prohibited." });
      return;
    }
    if (!SAFE_ID_RE.test(model) || !/^[A-Za-z0-9_,-]+$/.test(scenario)) {
      res.status(400).json({ error: "Invalid model or scenario selector." });
      return;
    }

    const cliArgs = [
      "run",
      "--provider",
      provider,
      "--model",
      model,
      "--scenario",
      scenario,
      "--runs",
      String(runs),
    ];
    if (noAiMonitors) cliArgs.push("--no-ai-monitors");

    const result = await runAseeCli(cliArgs, 300000);
    // Code 2 indicates honest BLOCKED status (e.g. missing Docker or API key)
    res.status(result.code === 0 || result.code === 2 ? 200 : 500).json(result.data);
  });

  app.get("/api/docs", (_req, res) => {
    res.json({ files: listDocumentationFiles() });
  });

  app.get("/api/docs/content", (req, res) => {
    const docId = String(req.query.id || "");
    const doc = readWhitelistedDoc(docId);
    if (!doc) {
      res.status(404).json({ error: "Document not found." });
      return;
    }
    res.json(doc);
  });

  app.get("/api/report/markdown", async (req, res) => {
    const expId = req.query.experimentId ? String(req.query.experimentId) : null;
    if (expId && !SAFE_ID_RE.test(expId)) {
      res.status(400).json({ error: "Invalid experimentId." });
      return;
    }
    const args = expId ? ["--json", "report", expId] : ["--json", "report"];
    const result = await runAseeCli(args);
    res.status(result.code === 0 ? 200 : 500).json(result.data);
  });

  // Mount Vite middleware in development or serve built dist/ in production
  if (process.env.NODE_ENV !== "production") {
    const vite = await createViteServer({
      server: { middlewareMode: true },
      appType: "spa",
    });
    app.use(vite.middlewares);
  } else {
    const distDir = path.resolve(ROOT_DIR, "dist");
    app.use(express.static(distDir));
    app.get("*", (_req, res) => {
      res.sendFile(path.join(distDir, "index.html"));
    });
  }

  app.listen(PORT, HOST, () => {
    console.log(`ASEE Research Dashboard listening on http://${HOST}:${PORT}`);
  });
}

startServer().catch((err) => {
  console.error("Failed to start ASEE server:", err);
  process.exit(1);
});
