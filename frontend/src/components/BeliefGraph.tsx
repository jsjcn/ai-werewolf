import { scaleLinear } from "d3";
import type { GameSnapshot } from "../api/client";

export function BeliefGraph({ snapshot }: { snapshot: GameSnapshot }) {
  const nodes = snapshot.belief?.nodes ?? [];
  const edges = snapshot.belief?.edges ?? [];
  const score = scaleLinear().domain([0, 1]).range([18, 56]);
  return (
    <section className="miniPanel">
      <h3>Belief Graph</h3>
      <svg className="beliefSvg" viewBox="0 0 520 260" role="img">
        {edges.slice(-24).map((edge, index) => {
          const source = Number(edge.source ?? 1) - 1;
          const target = Number(edge.target ?? 1) - 1;
          const sx = 52 + (source % 5) * 104;
          const sy = 52 + Math.floor(source / 5) * 116;
          const tx = 52 + (target % 5) * 104;
          const ty = 52 + Math.floor(target / 5) * 116;
          return <line key={index} x1={sx} y1={sy} x2={tx} y2={ty} className={`edge ${edge.relation}`} />;
        })}
        {nodes.map((node) => {
          const id = Number(node.player_id);
          const idx = id - 1;
          const x = 52 + (idx % 5) * 104;
          const y = 52 + Math.floor(idx / 5) * 116;
          const radius = score(Number(node.suspicion_score ?? 0.25));
          return (
            <g key={id}>
              <circle cx={x} cy={y} r={radius / 2} className="beliefNode" />
              <text x={x} y={y + 5} textAnchor="middle">
                P{id}
              </text>
            </g>
          );
        })}
      </svg>
    </section>
  );
}

