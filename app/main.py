"""TicketFlow: API simples de Help Desk (rotas, health check e logs)."""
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

Prioridade = Literal["baixa", "media", "alta"]
Status = Literal["aberto", "em_andamento", "fechado"]


class ChamadoNovo(BaseModel):
    titulo: str = Field(min_length=3)
    descricao: str = ""
    prioridade: Prioridade = "media"


class Chamado(ChamadoNovo):
    id: int
    status: Status
    criado_em: str


class NovoStatus(BaseModel):
    status: Status


@asynccontextmanager
async def lifespan(app: FastAPI):
    db.criar_tabela()  # o banco é criado sozinho ao subir a aplicação
    log.info("TicketFlow iniciado (versao=%s)", APP_VERSION)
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
    try:
        resposta = await call_next(request)
    except Exception:
        log.exception("%s %s -> erro interno", request.method, request.url.path)
        return JSONResponse(status_code=500, content={"detail": "Erro interno"})
    ms = (time.perf_counter() - inicio) * 1000
    nivel = logging.WARNING if resposta.status_code >= 400 else logging.INFO
    log.log(nivel, "%s %s -> %s (%.1f ms)", request.method, request.url.path, resposta.status_code, ms)
    return resposta


def buscar_ou_404(con, chamado_id: int):
    linha = con.execute("SELECT * FROM chamados WHERE id = ?", (chamado_id,)).fetchone()
    if linha is None:
        raise HTTPException(status_code=404, detail="Chamado não encontrado")
    return linha


@app.get("/health")
def health():
    """Verifica se a aplicação e o banco estão respondendo."""
    try:
        with db.conectar() as con:
            con.execute("SELECT 1")
    except Exception:
        log.exception("Health check falhou: banco não respondeu")
        return JSONResponse(
            status_code=503,
            content={"status": "erro", "app": "TicketFlow", "versao": APP_VERSION},
        )
    return {"status": "ok", "app": "TicketFlow", "versao": APP_VERSION}


@app.post("/chamados", response_model=Chamado, status_code=201)
def abrir_chamado(dados: ChamadoNovo):
    criado_em = datetime.now(timezone.utc).isoformat(timespec="seconds")
    with db.conectar() as con:
        cursor = con.execute(
            "INSERT INTO chamados (titulo, descricao, prioridade, status, criado_em)"
            " VALUES (?, ?, ?, 'aberto', ?)",
            (dados.titulo, dados.descricao, dados.prioridade, criado_em),
        )
        chamado = buscar_ou_404(con, cursor.lastrowid)
    log.info("Chamado %s criado (prioridade=%s)", chamado["id"], chamado["prioridade"])
    return dict(chamado)


@app.get("/chamados", response_model=list[Chamado])
def listar_chamados(status: Optional[Status] = None):
    with db.conectar() as con:
        if status:
            linhas = con.execute(
                "SELECT * FROM chamados WHERE status = ? ORDER BY id", (status,)
            ).fetchall()
        else:
            linhas = con.execute("SELECT * FROM chamados ORDER BY id").fetchall()
    return [dict(linha) for linha in linhas]


@app.get("/chamados/{chamado_id}", response_model=Chamado)
def detalhar_chamado(chamado_id: int):
    with db.conectar() as con:
        return dict(buscar_ou_404(con, chamado_id))


@app.patch("/chamados/{chamado_id}/status", response_model=Chamado)
def alterar_status(chamado_id: int, dados: NovoStatus):
    with db.conectar() as con:
        atual = buscar_ou_404(con, chamado_id)["status"]
        if not pode_transicionar(atual, dados.status):
            log.warning("Chamado %s: transição negada %s -> %s", chamado_id, atual, dados.status)
            raise HTTPException(
                status_code=400,
                detail=f"Transição não permitida: {atual} -> {dados.status}",
            )
        con.execute("UPDATE chamados SET status = ? WHERE id = ?", (dados.status, chamado_id))
        chamado = buscar_ou_404(con, chamado_id)
    log.info("Chamado %s: status %s -> %s", chamado_id, atual, dados.status)
    return dict(chamado)


@app.delete("/chamados/{chamado_id}", status_code=204)
def remover_chamado(chamado_id: int):
    with db.conectar() as con:
        buscar_ou_404(con, chamado_id)
        con.execute("DELETE FROM chamados WHERE id = ?", (chamado_id,))
    log.info("Chamado %s removido", chamado_id)
