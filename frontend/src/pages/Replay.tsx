import { ReplayPanel } from "../components/ReplayPanel";
import { useGameStore } from "../stores/gameStore";

export function Replay() {
  const report = useGameStore((state) => state.report);
  return <ReplayPanel report={report} />;
}

