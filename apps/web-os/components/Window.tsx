import type { ReactNode } from "react";

export function Window({
  title,
  children
}: {
  title: string;
  children: ReactNode;
}) {
  return (
    <section className="panel">
      <div className="window-titlebar">
        <strong>{title}</strong>
        <span className="muted">local-first window</span>
      </div>
      <div>{children}</div>
    </section>
  );
}
