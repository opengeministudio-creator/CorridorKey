import { useEffect, useMemo, useState } from 'react';
import { JobTable } from './components/JobTable';
import { StatCard } from './components/StatCard';

type Job = {
  clip: string;
  status: 'Queued' | 'Running' | 'Completed';
  startedAt: string;
  device: string;
};

type DashboardResponse = {
  stats: {
    queuedClips: string;
    framesProcessed: string;
    averageFrameTime: string;
    gpuUtilization: string;
  };
  jobs: Job[];
};

const fallback: DashboardResponse = {
  stats: {
    queuedClips: '12',
    framesProcessed: '148,230',
    averageFrameTime: '38 ms',
    gpuUtilization: '92%'
  },
  jobs: [
    { clip: 'corridor_take_01.mov', status: 'Running', startedAt: '09:42', device: 'CUDA: RTX 4090' },
    { clip: 'hallway_pan_03.exr', status: 'Queued', startedAt: '09:47', device: 'Queue Slot 2' },
    { clip: 'sceneB_closeup_08.mov', status: 'Completed', startedAt: '09:10', device: 'CUDA: RTX 4090' }
  ]
};

const apiBase = import.meta.env.VITE_API_BASE_URL ?? 'http://localhost:8000';

export function App() {
  const [data, setData] = useState<DashboardResponse>(fallback);
  const [apiStatus, setApiStatus] = useState<'online' | 'offline'>('offline');

  useEffect(() => {
    const run = async () => {
      try {
        const res = await fetch(`${apiBase}/dashboard`);
        if (!res.ok) {
          throw new Error('dashboard request failed');
        }
        const payload = (await res.json()) as DashboardResponse;
        setData(payload);
        setApiStatus('online');
      } catch {
        setApiStatus('offline');
      }
    };
    void run();
  }, []);

  const statusLabel = useMemo(
    () => (apiStatus === 'online' ? 'Mock API connected' : 'Mock API unavailable (showing fallback data)'),
    [apiStatus]
  );

  return (
    <div className="layout">
      <aside className="sidebar">
        <h1>CorridorKey Studio</h1>
        <p>Professional keying workflow for ingestion, matte generation, and export.</p>
        <nav>
          <a className="active" href="#">Dashboard</a>
          <a href="#">Clip Browser</a>
          <a href="#">Inference Queue</a>
          <a href="#">Output Profiles</a>
          <a href="#">Settings</a>
        </nav>
      </aside>

      <main className="main-content">
        <header className="topbar">
          <div>
            <p className="eyebrow">Control Center</p>
            <h2>Pipeline Overview</h2>
            <p className={`api-status ${apiStatus}`}>{statusLabel}</p>
          </div>
          <button type="button">Start Batch</button>
        </header>

        <section className="stats-grid">
          <StatCard label="Queued Clips" value={data.stats.queuedClips} trend="+2 in the last 10 min" />
          <StatCard label="Frames Processed" value={data.stats.framesProcessed} trend="98.4% success rate" />
          <StatCard label="Average Frame Time" value={data.stats.averageFrameTime} trend="-6 ms vs yesterday" />
          <StatCard label="GPU Utilization" value={data.stats.gpuUtilization} trend="Peak stable" />
        </section>

        <JobTable jobs={data.jobs} />

        <section className="panel two-column">
          <div>
            <h3>Output Preset</h3>
            <p>
              <strong>Broadcast EXR + PNG Comp</strong>
            </p>
            <ul>
              <li>Foreground: EXR (16-bit half)</li>
              <li>Matte: EXR (ZIP)</li>
              <li>Composite preview: PNG</li>
            </ul>
          </div>
          <div>
            <h3>Pipeline Health</h3>
            <p>All systems operational. No dropped frames reported in the last 24 hours.</p>
            <div className="health-bar">
              <span style={{ width: '96%' }} />
            </div>
            <small>96% healthy throughput</small>
          </div>
        </section>
      </main>
    </div>
  );
}
