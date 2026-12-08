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
    criar(client)
    id_fechado = criar(client).json()["id"]
    mudar_status(client, id_fechado, "fechado")
    r = client.get("/chamados", params={"status": "fechado"})
    assert [c["id"] for c in r.json()] == [id_fechado]


# 5
def test_transicao_valida_aberto_para_em_andamento(client):
    r = mudar_status(client, criar(client).json()["id"], "em_andamento")
    assert r.status_code == 200
    assert r.json()["status"] == "em_andamento"


# 6
def test_chamado_fechado_nao_pode_ser_reaberto(client):
    chamado_id = criar(client).json()["id"]
    mudar_status(client, chamado_id, "fechado")
    assert mudar_status(client, chamado_id, "aberto").status_code == 400


# 7
def test_chamado_inexistente_retorna_404(client):
    assert client.get("/chamados/999").status_code == 404


# 8
def test_health_retorna_200_e_ok(client):
    r = client.get("/health")
    assert r.status_code == 200
    assert r.json()["status"] == "ok"


# Testes unitários diretos da regra de transição (sem passar pela API)
def test_transicoes_permitidas():
    assert pode_transicionar("aberto", "em_andamento")
    assert pode_transicionar("aberto", "fechado")
    assert pode_transicionar("em_andamento", "fechado")


def test_transicoes_proibidas():
    assert not pode_transicionar("fechado", "aberto")
    assert not pode_transicionar("fechado", "em_andamento")
    assert not pode_transicionar("em_andamento", "aberto")
