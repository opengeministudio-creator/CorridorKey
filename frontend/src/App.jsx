import { useEffect, useState } from 'react'

function App() {
  const [prompt, setPrompt] = useState('')
  const [jobs, setJobs] = useState([])
  const [submitting, setSubmitting] = useState(false)

  const refreshJobs = async () => {
    const res = await fetch('/api/jobs')
    const data = await res.json()
    setJobs(data.jobs)
  }

  useEffect(() => {
    refreshJobs()
    const id = setInterval(refreshJobs, 1200)
    return () => clearInterval(id)
  }, [])

  const submitJob = async (e) => {
    e.preventDefault()
    if (!prompt.trim()) return
    setSubmitting(true)
    try {
      await fetch('/api/jobs', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ prompt })
      })
      setPrompt('')
      await refreshJobs()
    } finally {
      setSubmitting(false)
    }
  }

  const cancelJob = async (jobId) => {
    await fetch(`/api/jobs/${jobId}/cancel`, { method: 'POST' })
    await refreshJobs()
  }

  return (
    <main className="wrap">
      <h1>CorridorKey Job Launcher</h1>
      <p>Submit natural language jobs. The backend job engine runs one-at-a-time and queues follow-up jobs.</p>

      <form onSubmit={submitJob} className="job-form">
        <input
          value={prompt}
          onChange={(e) => setPrompt(e.target.value)}
          placeholder="e.g. Scan clips then queue follow-up"
        />
        <button type="submit" disabled={submitting}>{submitting ? 'Submitting...' : 'Launch Job'}</button>
      </form>

      <section>
        <h2>Job Queue</h2>
        <ul className="jobs">
          {jobs.map((job) => (
            <li key={job.id} className="job-card">
              <div className="row">
                <strong>{job.prompt}</strong>
                <span className={`badge ${job.status}`}>{job.status}</span>
              </div>
              <small>ID: {job.id}</small>
              {job.result && <p>{job.result}</p>}
              {job.error && <p className="err">{job.error}</p>}
              {job.spawned_job_ids?.length > 0 && (
                <p>Spawned jobs: {job.spawned_job_ids.join(', ')}</p>
              )}
              {job.status === 'queued' && (
                <button onClick={() => cancelJob(job.id)}>Cancel</button>
              )}
            </li>
          ))}
        </ul>
      </section>
    </main>
  )
}

export default App
