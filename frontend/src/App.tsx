import { Activity, BarChart3, GitBranch, ShieldCheck } from "lucide-react";
import { Home } from "./pages/Home";
import { LeaderboardPage } from "./pages/LeaderboardPage";
import { EvolutionPage } from "./pages/EvolutionPage";
import { SelfEvaluationPage } from "./pages/SelfEvaluationPage";
import { useGameStore } from "./stores/gameStore";

const tabs = [
  { id: "game", label: "Game", icon: Activity },
  { id: "leaderboard", label: "Board", icon: BarChart3 },
  { id: "evolution", label: "Evolve", icon: GitBranch },
  { id: "self-eval", label: "Self", icon: ShieldCheck }
] as const;

export default function App() {
  const activeTab = useGameStore((state) => state.activeTab);
  const setActiveTab = useGameStore((state) => state.setActiveTab);
  return (
    <div className="appShell">
      <div className="tabRail">
        {tabs.map((tab) => {
          const Icon = tab.icon;
          return (
            <button
              key={tab.id}
              className={activeTab === tab.id ? "railButton active" : "railButton"}
              title={tab.label}
              onClick={() => setActiveTab(tab.id)}
            >
              <Icon size={19} />
              <span>{tab.label}</span>
            </button>
          );
        })}
      </div>
      <div className="content">
        {activeTab === "game" && <Home />}
        {activeTab === "leaderboard" && <LeaderboardPage />}
        {activeTab === "evolution" && <EvolutionPage />}
        {activeTab === "self-eval" && <SelfEvaluationPage />}
      </div>
    </div>
  );
}

