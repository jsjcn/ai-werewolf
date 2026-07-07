import { Eye, EyeOff } from "lucide-react";
import { useGameStore } from "../stores/gameStore";

export function HiddenInfoToggle() {
  const revealHidden = useGameStore((state) => state.revealHidden);
  const setRevealHidden = useGameStore((state) => state.setRevealHidden);
  const Icon = revealHidden ? Eye : EyeOff;
  return (
    <button className="iconButton" title="切换隐藏身份显示" onClick={() => setRevealHidden(!revealHidden)}>
      <Icon size={18} />
    </button>
  );
}

