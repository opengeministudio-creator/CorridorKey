type Job = {
  clip: string;
  status: 'Queued' | 'Running' | 'Completed';
  startedAt: string;
  device: string;
};

type JobTableProps = {
  jobs: Job[];
};

export function JobTable({ jobs }: JobTableProps) {
  return (
    <section className="panel">
      <header className="panel-header">
        <h2>Active Jobs</h2>
      </header>
      <table className="job-table">
        <thead>
          <tr>
            <th>Clip</th>
            <th>Status</th>
            <th>Started</th>
            <th>Device</th>
          </tr>
        </thead>
        <tbody>
          {jobs.map((job) => (
            <tr key={job.clip}>
              <td>{job.clip}</td>
              <td>
                <span className={`pill ${job.status.toLowerCase()}`}>{job.status}</span>
              </td>
              <td>{job.startedAt}</td>
              <td>{job.device}</td>
            </tr>
          ))}
        </tbody>
      </table>
    </section>
  );
}
