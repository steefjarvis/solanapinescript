import { ComingSoon } from "@/components/coming-soon";

export default function TradesPage() {
  return (
    <ComingSoon
      title="Trades"
      phase={4}
      description="Order log with testnet / paper / real mode toggle and P&L breakdown."
      bullets={[
        "Per-order status, fills, fees, PnL, and exchange order ID",
        "Mode switcher: testnet → paper → real",
        "Equity curve live vs backtest overlay (divergence monitoring)",
        "Kill switch: cancel open orders + close positions with confirmation",
      ]}
    />
  );
}
