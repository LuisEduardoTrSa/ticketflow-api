"""Acesso ao banco SQLite (biblioteca padrão, sem ORM)."""
import os
import sqlite3
from contextlib import contextmanager


@contextmanager
def conectar():
    # O caminho é lido a cada conexão: assim os testes podem trocar o banco.
    con = sqlite3.connect(os.getenv("DATABASE_PATH", "ticketflow.db"))
    con.row_factory = sqlite3.Row  # permite acessar colunas pelo nome
    try:
        yield con
        con.commit()
    finally:
        con.close()


def criar_tabela():
    """Cria a tabela na inicialização, se ainda não existir."""
    with conectar() as con:
        con.execute(
            """
            CREATE TABLE IF NOT EXISTS chamados (
                id         INTEGER PRIMARY KEY AUTOINCREMENT,
                titulo     TEXT NOT NULL,
                descricao  TEXT NOT NULL DEFAULT '',
                prioridade TEXT NOT NULL,
                status     TEXT NOT NULL,
                criado_em  TEXT NOT NULL
            )
            """
        )
