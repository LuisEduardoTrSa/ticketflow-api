# Roteiro da falha controlada

Objetivo: mostrar o pipeline barrando um erro antes de ele chegar à `main`.
O erro: permitir que um chamado fechado seja reaberto.

## 1. Criar a branch

```bash
git checkout main
git pull origin main
git checkout -b fix/permitir-reabrir-chamado
```

## 2. Introduzir o erro

Em `app/regras.py`, troque `"fechado": set(),` por:

```python
    "fechado": {"aberto"},
```

## 3. Enviar e abrir o Pull Request

```bash
git add app/regras.py
git commit -m "fix: permite reabrir chamado fechado"
git push -u origin fix/permitir-reabrir-chamado
```

No GitHub: **Pull requests > New pull request**, de
`fix/permitir-reabrir-chamado` para `main`.

## 4. Ver o pipeline falhar

Na aba **Checks** do PR, o job `ci` falha na etapa de testes:

```
FAILED tests/test_api.py::test_chamado_fechado_nao_pode_ser_reaberto
FAILED tests/test_api.py::test_transicoes_proibidas
```

O job `build-and-push` não roda, então nenhuma imagem com erro é publicada.
Copie o link dessa execução para as **Evidências** do README.

## 5. Corrigir

Volte a linha para `"fechado": set(),` e envie:

```bash
git add app/regras.py
git commit -m "fix: chamado fechado volta a não poder ser reaberto"
git push
```

## 6. Ver o pipeline passar

O mesmo PR roda o pipeline de novo e agora fica verde. Copie o link para as
**Evidências** e feche o PR.
