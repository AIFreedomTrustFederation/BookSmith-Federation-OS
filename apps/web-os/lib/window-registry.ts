export type WindowDefinition = {
  id: string;
  title: string;
  app: string;
  status: "active" | "planned";
};

export const windowRegistry: WindowDefinition[] = [
  {
    id: "dashboard",
    title: "Dashboard",
    app: "System",
    status: "active"
  },
  {
    id: "booksmith",
    title: "BookSmith",
    app: "Publishing",
    status: "planned"
  },
  {
    id: "ai-studio",
    title: "AI Studio",
    app: "AI",
    status: "planned"
  },
  {
    id: "federation-hub",
    title: "Federation Hub",
    app: "Federation",
    status: "planned"
  }
];
