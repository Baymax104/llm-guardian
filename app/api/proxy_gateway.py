"""模型代理网关：OpenAI 兼容代理端点（API Key 鉴权，不进管理 API 目录）。"""

from typing import Annotated

from dependency_injector.wiring import Provide, inject
from fastapi import APIRouter, Depends, Request
from fastapi.responses import JSONResponse, StreamingResponse

from app.core.container import Container
from app.services.proxy_gateway_service import ProxyGatewayError, ProxyGatewayService

router = APIRouter()


@router.post(
    "/v1/chat/completions",
    summary="模型代理对话补全（OpenAI 兼容）",
    tags=["模型代理网关"],
    openapi_extra={"skip_api_catalog": True},
)
@inject
async def chat_completions(
    request: Request,
    gateway_service: Annotated[ProxyGatewayService, Depends(Provide[Container.proxy_gateway_service])],
):
    # 手动解析请求体：除 model 替换外完全透传上游
    try:
        body = await request.json()
    except ValueError:
        return JSONResponse(
            status_code=400,
            content={"error": {"message": "请求体必须为 JSON", "type": "invalid_request_error"}},
        )
    if not isinstance(body, dict):
        return JSONResponse(
            status_code=400,
            content={"error": {"message": "请求体必须为 JSON 对象", "type": "invalid_request_error"}},
        )

    authorization = request.headers.get("authorization")
    try:
        if body.get("stream"):
            rules, client, response, call_ctx = await gateway_service.open_stream(authorization, body)
            return StreamingResponse(
                gateway_service.stream_relay(rules, client, response, call_ctx),
                media_type="text/event-stream",
                headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"},
            )

        response = await gateway_service.handle_request(authorization, body)
        return JSONResponse(content=response.json(), media_type="application/json")
    except ProxyGatewayError as exc:
        return JSONResponse(status_code=exc.status_code, content=exc.error_body)
