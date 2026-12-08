"""Testes da API e das regras de negócio."""
import pytest
from fastapi.testclient import TestClient

from app.main import app
from app.regras import pode_transicionar


@pytest.fixture
def client(tmp_path, monkeypatch):
    # Cada teste usa um banco temporário e isolado.
    monkeypatch.setenv("DATABASE_PATH", str(tmp_path / "teste.db"))
    with TestClient(app) as c:  # o "with" dispara a criação da tabela
        yield c


def criar(client, titulo="Impressora não liga", prioridade="media"):
    return client.post("/chamados", json={"titulo": titulo, "prioridade": prioridade})


def mudar_status(client, chamado_id, status):
    return client.patch(f"/chamados/{chamado_id}/status", json={"status": status})


# 1
def test_criar_chamado_retorna_201_e_status_aberto(client):
    r = criar(client)
    assert r.status_code == 201
    assert r.json()["status"] == "aberto"


# 2
def test_titulo_curto_retorna_422(client):
    assert criar(client, titulo="ab").status_code == 422


# 3
def test_prioridade_invalida_retorna_422(client):
    assert criar(client, prioridade="urgente").status_code == 422


# 4
def test_listar_com_filtro_de_status(client):
    criar(client, titulo="Chamado aberto")
    id_fechado = criar(client, titulo="Chamado fechado").json()["id"]
    mudar_status(client, id_fechado, "fechado")

    r = client.get("/chamados", params={"status": "fechado"})
    assert r.status_code == 200
    assert [c["id"] for c in r.json()] == [id_fechado]
    assert len(client.get("/chamados").json()) == 2


# 5
def test_transicao_valida_aberto_para_em_andamento(client):
    chamado_id = criar(client).json()["id"]
    r = mudar_status(client, chamado_id, "em_andamento")
    assert r.status_code == 200
    assert r.json()["status"] == "em_andamento"


# 6
def test_chamado_fechado_nao_pode_ser_reaberto(client):
    chamado_id = criar(client).json()["id"]
    mudar_status(client, chamado_id, "fechado")
    r = mudar_status(client, chamado_id, "aberto")
    assert r.status_code == 400
    assert client.get(f"/chamados/{chamado_id}").json()["status"] == "fechado"


# 7
def test_chamado_inexistente_retorna_404(client):
    assert client.get("/chamados/999").status_code == 404


# 8
def test_health_retorna_200_e_ok(client):
    r = client.get("/health")
    assert r.status_code == 200
    assert r.json()["status"] == "ok"
    assert r.json()["app"] == "TicketFlow"


def test_remover_chamado(client):
    chamado_id = criar(client).json()["id"]
    assert client.delete(f"/chamados/{chamado_id}").status_code == 204
    assert client.get(f"/chamados/{chamado_id}").status_code == 404


def test_health_retorna_503_sem_banco(client, tmp_path, monkeypatch):
    # Aponta o banco para uma pasta que não existe: a conexão falha.
    monkeypatch.setenv("DATABASE_PATH", str(tmp_path / "nao_existe" / "x.db"))
    assert client.get("/health").status_code == 503


# Testes unitários diretos da regra de transição (sem passar pela API)
@pytest.mark.parametrize(
    "atual, novo, esperado",
    [
        ("aberto", "em_andamento", True),
        ("aberto", "fechado", True),
        ("em_andamento", "fechado", True),
        ("em_andamento", "aberto", False),
        ("fechado", "aberto", False),
        ("fechado", "em_andamento", False),
        ("aberto", "aberto", False),
    ],
)
def test_regra_de_transicao(atual, novo, esperado):
    assert pode_transicionar(atual, novo) is esperado
