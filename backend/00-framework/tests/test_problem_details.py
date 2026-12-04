"""RFC 9457 问题详情：客户端在 Accept 里要 application/problem+json 才返回，默认仍是 {code, message, data} 信封。"""
from __future__ import annotations

from fastapi import APIRouter
from fastapi.testclient import TestClient
from pydantic import BaseModel

from luzback.app import create_app, problem_requested
from luzback.config import Settings
from luzback.errors import AppError, ErrorCode
from luzback.ratelimit import FixedWindowLimiter, RateLimitRule

PROBLEM = {"Accept": "application/problem+json"}


class Body(BaseModel):
    name: str
    qty: int


def client() -> TestClient:
    router = APIRouter()

    @router.get("/api/v1/app/boom")
    def boom():
        raise AppError(ErrorCode.OUT_OF_STOCK, "库存不足", {"reason": "sold_out", "sku": 7})

    @router.get("/api/v1/app/crash")
    def crash():
        raise RuntimeError("database password is hunter2")

    @router.post("/api/v1/app/things")
    def things(body: Body):
        return {"code": 0, "message": "ok", "data": body.model_dump()}

    @router.get("/api/v1/app/limited")
    def limited():
        return {"code": 0, "message": "ok", "data": {}}

    rule = RateLimitRule(name="t", path_prefix="/api/v1/app/limited", methods={"GET"}, limiter=FixedWindowLimiter(1, 60),
                         key_fn=lambda request: "k", retry_after=30)
    return TestClient(create_app(routers=[router], settings=Settings(), rate_rules=[rule]), raise_server_exceptions=False)


def test_default_stays_the_luz_envelope():
    response = client().get("/api/v1/app/boom")
    assert response.status_code == 409 and response.headers["content-type"].startswith("application/json")
    assert response.json() == {"code": 4091, "message": "库存不足", "data": {"reason": "sold_out", "sku": 7}}


def test_problem_json_has_the_rfc_9457_members():
    response = client().get("/api/v1/app/boom", headers={**PROBLEM, "X-Request-Id": "req-123"})
    assert response.status_code == 409 and response.headers["content-type"].split(";")[0] == "application/problem+json"
    body = response.json()
    assert body["status"] == 409 == response.status_code            # status 与 HTTP 状态码一致
    assert body["type"] == "urn:luz:problem:sold_out" and body["title"] == "Conflict" and body["detail"] == "库存不足"
    assert body["instance"] == "urn:luz:request:req-123" and body["code"] == 4091 and body["retryable"] is False
    assert response.headers["X-Request-Id"] == "req-123" and response.headers["X-Content-Type-Options"] == "nosniff"


def test_validation_errors_use_json_pointers():
    response = client().post("/api/v1/app/things", json={"name": "x", "qty": "many"}, headers=PROBLEM)
    body = response.json()
    assert response.status_code == 400 and body["status"] == 400 and body["title"] == "Bad Request"
    assert body["errors"] and body["errors"][0]["pointer"] == "#/qty" and body["errors"][0]["detail"]


def test_unexpected_errors_do_not_leak_internals():
    response = client().get("/api/v1/app/crash", headers=PROBLEM)
    assert response.status_code == 500 and response.headers["content-type"].split(";")[0] == "application/problem+json"
    text = response.text
    assert "hunter2" not in text and "Traceback" not in text and "RuntimeError" not in text
    assert response.json()["detail"] == "internal error" and response.json().get("trace_id")


def test_rate_limit_problem_keeps_retry_after():
    c = client()
    assert c.get("/api/v1/app/limited").status_code == 200
    response = c.get("/api/v1/app/limited", headers=PROBLEM)
    assert response.status_code == 429 and response.headers["Retry-After"] == "30"
    assert response.json()["code"] == 4290 and response.json()["retryable"] is True


def test_accept_negotiation_rules():
    class R:
        def __init__(self, accept):
            self.headers = {"accept": accept} if accept is not None else {}

    assert problem_requested(R("application/problem+json"))
    assert problem_requested(R("text/html, Application/Problem+JSON;q=0.9"))
    assert not problem_requested(R("application/problem+json;q=0"))
    assert not problem_requested(R("application/json, */*"))
    assert not problem_requested(R(None)) and not problem_requested(None)
