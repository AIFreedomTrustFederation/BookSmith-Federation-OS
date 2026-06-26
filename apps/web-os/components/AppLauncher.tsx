const apps = [
  "📚 BookSmith",
  "🤖 AI Studio",
  "📁 Repository Manager",
  "☁ Drive",
  "🛒 Marketplace",
  "💼 Wallet",
  "🌐 Federation Hub",
  "⚙ System",
  "🔍 Search"
];

export function AppLauncher() {
  return (
    <section className="panel">
      <h2>App Launcher</h2>
      <div className="grid app-grid">
        {apps.map((app) => (
          <div className="panel" key={app}>
            {app}
          </div>
        ))}
      </div>
    </section>
  );
}
