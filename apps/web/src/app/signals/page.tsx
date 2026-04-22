import { ComingSoon } from "@/components/coming-soon";

export default function SignalsPage() {
  return (
    <ComingSoon
      title="Signals"
      phase={3}
      description="Signal log with LLM veto rationale and context snapshots."
      bullets={[
        "Chronological feed of every signal fired (approved, vetoed, size-reduced)",
        "Feature + regime snapshot at signal time",
        "LLM pre-trade veto rationale (Haiku)",
        "Filters by strategy, outcome, and date range",
      ]}
    />
  );
}
