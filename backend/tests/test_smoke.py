from __future__ import annotations

import os
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

ROOT = Path(__file__).resolve().parents[2]
os.environ["数据目录"] = str(ROOT / "data-smoke")
os.environ["预置目录"] = str(ROOT / "fixtures")

from app.main import app  # noqa: E402
from app.seed import STUBS  # noqa: E402


@pytest.fixture()
def client(tmp_path, monkeypatch):
    monkeypatch.setenv("数据目录", str(tmp_path / "data"))
    monkeypatch.setenv("预置目录", str(ROOT / "fixtures"))
    # re-init on each client
    from app import seed

    seed.初始化库()
    with TestClient(app) as c:
        yield c


def test_健康(client):
    r = client.get("/api/健康")
    assert r.status_code == 200
    assert r.json()["名"] == "定时脊"


def test_一键跑通与核对(client):
    r = client.post("/api/一键跑通")
    assert r.status_code == 200
    body = r.json()
    assert body["ok"] is True
    assert body["日程核对"]["通过"] is True


def test_互斥与空桩(client):
    client.post("/api/清空数据")
    client.post("/api/登记日历单元")
    client.post("/api/模拟一次触发")
    r1 = client.post("/api/启动运行实例")
    assert r1.json()["ok"] is True
    r2 = client.post("/api/启动运行实例")
    assert r2.json()["ok"] is False
    ov = client.get("/api/总览").json()
    assert len(ov["空桩"]) == len(STUBS)
