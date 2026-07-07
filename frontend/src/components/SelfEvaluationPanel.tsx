import { ShieldCheck } from "lucide-react";
import { useEvolutionStore } from "../stores/evolutionStore";

export function SelfEvaluationPanel() {
  const selfEvaluation = useEvolutionStore((state) => state.selfEvaluation);
  const loadSelfEvaluation = useEvolutionStore((state) => state.loadSelfEvaluation);
  return (
    <section className="widePanel">
      <div className="panelTitle">
        <h3>Self Evaluation</h3>
        <button className="iconButton" title="载入自评报告" onClick={() => void loadSelfEvaluation()}>
          <ShieldCheck size={18} />
        </button>
      </div>
      <pre>{selfEvaluation ? JSON.stringify(selfEvaluation, null, 2) : "Self evaluation has not been loaded."}</pre>
    </section>
  );
}

