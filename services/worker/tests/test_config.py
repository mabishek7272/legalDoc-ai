from worker.config import WorkerSettings


def test_worker_settings_loads_from_env(monkeypatch):
    monkeypatch.setenv("REDIS_URL", "redis://redis:6379/0")

    settings = WorkerSettings()

    assert settings.redis_url == "redis://redis:6379/0"
    assert settings.poll_interval_seconds == 5.0
