import pytest


@pytest.fixture(autouse=True)
def isolate(monkeypatch, tmp_path):
    monkeypatch.setattr("src.llm_cache.CACHE_DIR", tmp_path)
    monkeypatch.setattr("src.analysis_nodes.RETRY_WAIT", 0)