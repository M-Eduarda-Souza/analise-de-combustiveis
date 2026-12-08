import socket
import sys
import threading
import time
from pathlib import Path

import gradio as gr
import httpx
import spaces
from fastapi import Request
from fastapi.responses import Response

ROOT_DIR = Path(__file__).resolve().parent
APP_SUBDIR = ROOT_DIR / "app"

if str(APP_SUBDIR) not in sys.path:
    sys.path.insert(0, str(APP_SUBDIR))

from app import app as dash_app  # noqa: E402


@spaces.GPU
def inicializar_gpu():
    pass


def iniciar_dash():
    dash_app.run(host="127.0.0.1", port=8050, debug=False, use_reloader=False)


threading.Thread(target=iniciar_dash, daemon=True).start()

for _ in range(30):
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        if s.connect_ex(("127.0.0.1", 8050)) == 0:
            break
    time.sleep(0.5)

with gr.Blocks() as demo:
    gr.Markdown("Análise de Combustíveis")

client = httpx.AsyncClient(base_url="http://127.0.0.1:8050", timeout=120.0)


@demo.app.middleware("http")
async def rotear_para_dash(request: Request, call_next):
    caminho = request.url.path
    if caminho.startswith("/gradio_api") or caminho.startswith("/startup-events") or caminho == "/info":
        return await call_next(request)

    url = caminho
    if request.url.query:
        url = f"{url}?{request.url.query}"

    headers = {
        k: v for k, v in request.headers.items()
        if k.lower() not in {"host", "content-length"}
    }
    body = await request.body()

    resp = await client.request(
        method=request.method,
        url=url,
        headers=headers,
        content=body,
    )

    excluded_headers = {"content-encoding", "content-length", "transfer-encoding", "connection"}
    response_headers = {
        k: v for k, v in resp.headers.items()
        if k.lower() not in excluded_headers
    }

    return Response(
        content=resp.content,
        status_code=resp.status_code,
        headers=response_headers,
    )


if __name__ == "__main__":
    demo.launch(server_name="0.0.0.0", server_port=7860)