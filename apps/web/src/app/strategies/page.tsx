import { ComingSoon } from "@/components/coming-soon";

export default function StrategiesPage() {
  return (
    <ComingSoon
      title="Strategies"
      phase={1}
      description="Block-based strategy builder with Pine Script generator and LLM lint."
      bullets={[
        "JSON-schema-validated strategy config (entry conditions, SL/TP, sizing)",
        "5 seed templates: BTC-trend follower, funding fade, SMC sweep+FVG, breakout+volume, macro composite",
        "Jinja2 Pine v5 renderer with lookahead guards enforced at template level",
        "Claude Sonnet lint pass: flags lookahead risks, repainting, unrealistic assumptions",
        "Copy-to-clipboard + TradingView link",
      ]}
    />
  );
}
