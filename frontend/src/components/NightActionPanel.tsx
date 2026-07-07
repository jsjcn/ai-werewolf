import type { GameSnapshot } from "../api/client";

export function NightActionPanel({ snapshot }: { snapshot: GameSnapshot }) {
  const nightEvents = snapshot.events.filter((event) =>
    ["night_kill_selected", "seer_checked", "witch_used_medicine", "player_died"].includes(String(event.event_type))
  );
  return (
    <section className="miniPanel">
      <h3>Night Actions</h3>
      <div className="eventChips">
        {nightEvents.slice(-10).map((event) => (
          <span key={String(event.id)}>{String(event.event_type)}</span>
        ))}
      </div>
    </section>
  );
}

