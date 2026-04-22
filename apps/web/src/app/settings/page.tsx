import { ComingSoon } from "@/components/coming-soon";

export default function SettingsPage() {
  return (
    <ComingSoon
      title="Settings"
      phase={4}
      description="API keys, risk limits, model selection, and global kill switch."
      bullets={[
        "API keys (Anthropic, Binance) — encrypted at rest",
        "Risk limits: daily loss cap, consecutive losses, leverage, per-strategy overrides",
        "Model selection per AI role (Sonnet vs Haiku)",
        "Global kill switch with confirmation",
      ]}
    />
  );
}
