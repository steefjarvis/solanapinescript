import { CandleChart } from "@/components/candle-chart";
import { fetchCandles, type Timeframe } from "@/lib/api";

interface SearchParams {
  tf?: string;
}

const VALID_TF: Timeframe[] = ["1m", "5m", "15m", "1h", "4h", "1d"];

function resolveTimeframe(value: string | undefined): Timeframe {
  return (VALID_TF as string[]).includes(value ?? "") ? (value as Timeframe) : "1h";
}

export default async function DashboardPage({
  searchParams,
}: {
  searchParams: Promise<SearchParams>;
}) {
  const { tf } = await searchParams;
  const timeframe = resolveTimeframe(tf);

  let candles = [] as Awaited<ReturnType<typeof fetchCandles>>;
  let error: string | null = null;
  try {
    candles = await fetchCandles("SOLUSDT", timeframe, 500);
  } catch (e) {
    error = e instanceof Error ? e.message : "Unknown error";
  }

  const last = candles.at(-1);

  return (
    <main className="p-6 max-w-7xl mx-auto">
      <header className="flex items-center justify-between mb-6">
        <div>
          <h1 className="text-2xl font-bold tracking-tight">JARVIS</h1>
          <p className="text-sm text-muted-foreground">SOLUSDT perp · {timeframe}</p>
        </div>
        <nav className="flex gap-2">
          {VALID_TF.map((t) => (
            <a
              key={t}
              href={`/?tf=${t}`}
              className={`px-3 py-1.5 rounded-md text-sm border transition-colors ${
                t === timeframe
                  ? "bg-primary text-primary-foreground border-primary"
                  : "hover:bg-accent"
              }`}
            >
              {t}
            </a>
          ))}
        </nav>
      </header>

      <section className="rounded-lg border bg-card p-4">
        {error ? (
          <div className="text-destructive text-sm">
            <p className="font-semibold">Failed to load candles.</p>
            <p className="mt-1 opacity-80">{error}</p>
            <p className="mt-2 opacity-80">
              Make sure the API is running and the backfill script has populated the database.
            </p>
          </div>
        ) : candles.length === 0 ? (
          <div className="text-muted-foreground text-sm">
            No candles yet. Run{" "}
            <code className="rounded bg-muted px-1.5 py-0.5 text-xs">
              python -m scripts.backfill_candles --timeframe {timeframe} --years 2
            </code>{" "}
            from <code className="rounded bg-muted px-1.5 py-0.5 text-xs">apps/api</code>.
          </div>
        ) : (
          <>
            <div className="flex items-baseline gap-4 mb-4">
              <span className="text-3xl font-semibold tabular-nums">
                ${last?.close.toFixed(2)}
              </span>
              <span className="text-xs text-muted-foreground">
                {candles.length} bars · last {new Date((last?.time ?? 0) * 1000).toISOString()}
              </span>
            </div>
            <CandleChart candles={candles} />
          </>
        )}
      </section>

      <footer className="mt-8 text-xs text-muted-foreground">
        Phase 0 · candle ingestion & dashboard shell · see plan for roadmap.
      </footer>
    </main>
  );
}
