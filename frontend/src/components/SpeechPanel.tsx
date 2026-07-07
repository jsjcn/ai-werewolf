import type { GameSnapshot } from "../api/client";

export function SpeechPanel({ snapshot }: { snapshot: GameSnapshot }) {
  return (
    <section className="widePanel">
      <h3>玩家发言</h3>
      <div className="speechList">
        {snapshot.speeches.slice(-12).map((speech, index) => (
          <article className="speech" key={`${speech.player_id}-${index}`}>
            <strong>P{String(speech.player_id)}</strong>
            <p>{String(speech.speech)}</p>
          </article>
        ))}
      </div>
    </section>
  );
}
