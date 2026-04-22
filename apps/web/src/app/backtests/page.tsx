import { ComingSoon } from "@/components/coming-soon";

export default function BacktestsPage() {
  return (
    <ComingSoon
      title="Backtests"
      phase={1}
      description="Import TradingView backtest results and run walk-forward validation."
      bullets={[
        "Drag & drop TradingView 'List of Trades' CSV",
        "Extended stats: profit factor, deflated Sharpe, equity curve, max consecutive losses",
        "Walk-forward runner: generate N Pine variants with time gates, aggregate IS/OOS results",
        "Curve-fit analyst (Sonnet): flags low trade count, large OOS degradation, parameter instability",
      ]}
    />
  );
}
