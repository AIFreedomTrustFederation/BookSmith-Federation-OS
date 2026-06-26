import { windowRegistry } from "../lib/window-registry";
import { Window } from "./Window";

export function WindowManager() {
  return (
    <section className="grid app-grid">
      {windowRegistry.map((window) => (
        <Window title={window.title} key={window.id}>
          <p className="muted">{window.app}</p>
          <p>Status: {window.status}</p>
        </Window>
      ))}
    </section>
  );
}
