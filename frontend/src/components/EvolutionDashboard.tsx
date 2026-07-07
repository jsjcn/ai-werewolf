import { GitBranch } from "lucide-react";
import { useEvolutionStore } from "../stores/evolutionStore";

export function EvolutionDashboard() {
  const evolution = useEvolutionStore((state) => state.evolution);
  const runEvolution = useEvolutionStore((state) => state.runEvolution);
  return (
    <section className="widePanel">
      <div className="panelTitle">
        <h3>Evolution</h3>
        <button className="iconButton" title="运行自进化" onClick={() => void runEvolution()}>
          <GitBranch size={18} />
        </button>
      </div>
      <pre>{evolution ? JSON.stringify(evolution, null, 2) : "Run evolution to generate v1 strategy and A/B results."}</pre>
    </section>
  );
}

