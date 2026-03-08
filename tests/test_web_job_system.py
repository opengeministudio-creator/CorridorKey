import time

from api.job_system import JobQueueManager, JobStatus


def test_jobs_run_sequentially_and_complete():
    manager = JobQueueManager()
    try:
        first = manager.submit_job("job-1", payload={}, duration_seconds=1)
        second = manager.submit_job("job-2", payload={}, duration_seconds=1)

        for _ in range(50):
            f = manager.get_job(first.id)
            s = manager.get_job(second.id)
            if f and s and f.status == JobStatus.COMPLETED and s.status == JobStatus.COMPLETED:
                break
            time.sleep(0.1)

        first_done = manager.get_job(first.id)
        second_done = manager.get_job(second.id)
        assert first_done is not None
        assert second_done is not None
        assert first_done.status == JobStatus.COMPLETED
        assert second_done.status == JobStatus.COMPLETED
        assert second_done.started_at >= first_done.started_at
    finally:
        manager.shutdown()


def test_add_remote_server_and_queue_snapshot():
    manager = JobQueueManager()
    try:
        manager.add_remote_server("http://worker-a:8000")
        snapshot = manager.get_queue_snapshot()
        assert snapshot["remote_server_count"] == 1
    finally:
        manager.shutdown()
