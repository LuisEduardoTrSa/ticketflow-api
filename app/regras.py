"""Regras de negócio do TicketFlow."""

# Para cada status atual, quais são os próximos status permitidos.
# Chamado fechado não pode ser reaberto nem alterado.
TRANSICOES = {
    "aberto": {"em_andamento", "fechado"},
    "em_andamento": {"fechado"},
    "fechado": set(),
}


def pode_transicionar(atual: str, novo: str) -> bool:
    """Diz se um chamado pode sair do status `atual` para o status `novo`."""
    return novo in TRANSICOES.get(atual, set())
