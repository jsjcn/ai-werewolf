import type { GameSnapshot } from "../api/client";

export function VoteGraph({ snapshot }: { snapshot: GameSnapshot }) {
  return (
    <section className="miniPanel">
      <h3>Vote Graph</h3>
      <div className="voteRows">
        {snapshot.votes.slice(-18).map((vote, index) => (
          <div className="voteRow" key={`${vote.voter_id}-${index}`}>
            <span>P{String(vote.voter_id)}</span>
            <b>→</b>
            <span>P{String(vote.target_id ?? "-")}</span>
          </div>
        ))}
      </div>
    </section>
  );
}

