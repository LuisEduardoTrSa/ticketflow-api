"""TicketFlow: API simples de Help Desk."""
import logging
import os
import time
from contextlib import asynccontextmanager
from datetime import datetime, timezone
from typing import Literal, Optional

from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import JSONResponse
from pydantic import BaseModel, Field

from app import db
from app.regras import pode_transicionar

APP_VERSION = os.getenv("APP_VERSION", "dev")

# Logs no formato: data, nível, mensagem
logging.basicConfig(
    level=os.getenv("LOG_LEVEL", "INFO").upper(),
    format="%(asctime)s %(levelname)s %(message)s",
)
log = logging.getLogger("ticketflow")

Status = Literal["aberto", "em_andamento", "fechado"]


class ChamadoNovo(BaseModel):
    titulo: str = Field(min_length=3)
    descricao: str = ""
    prioridade: Literal["baixa", "media", "alta"] = "media"


class NovoStatus(BaseModel):
    status: Status


@asynccontextmanager
async def lifespan(app: FastAPI):
    db.criar_tabela()  # o banco é criado sozinho ao subir a aplicação
    yield


app = FastAPI(
    title="TicketFlow",
    description="Help Desk simples para abertura e acompanhamento de chamados.",
    version=APP_VERSION,
    lifespan=lifespan,
)


@app.middleware("http")
async def registrar_requisicao(request: Request, call_next):
    """Registra método, rota, status code e tempo de cada requisição."""
    inicio = time.perf_counter()
    resposta = await call_next(request)
    ms = (time.perf_counter() - inicio) * 1000
    nivel = logging.WARNING if resposta.status_code >= 400 else logging.INFO
    log.log(nivel, "%s %s -> %s (%.1f ms)", request.method, request.url.path, resposta.status_code, ms)
    return resposta


def buscar(con, chamado_id: int) -> dict:
    linha = con.execute("SELECT * FROM chamados WHERE id = ?", (chamado_id,)).fetchone()
    if linha is None:
        raise HTTPException(status_code=404, detail="Chamado não encontrado")
    return dict(linha)


@app.get("/health")
def health():
    corpo = {"status": "ok", "app": "TicketFlow", "versao": APP_VERSION}
    try:
        with db.conectar() as con:
            con.execute("SELECT 1")
    except Exception:
        log.exception("Health check falhou: banco não respondeu")
        return JSONResponse(status_code=503, content={**corpo, "status": "erro"})
    return corpo


@app.post("/chamados", status_code=201)
def abrir_chamado(dados: ChamadoNovo):
    criado_em = datetime.now(timezone.utc).isoformat(timespec="seconds")
    with db.conectar() as con:
        cursor = con.execute(
            "INSERT INTO chamados (titulo, descricao, prioridade, status, criado_em)"
            " VALUES (?, ?, ?, 'aberto', ?)",
            (dados.titulo, dados.descricao, dados.prioridade, criado_em),
        )
        chamado = buscar(con, cursor.lastrowid)
    log.info("Chamado %s criado", chamado["id"])
    return chamado


@app.get("/chamados")
def listar_chamados(status: Optional[Status] = None):
    with db.conectar() as con:
        if status:
            linhas = con.execute("SELECT * FROM chamados WHERE status = ?", (status,))
        else:
            linhas = con.execute("SELECT * FROM chamados")
        return [dict(linha) for linha in linhas]


@app.get("/chamados/{chamado_id}")
def detalhar_chamado(chamado_id: int):
    with db.conectar() as con:
        return buscar(con, chamado_id)


@app.patch("/chamados/{chamado_id}/status")
def alterar_status(chamado_id: int, dados: NovoStatus):
    with db.conectar() as con:
        atual = buscar(con, chamado_id)["status"]
        if not pode_transicionar(atual, dados.status):
            log.warning("Chamado %s: transição negada %s -> %s", chamado_id, atual, dados.status)
            raise HTTPException(status_code=400, detail=f"Transição não permitida: {atual} -> {dados.status}")
        con.execute("UPDATE chamados SET status = ? WHERE id = ?", (dados.status, chamado_id))
        log.info("Chamado %s: status %s -> %s", chamado_id, atual, dados.status)
        return buscar(con, chamado_id)


@app.delete("/chamados/{chamado_id}", status_code=204)
def remover_chamado(chamado_id: int):
    with db.conectar() as con:
        buscar(con, chamado_id)
        con.execute("DELETE FROM chamados WHERE id = ?", (chamado_id,))
