import { AppLauncher } from "./AppLauncher";
import { CanonIntakePanel } from "./CanonIntakePanel";
import { Dock } from "./Dock";
import { RoadmapPanel } from "./RoadmapPanel";
import { SystemHealth } from "./SystemHealth";

export function Desktop() {
  return (
    <main className="desktop">
      <div className="shell">
        <section className="panel">
          <span className="badge">AI Freedom Trust Federation</span>
          <h1>BookSmith Federation OS</h1>
          <p className="muted">
            A local-first federation desktop for knowledge, publishing, repository
            orchestration, canon intake, and trust-governed AI workflows.
          </p>
        </section>

        <section className="grid two-column">
          <AppLauncher />
          <SystemHealth />
        </section>

        <section className="grid two-column">
          <CanonIntakePanel />
          <RoadmapPanel />
        </section>

        <Dock />
      </div>
    </main>
  );
}
