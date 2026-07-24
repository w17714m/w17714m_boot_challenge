from fastapi.testclient import TestClient


def test_ws_demo(client: TestClient):
    test = client.get("/ws-demo")
    assert "/static/js/ws_demo.js" in test.text
