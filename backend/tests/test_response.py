from app.core.response import error, success


def test_unified_response_shape() -> None:
    success_payload = success({"value": 1})
    error_payload = error("bad request", code=400)
    assert set(success_payload) == {"code", "message", "data", "timestamp"}
    assert success_payload["code"] == 200
    assert error_payload["code"] == 400