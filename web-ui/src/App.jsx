import { useEffect, useState } from 'react'

const apiBase = import.meta.env.VITE_API_BASE || ''

async function api(path, options = {}) {
  const response = await fetch(`${apiBase}${path}`, {
    headers: { 'Content-Type': 'application/json' },
    ...options,
  })
  if (!response.ok) {
    const body = await response.json().catch(() => ({}))
    throw new Error(body.detail || `Request failed (${response.status})`)
  }
  return response.json()
}

export default function App() {
  const [jobs, setJobs] = useState([])
  const [queue, setQueue] = useState({ queued_count: 0, current_job: null, remote_server_count: 0 })
  const [servers, setServers] = useState([])
  const [jobName, setJobName] = useState('Example render')
  const [duration, setDuration] = useState(5)
  const [payload, setPayload] = useState('{"shot":"A001_C003"}')
  const [remoteUrl, setRemoteUrl] = useState('http://remote-worker-1:8000')
  const [error, setError] = useState('')

  const refresh = async () => {
    try {
      const [jobsRes, queueRes, serversRes] = await Promise.all([
        api('/api/jobs'),
        api('/api/queue'),
        api('/api/remote-servers'),
      ])
      setJobs(jobsRes.jobs)
      setQueue(queueRes)
      setServers(serversRes.servers)
      setError('')
    } catch (err) {
      setError(err.message)
    }
  }

  useEffect(() => {
    refresh()
    const timer = setInterval(refresh, 1000)
    return () => clearInterval(timer)
  }, [])

  const onCreateJob = async (event) => {
    event.preventDefault()
    try {
      await api('/api/jobs', {
        method: 'POST',
        body: JSON.stringify({
          name: jobName,
          duration_seconds: Number(duration),
          payload: JSON.parse(payload || '{}'),
        }),
      })
      refresh()
    } catch (err) {
      setError(err.message)
    }
  }

  const onCancel = async (id) => {
    try {
      await api(`/api/jobs/${id}/cancel`, { method: 'POST' })
      refresh()
    } catch (err) {
      setError(err.message)
    }
  }

  const onAddServer = async (event) => {
    event.preventDefault()
    try {
      await api('/api/remote-servers', {
        method: 'POST',
        body: JSON.stringify({ base_url: remoteUrl, enabled: true, max_parallel_jobs: 1 }),
      })
      setRemoteUrl('')
      refresh()
    } catch (err) {
      setError(err.message)
    }
  }

  return (
    <div className="page">
      <h1>CorridorKey Job Queue</h1>
      <p>Jobs run one-at-a-time in submission order. Remote server registration is ready for scale-out later.</p>
      {error ? <div className="error">{error}</div> : null}

      <section className="panel">
        <h2>Queue Status</h2>
        <p><strong>Running:</strong> {queue.current_job?.name || 'none'}</p>
        <p><strong>Queued:</strong> {queue.queued_count}</p>
        <p><strong>Remote Servers:</strong> {queue.remote_server_count}</p>
      </section>

      <section className="panel">
        <h2>Add Job</h2>
        <form onSubmit={onCreateJob}>
          <input value={jobName} onChange={(e) => setJobName(e.target.value)} placeholder="Job name" required />
          <input type="number" min="1" max="180" value={duration} onChange={(e) => setDuration(e.target.value)} />
          <textarea value={payload} onChange={(e) => setPayload(e.target.value)} rows="3" />
          <button type="submit">Queue Job</button>
        </form>
      </section>

      <section className="panel">
        <h2>Remote Job Servers</h2>
        <form onSubmit={onAddServer} className="inline-form">
          <input value={remoteUrl} onChange={(e) => setRemoteUrl(e.target.value)} placeholder="https://worker-host:8000" />
          <button type="submit">Add Remote Server</button>
        </form>
        <ul>
          {servers.map((server) => (
            <li key={server.id}>{server.base_url} ({server.enabled ? 'enabled' : 'disabled'})</li>
          ))}
        </ul>
      </section>

      <section className="panel">
        <h2>Jobs</h2>
        <table>
          <thead>
            <tr><th>Name</th><th>Status</th><th>Progress</th><th>Action</th></tr>
          </thead>
          <tbody>
            {jobs.map((job) => (
              <tr key={job.id}>
                <td>{job.name}</td>
                <td>{job.status}</td>
                <td>{job.progress}%</td>
                <td>
                  {(job.status === 'queued' || job.status === 'running') ? (
                    <button onClick={() => onCancel(job.id)}>Cancel</button>
                  ) : '—'}
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </section>
    </div>
  )
}
