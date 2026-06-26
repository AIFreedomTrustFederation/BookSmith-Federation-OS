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
