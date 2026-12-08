# Roteiro da falha controlada

Objetivo: mostrar o pipeline **barrando um erro de regra de negócio** antes
de ele chegar à `main`, e depois aprovando a correção.

A falha: permitir que um chamado `fechado` seja reaberto. O teste 6
(`test_chamado_fechado_nao_pode_ser_reaberto`) existe exatamente para impedir isso.

## 1. Criar a branch

```bash
git checkout main
git pull origin main
git checkout -b fix/permitir-reabrir-chamado
```

## 2. Introduzir o erro

Em `app/regras.py`, troque a linha do status `fechado`:

```python
# antes
    "fechado": set(),

# depois (ERRADO de propósito)
    "fechado": {"aberto"},
```

## 3. Commit e push

```bash
git add app/regras.py
git commit -m "fix: permite reabrir chamado fechado"
git push -u origin fix/permitir-reabrir-chamado
```

## 4. Abrir o Pull Request

Pelo site: **Pull requests > New pull request**, base `main`, compare
`fix/permitir-reabrir-chamado`. Ou pelo GitHub CLI:

```bash
gh pr create --base main --title "fix: permite reabrir chamado fechado" --body "Falha controlada para demonstração do pipeline."
```

## 5. Ver o pipeline falhar

Na aba **Checks** do PR (ou em **Actions**), o job `ci` fica vermelho na
etapa **Testes (pytest)**. No log aparecem:

```
FAILED tests/test_api.py::test_chamado_fechado_nao_pode_ser_reaberto - assert 200 == 400
FAILED tests/test_api.py::test_regra_de_transicao[fechado-aberto-False]
```

O que observar e registrar:

- o teste de API (teste 6) e o teste unitário da mesma regra falham;
- o job `build-and-push` **não roda**: nenhuma imagem com o erro é publicada;
- com a `main` protegida, o botão de merge fica bloqueado;
- o relatório `relatorio-testes` fica disponível em **Artifacts**.

Copie o link dessa execução para a seção **Evidências** do README.

## 6. Corrigir

Em `app/regras.py`, volte a linha ao original:

```python
    "fechado": set(),
```

```bash
git add app/regras.py
git commit -m "fix: chamado fechado volta a não poder ser reaberto"
git push
```

## 7. Ver o pipeline passar

O push atualiza o mesmo PR e dispara o pipeline de novo; agora o job `ci`
fica verde. Copie o link dessa execução para as **Evidências**.

## 8. Encerrar

Como a branch termina com o mesmo conteúdo da `main`, o PR pode ser fechado
sem merge:

```bash
gh pr close fix/permitir-reabrir-chamado --delete-branch
git checkout main
```

## (Opcional) Conferir localmente antes

```bash
pytest
```

Com o erro do passo 2, o `pytest` local já mostra as mesmas duas falhas.
