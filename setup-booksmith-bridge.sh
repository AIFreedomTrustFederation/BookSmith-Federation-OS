#!/data/data/com.termux/files/usr/bin/bash
set -e

mkdir -p packages/booksmith-bridge/src

cat > packages/booksmith-bridge/package.json <<'JSON'
{
  "name": "@booksmith-federation-os/booksmith-bridge",
  "version": "0.1.0",
  "private": true,
  "type": "module",
  "main": "src/index.ts",
  "types": "src/index.ts"
}
JSON

cat > packages/booksmith-bridge/src/config.ts <<'TS'
export type BooksmithAction =
  | "system-health"
  | "render-latex"
  | "figure-registry"
  | "figure-art-director"
  | "bibliography-audit"
  | "publication-gate"
  | "publish";

export interface BooksmithBridgeConfig {
  booksmithAiPath: string;
  defaultBookSlug: string;
  allowedActions: BooksmithAction[];
}

export const defaultBooksmithBridgeConfig: BooksmithBridgeConfig = {
  booksmithAiPath: "../booksmith-ai",
  defaultBookSlug: "fhqcm",
  allowedActions: [
    "system-health",
    "render-latex",
    "figure-registry",
    "figure-art-director",
    "bibliography-audit",
    "publication-gate",
    "publish"
  ]
};
TS

cat > packages/booksmith-bridge/src/actions.ts <<'TS'
import { execFile } from "node:child_process";
import { promisify } from "node:util";
import { defaultBooksmithBridgeConfig, type BooksmithAction } from "./config";

const execFileAsync = promisify(execFile);

export interface RunBooksmithActionInput {
  action: BooksmithAction;
  bookSlug?: string;
}

const actionToScript: Record<BooksmithAction, string> = {
  "system-health": "system-health",
  "render-latex": "render-latex",
  "figure-registry": "figure-registry",
  "figure-art-director": "figure-art-director",
  "bibliography-audit": "bibliography-audit",
  "publication-gate": "publication-gate",
  publish: "publish"
};

export async function runBooksmithAction(input: RunBooksmithActionInput) {
  const config = defaultBooksmithBridgeConfig;
  const bookSlug = input.bookSlug ?? config.defaultBookSlug;

  if (!config.allowedActions.includes(input.action)) {
    throw new Error(`BookSmith action not allowed: ${input.action}`);
  }

  const script = actionToScript[input.action];

  const { stdout, stderr } = await execFileAsync(
    "npm",
    ["run", script, "--", "--book", bookSlug],
    {
      cwd: config.booksmithAiPath,
      shell: false
    }
  );

  return {
    action: input.action,
    bookSlug,
    stdout,
    stderr
  };
}
TS

cat > packages/booksmith-bridge/src/reports.ts <<'TS'
import { readFile } from "node:fs/promises";
import { join } from "node:path";
import { defaultBooksmithBridgeConfig, type BooksmithAction } from "./config";

export interface BooksmithReport {
  action: BooksmithAction;
  bookSlug: string;
  path: string;
  data: unknown;
}

export async function readBooksmithReport(
  action: BooksmithAction,
  bookSlug = defaultBooksmithBridgeConfig.defaultBookSlug
): Promise<BooksmithReport> {
  const reportPath = join(
    defaultBooksmithBridgeConfig.booksmithAiPath,
    "outputs",
    bookSlug,
    `${action}.json`
  );

  const raw = await readFile(reportPath, "utf8");

  return {
    action,
    bookSlug,
    path: reportPath,
    data: JSON.parse(raw)
  };
}
TS

cat > packages/booksmith-bridge/src/index.ts <<'TS'
export * from "./config";
export * from "./actions";
export * from "./reports";
TS

echo "✅ BookSmith bridge created."
