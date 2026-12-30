"""API Gateway + Service Discovery (Lab 5) - port 8080."""
import os
from contextlib import asynccontextmanager

import httpx
from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse, Response
from pydantic import AnyHttpUrl, AliasChoices, BaseModel, Field

# Prefixe d'URL -> nom logique du service (aucune adresse ici)
ROUTES = {
    "/api/auth": "auth-service",
    "/products": "catalog-service",
    "/images": "catalog-service",
    "/api/inventory": "inventory-service",
    "/api/orders": "orders-service",
    "/api/payments": "payment-service",
    "/api/shipments": "shipping-service",
    "/api/analytics": "analytics-service",
}
registry: dict[str, str] = {}  # registre en memoire : nom -> adresse
HOP = {"host", "connection", "keep-alive", "content-length", "transfer-encoding",
       "upgrade", "te", "trailer", "proxy-authorization", "proxy-authenticate"}


@asynccontextmanager
async def lifespan(app):
    async with httpx.AsyncClient(timeout=15, trust_env=False) as client:
        app.state.client = client
        yield


app = FastAPI(title="API Gateway", lifespan=lifespan)
app.add_middleware(
    CORSMiddleware,
    allow_origins=os.getenv("CORS_ORIGINS", "http://localhost:5173,http://127.0.0.1:5173").split(","),
    allow_credentials=True, allow_methods=["*"], allow_headers=["*"])


class Registration(BaseModel):
    name: str = Field(min_length=1)
    # "url" est accepte aussi : format utilise par le Catalogue existant
    address: AnyHttpUrl = Field(validation_alias=AliasChoices("address", "url"))


@app.post("/registry/register")
def register(r: Registration):
    registry[r.name] = str(r.address).rstrip("/")
    return {"message": "Service registered", "name": r.name, "address": registry[r.name]}


@app.get("/registry/services")
def services():
    return registry


@app.get("/health")
def health():
    return {"status": "UP", "service": "api-gateway"}


def error(status, message):
    return JSONResponse({"message": message}, status_code=status)


@app.api_route("/{path:path}", methods=["GET", "POST", "PUT", "PATCH", "DELETE", "HEAD", "OPTIONS"])
async def proxy(request: Request):
    path = request.url.path
    name = next((s for p, s in ROUTES.items() if path == p or path.startswith(p + "/")), None)
    if name is None:
        return error(404, "Unknown route")
    if name not in registry:
        return error(503, f"{name} is not registered")

    raw_path = request.scope["raw_path"].decode().split("?")[0]
    url = registry[name] + raw_path
    if request.url.query:
        url += "?" + request.url.query
    headers = [(k, v) for k, v in request.headers.items() if k not in HOP]
    client = request.app.state.client
    try:
        upstream = client.build_request(request.method, url, headers=headers,
                                        content=await request.body())
        reply = await client.send(upstream, stream=True)
        try:
            body = b"".join([chunk async for chunk in reply.aiter_raw()])
        finally:
            await reply.aclose()
    except httpx.TimeoutException:
        return error(504, f"{name} timed out")
    except httpx.RequestError:
        return error(503, f"{name} is unavailable")

    response = Response(content=body, status_code=reply.status_code)
    for k, v in reply.headers.multi_items():
        # le CORS est gere uniquement par la Gateway (pas d'en-tete en double)
        if k.lower() not in HOP and not k.lower().startswith("access-control-"):
            response.headers.append(k, v)
    return response
