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
