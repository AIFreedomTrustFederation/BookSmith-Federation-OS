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
