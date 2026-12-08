# TicketFlow

[![CI/CD](https://github.com/LuisEduardoTrSa/ticketflow-api/actions/workflows/ci-cd.yml/badge.svg)](https://github.com/LuisEduardoTrSa/ticketflow-api/actions/workflows/ci-cd.yml)

API simples de **Help Desk** para abertura e acompanhamento de chamados,
feita para a disciplina **Integração DevOps**. O objetivo é demonstrar
práticas de DevOps e DevSecOps, não a complexidade do sistema.

Repositório: <https://github.com/LuisEduardoTrSa/ticketflow-api>

**Integrantes:** Luís Eduardo Santos Trindade e João Pedro Ferreira de Araújo

## Rodando em 1 minuto

Só precisa do Docker. Não é preciso criar `.env` nem configurar banco.

```bash
docker compose up --build
```

Depois abra <http://localhost:8000/docs>.

## Funcionalidades

| Método | Rota                    | O que faz                                 |
| ------ | ----------------------- | ----------------------------------------- |
| POST   | `/chamados`             | Abre um chamado (status `aberto`)         |
| GET    | `/chamados`             | Lista, com filtro opcional `?status=`     |
| GET    | `/chamados/{id}`        | Detalha (404 se não existir)              |
| PATCH  | `/chamados/{id}/status` | Altera o status respeitando as regras     |
| DELETE | `/chamados/{id}`        | Remove                                    |
| GET    | `/health`               | Situação da aplicação e do banco          |

Regras: título com no mínimo 3 caracteres; prioridade `baixa`, `media` ou
`alta`; transições `aberto -> em_andamento -> fechado` e `aberto -> fechado`;
chamado fechado não pode ser reaberto (400).

## Tecnologias

Python 3.12, FastAPI, Uvicorn, SQLite (`sqlite3`), pytest, Docker, Docker
Compose, GitHub Actions, GHCR, pip-audit, Bandit e Trivy.

## Como executar sem Docker

```bash
python -m venv .venv
.venv\Scripts\Activate.ps1      # Windows (PowerShell)
source .venv/bin/activate       # Linux/macOS
pip install -r requirements-dev.txt
uvicorn app.main:app --reload
```

## Como rodar direto da imagem publicada

```bash
docker run -p 8000:8000 ghcr.io/luiseduardotrsa/ticketflow-api:latest
```

## Como testar a API

Pelo Swagger em <http://localhost:8000/docs> ou com `curl`
(no PowerShell, use `curl.exe`):

```bash
curl http://localhost:8000/health

curl -X POST http://localhost:8000/chamados -H "Content-Type: application/json" \
  -d '{"titulo": "Impressora sem toner", "descricao": "Sala 12", "prioridade": "alta"}'

curl http://localhost:8000/chamados
curl "http://localhost:8000/chamados?status=aberto"
curl http://localhost:8000/chamados/1

curl -X PATCH http://localhost:8000/chamados/1/status -H "Content-Type: application/json" \
  -d '{"status": "em_andamento"}'

curl -X DELETE http://localhost:8000/chamados/1
```

## Como rodar os testes

```bash
pip install -r requirements-dev.txt
pytest
```

Cada teste usa um banco temporário, então não há nada para configurar.

## Branches e commits

**GitHub Flow:** a `main` é protegida; o trabalho é feito em branches
`feature/*` e `fix/*` e entra na `main` por Pull Request, com o pipeline
aprovado e a revisão do outro integrante.

**Conventional Commits:** `feat:`, `fix:`, `test:`, `ci:`, `docs:`.

## Pipeline

Arquivo [.github/workflows/ci-cd.yml](.github/workflows/ci-cd.yml).
Roda em push na `main`, Pull Request para a `main` e tags `v*`.

**Job `ci`** (sempre): checkout → Python 3.12 → instala dependências →
`pytest` (gera relatório JUnit, enviado como artifact) → `pip-audit` →
`bandit`. Se algo falhar, o pipeline para aqui.

**Job `build-and-push`** (só push na `main` ou tag, nunca em PR): login no
GHCR → gera as tags → build e push da imagem → scan com Trivy (falha em
vulnerabilidade `CRITICAL`).

## Build, teste, entrega e implantação

- **Build:** `docker build` empacota código e dependências em uma imagem.
- **Teste:** `pytest`, `pip-audit`, `bandit` e Trivy verificam o que foi construído.
- **Entrega:** o pipeline publica a imagem no GHCR, pronta para implantar (automático).
- **Implantação:** `docker compose -f docker-compose.prod.yml up -d` coloca a imagem para rodar (manual).

## Artefato

O artefato é a imagem Docker, publicada no **GHCR** (registro de imagens do GitHub):
<https://github.com/LuisEduardoTrSa/ticketflow-api/pkgs/container/ticketflow-api>

Rastreabilidade pelas tags: `sha-abc1234` aponta o commit exato, `latest` é
a mais recente e `v1.0.0` é uma versão fixa. O `/health` mostra a versão em
execução no campo `versao`.

## Deploy, atualização e rollback

Basta trocar o `IMAGE_TAG`:

```bash
IMAGE_TAG=v1.0.0 docker compose -f docker-compose.prod.yml up -d   # deploy
IMAGE_TAG=v1.1.0 docker compose -f docker-compose.prod.yml up -d   # atualização
IMAGE_TAG=v1.0.0 docker compose -f docker-compose.prod.yml up -d   # rollback
```

No PowerShell: `$env:IMAGE_TAG = "v1.0.0"; docker compose -f docker-compose.prod.yml up -d`

Nova versão: `git tag v1.1.0` e `git push origin v1.1.0`.

## Infraestrutura necessária

Uma máquina com Docker e a porta 8000 livre. Variáveis de ambiente, todas
opcionais (ver [.env.example](.env.example)):

| Variável        | Padrão          | Descrição                          |
| --------------- | --------------- | ---------------------------------- |
| `DATABASE_PATH` | `ticketflow.db` | arquivo do SQLite                  |
| `LOG_LEVEL`     | `INFO`          | nível dos logs                     |
| `APP_VERSION`   | `dev`           | preenchida no build da imagem      |
| `IMAGE_TAG`     | `latest`        | versão usada no deploy             |

## Segurança

- **GITHUB_TOKEN:** o login no GHCR usa o token temporário do Actions; não há senha no código nem no YAML.
- **`.env` fora do repositório:** está no `.gitignore`; só o `.env.example` é versionado.
- **Usuário não-root:** o container roda como `appuser`, limitando o dano de uma invasão.
- **pip-audit:** barra dependências com vulnerabilidade conhecida.
- **Bandit:** procura padrões inseguros no código Python.
- **Trivy:** examina a imagem final e barra vulnerabilidades críticas.

## Monitoramento

- `GET /health` responde 200 com `"status": "ok"`, ou 503 se o banco falhar.
- O Docker chama o `/health` sozinho e marca o container como `healthy` ou `unhealthy`.
- Os logs registram cada requisição (método, rota, status e tempo), criação de chamado, mudança de status e erros.

Para identificar falha após o deploy:

```bash
docker compose -f docker-compose.prod.yml ps      # healthy ou unhealthy?
docker compose -f docker-compose.prod.yml logs    # o que aconteceu?
```

Se estiver `unhealthy`, faz-se o rollback para a versão anterior.

## Evidências

- Pipeline com sucesso: _(colar link)_
- Pipeline com falha: _(colar link)_
- Explicação da falha e da correção: _(preencher após seguir o [ROTEIRO_FALHA.md](ROTEIRO_FALHA.md))_
