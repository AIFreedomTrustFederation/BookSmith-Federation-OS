const roadmap = [
  "Phase 0.2 — Web OS shell",
  "Phase 0.3 — BookSmith bridge API",
  "Phase 0.4 — Canon Intake registry UI",
  "Phase 1 — Knowledge workspace",
  "Phase 2 — Publishing studio"
];

export function RoadmapPanel() {
  return (
    <section className="panel">
      <h2>Roadmap</h2>
      <ul>
        {roadmap.map((item) => (
          <li key={item}>{item}</li>
        ))}
      </ul>
    </section>
  );
}
