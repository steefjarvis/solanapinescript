type Props = {
  title: string;
  phase: number;
  description: string;
  bullets: string[];
};

export function ComingSoon({ title, phase, description, bullets }: Props) {
  return (
    <main className="p-6 max-w-4xl mx-auto">
      <div className="flex items-baseline gap-3 mb-2">
        <h1 className="text-2xl font-bold tracking-tight">{title}</h1>
        <span className="text-xs uppercase tracking-wider text-muted-foreground">Phase {phase}</span>
      </div>
      <p className="text-sm text-muted-foreground mb-6">{description}</p>

      <section className="rounded-lg border bg-card p-5">
        <p className="text-xs uppercase tracking-wider text-muted-foreground mb-3">Planned scope</p>
        <ul className="space-y-2 text-sm">
          {bullets.map((b) => (
            <li key={b} className="flex gap-2">
              <span className="text-muted-foreground">—</span>
              <span>{b}</span>
            </li>
          ))}
        </ul>
      </section>
    </main>
  );
}
