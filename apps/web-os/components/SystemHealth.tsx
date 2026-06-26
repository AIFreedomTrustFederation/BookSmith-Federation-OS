const checks = [
  ["Desktop shell", "online"],
  ["Canon rule", "active"],
  ["BookSmith bridge", "planned"],
  ["Forge integration", "planned"],
  ["Local storage", "planned"]
];

export function SystemHealth() {
  return (
    <section className="panel">
      <h2>System Health</h2>
      {checks.map(([name, status]) => (
        <p key={name}>
          <strong>{name}:</strong> <span className="muted">{status}</span>
        </p>
      ))}
    </section>
  );
}
