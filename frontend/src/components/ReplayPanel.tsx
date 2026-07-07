export function ReplayPanel({ report }: { report: string }) {
  return (
    <section className="widePanel reportPanel">
      <h3>Replay Report</h3>
      <pre>{report || "Run a demo game and open the report."}</pre>
    </section>
  );
}

