import { Send } from "lucide-react";

export function HumanActionPanel() {
  return (
    <section className="miniPanel">
      <h3>Human Action</h3>
      <div className="humanControls">
        <select aria-label="human player">
          <option>P1</option>
          <option>P2</option>
          <option>P3</option>
        </select>
        <input placeholder="发言或公开理由" />
        <button className="iconButton" title="提交人类动作">
          <Send size={18} />
        </button>
      </div>
    </section>
  );
}

