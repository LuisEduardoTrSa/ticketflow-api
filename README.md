# TicketFlow

[![CI/CD](https://github.com/LuisEduardoTrSa/ticketflow-api/actions/workflows/ci-cd.yml/badge.svg)](https://github.com/LuisEduardoTrSa/ticketflow-api/actions/workflows/ci-cd.yml)

API simples de **Help Desk** para abertura e acompanhamento de chamados.
Trabalho da disciplina **Integração DevOps**. O objetivo não é a complexidade
do sistema, e sim demonstrar práticas de **DevOps e DevSecOps**: versionamento,
testes automatizados, pipeline de CI/CD, artefato versionado, deploy com
rollback, segurança e monitoramento.

Repositório: <https://github.com/LuisEduardoTrSa/ticketflow-api>

## Rodando em 1 minuto

Só é preciso ter o Docker instalado. Não precisa criar `.env` nem configurar banco.

```bash
git clone https://github.com/LuisEduardoTrSa/ticketflow-api.git
cd ticketflow-api
docker compose up --build
```

Abra <http://localhost:8000/docs> (Swagger) para usar a API pelo navegador.

## Integrantes

- Luís Eduardo Santos Trindade
- João Pedro Ferreira de Araújo

## Funcionalidades

| Método | Rota                    | O que faz                                          |
| ------ | ----------------------- | -------------------------------------------------- |
| POST   | `/chamados`             | Abre um chamado (status inicial `aberto`)          |
| GET    | `/chamados`             | Lista os chamados, com filtro opcional `?status=`  |
| GET    | `/chamados/{id}`        | Detalha um chamado (404 se não existir)            |
| PATCH  | `/chamados/{id}/status` | Altera o status respeitando as regras              |
| DELETE | `/chamados/{id}`        | Remove um chamado                                  |
| GET    | `/health`               | Situação da aplicação e do banco                   |

Regras de negócio:

- `titulo` é obrigatório e tem no mínimo 3 caracteres (senão, 422);
- `prioridade` aceita apenas `baixa`, `media` ou `alta` (senão, 422);
- transições permitidas: `aberto -> em_andamento -> fechado` e `aberto -> fechado`;
- chamado `fechado` não pode ser reaberto nem alterado (400).

## Tecnologias utilizadas

- **Python 3.12**, **FastAPI** e **Uvicorn**
- **SQLite** pelo módulo `sqlite3` da biblioteca padrão (sem ORM)
- **pytest** + `TestClient` do FastAPI (httpx)
- **Docker** e **Docker Compose**
- **GitHub Actions** (CI/CD) e **GitHub Container Registry – GHCR** (artefato)
- **pip-audit**, **Bandit** e **Trivy** (segurança)

Estrutura do projeto:

```
app/main.py               rotas, /health e configuração de logs
app/db.py                 conexão SQLite e criação automática da tabela
app/regras.py             regras de negócio (transições de status)
tests/test_api.py         testes da API e das regras
Dockerfile                imagem da aplicação
docker-compose.yml        desenvolvimento (build local)
docker-compose.prod.yml   implantação (imagem do GHCR)
.github/workflows/ci-cd.yml   pipeline
```

## Como executar sem Docker

Requer Python 3.12 ou superior.

Windows (PowerShell):

```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements-dev.txt
uvicorn app.main:app --reload
```

Linux/macOS:

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements-dev.txt
uvicorn app.main:app --reload
```

O arquivo `ticketflow.db` é criado sozinho na primeira execução.

## Como rodar direto da imagem publicada

```bash
docker run -p 8000:8000 ghcr.io/luiseduardotrsa/ticketflow-api:latest
```

## Como testar a API

Os exemplos usam `curl` (no PowerShell do Windows, use `curl.exe`).
Também é possível testar tudo pelo Swagger em <http://localhost:8000/docs>.

```bash
# Health check
curl http://localhost:8000/health

# Abrir chamado
curl -X POST http://localhost:8000/chamados \
  -H "Content-Type: application/json" \
  -d '{"titulo": "Impressora sem toner", "descricao": "Sala 12", "prioridade": "alta"}'

# Listar todos / filtrar por status
curl http://localhost:8000/chamados
curl "http://localhost:8000/chamados?status=aberto"

# Detalhar o chamado 1
curl http://localhost:8000/chamados/1

# Alterar status (aberto -> em_andamento)
curl -X PATCH http://localhost:8000/chamados/1/status \
  -H "Content-Type: application/json" \
  -d '{"status": "em_andamento"}'

# Remover
curl -X DELETE http://localhost:8000/chamados/1
```

## Como rodar os testes

```bash
pip install -r requirements-dev.txt
pytest
```

Cada teste usa um banco SQLite temporário e isolado, então nada precisa ser
configurado. Os mesmos comandos de segurança do pipeline também rodam localmente:

```bash
pip-audit -r requirements.txt
bandit -r app
```

## Estratégia de branches e commits

Usamos **GitHub Flow**:

1. a `main` é protegida e sempre está em estado implantável;
2. todo trabalho nasce em uma branch curta: `feature/...` ou `fix/...`;
3. a branch vira um **Pull Request** para a `main`;
4. o pipeline roda no PR e o **outro integrante revisa**;
5. com pipeline verde e revisão aprovada, faz-se o merge.

Commits seguem **Conventional Commits**:

| Prefixo | Uso                               |
| ------- | --------------------------------- |
| `feat:` | nova funcionalidade               |
| `fix:`  | correção de erro                  |
| `test:` | testes                            |
| `ci:`   | pipeline e automação              |
| `docs:` | documentação                      |

## Pipeline (GitHub Actions)

Arquivo: [.github/workflows/ci-cd.yml](.github/workflows/ci-cd.yml).
Gatilhos: push na `main`, Pull Request para a `main` e tags `v*`.

**Job 1 – `ci`** (roda sempre):

1. checkout do código;
2. Python 3.12 com cache do pip;
3. instalação de `requirements-dev.txt`;
4. `pytest` com saída detalhada e relatório JUnit XML;
5. upload do relatório como artifact do Actions (mesmo se os testes falharem);
6. `pip-audit`: procura vulnerabilidades conhecidas nas dependências;
7. `bandit -r app`: análise estática de segurança do código.

Se qualquer etapa falhar, o pipeline falha e o job seguinte não roda.

**Job 2 – `build-and-push`** (só em push na `main` ou tag `v*`, nunca em PR):

1. login no GHCR com o `GITHUB_TOKEN` temporário do próprio Actions;
2. geração das tags da imagem (SHA curto, `latest`, versão);
3. build da imagem e push para o GHCR, gravando a versão em `APP_VERSION`;
4. scan da imagem com Trivy, falhando em vulnerabilidade `CRITICAL` com correção disponível.

## Build, teste, entrega e implantação

| Etapa           | Neste projeto                                                                                       |
| --------------- | --------------------------------------------------------------------------------------------------- |
| **Build**       | `docker build`: empacota código + dependências em uma imagem                                        |
| **Teste**       | `pytest`, `pip-audit` e `bandit` no job `ci`; Trivy na imagem                                       |
| **Entrega**     | push da imagem versionada no GHCR: o artefato fica pronto para ser implantado (automático)          |
| **Implantação** | `docker compose -f docker-compose.prod.yml up -d` no servidor: coloca o artefato em execução (manual) |

Ou seja: praticamos **entrega contínua** (todo commit na `main` gera um
artefato implantável) com **implantação manual** por um comando.

## Artefato (GHCR)

O **GitHub Container Registry** é o registro de imagens Docker do GitHub. O
artefato deste projeto é a imagem, publicada em:

<https://github.com/LuisEduardoTrSa/ticketflow-api/pkgs/container/ticketflow-api>

Tags geradas pelo pipeline e sua rastreabilidade:

| Tag           | Quando é gerada         | Para que serve                                           |
| ------------- | ----------------------- | -------------------------------------------------------- |
| `sha-abc1234` | todo push               | aponta o commit exato que gerou a imagem                 |
| `latest`      | push na `main` e tags   | a versão mais recente                                    |
| `v1.0.0`      | tag git `v1.0.0`        | versão estável e imutável, usada em deploy e rollback    |

A imagem também carrega a versão dentro dela: o `/health` devolve o campo
`versao`, permitindo conferir o que está realmente rodando.

## Deploy, atualização e rollback

O deploy usa apenas o artefato do GHCR, sem código-fonte. O servidor só
precisa do arquivo `docker-compose.prod.yml`.

Linux/macOS:

```bash
# Deploy da versão 1.0.0
IMAGE_TAG=v1.0.0 docker compose -f docker-compose.prod.yml up -d

# Atualização para a 1.1.0
IMAGE_TAG=v1.1.0 docker compose -f docker-compose.prod.yml up -d

# Rollback: volta para a 1.0.0
IMAGE_TAG=v1.0.0 docker compose -f docker-compose.prod.yml up -d
```

Windows (PowerShell):

```powershell
$env:IMAGE_TAG = "v1.0.0"; docker compose -f docker-compose.prod.yml up -d
```

Para publicar uma nova versão:

```bash
git tag v1.1.0
git push origin v1.1.0
```

Os dados ficam no volume `ticketflow-data`, então sobrevivem à troca de versão.

## Infraestrutura necessária

- uma máquina com **Docker** e **Docker Compose**;
- **porta 8000** liberada;
- acesso de saída a `ghcr.io` para baixar a imagem.

Variáveis de ambiente (todas opcionais):

| Variável        | Padrão                                         | Descrição                               |
| --------------- | ---------------------------------------------- | --------------------------------------- |
| `DATABASE_PATH` | `ticketflow.db` (no Docker: `/data/ticketflow.db`) | caminho do arquivo SQLite           |
| `LOG_LEVEL`     | `INFO`                                         | nível dos logs                          |
| `APP_VERSION`   | `dev`                                          | versão; preenchida no build da imagem   |
| `IMAGE_TAG`     | `latest`                                       | tag usada pelo `docker-compose.prod.yml`|

## Segurança

| Prática                 | Como contribui                                                                                              |
| ----------------------- | ----------------------------------------------------------------------------------------------------------- |
| `GITHUB_TOKEN`/Secrets  | o login no GHCR usa um token temporário criado pelo Actions; nenhuma senha fica no código ou no YAML         |
| Permissões mínimas      | o workflow tem só `contents: read`; apenas o job de publicação recebe `packages: write`                      |
| `.env` fora do repo     | o `.env` está no `.gitignore` e no `.dockerignore`; só o `.env.example` (sem segredos) é versionado          |
| Usuário não-root        | o container roda como `appuser`; uma falha na aplicação não dá privilégios de administrador                  |
| **pip-audit**           | bloqueia a entrega se alguma dependência tiver vulnerabilidade conhecida                                    |
| **Bandit**              | analisa o código Python atrás de padrões inseguros (ex.: SQL montado com strings, senhas fixas)             |
| **Trivy**               | examina a imagem final (sistema + bibliotecas) e falha em vulnerabilidade crítica                            |
| Imagem enxuta           | base `python:3.12-slim`, só dependências de produção, sem testes nem `.git` dentro da imagem                 |
| SQL parametrizado       | todas as consultas usam `?`, evitando injeção de SQL                                                         |

## Monitoramento

- **`GET /health`**: devolve `{"status": "ok", "app": "TicketFlow", "versao": "..."}`
  e testa o banco; devolve **503** se o banco não responder.
- **Healthcheck do Docker**: o container chama `/health` a cada 30 s e fica
  marcado como `healthy` ou `unhealthy`.
- **Logs**: cada requisição gera uma linha com método, rota, status code e
  tempo. Criação de chamado e mudança de status são `INFO`; requisições
  negadas são `WARNING`; erros internos são `ERROR`.

Como identificar uma falha depois do deploy:

```bash
# 1. O container está de pé e saudável? (coluna STATUS: healthy / unhealthy)
docker compose -f docker-compose.prod.yml ps

# 2. O que a aplicação registrou?
docker compose -f docker-compose.prod.yml logs --tail 50

# 3. A API responde e está na versão esperada?
curl http://localhost:8000/health
```

Se o status for `unhealthy` ou o `/health` devolver erro, faz-se o rollback
trocando o `IMAGE_TAG` para a versão anterior.

## Evidências

| Evidência                               | Link                     |
| --------------------------------------- | ------------------------ |
| Execução com sucesso (push na `main`)   | _(colar o link do run)_  |
| Execução com sucesso (tag `v1.0.0`)     | _(colar o link do run)_  |
| Execução com **falha** (PR da falha)    | _(colar o link do run)_  |
| Execução após a correção                | _(colar o link do run)_  |

**Explicação da falha:** _(preencher após executar o [ROTEIRO_FALHA.md](ROTEIRO_FALHA.md):
qual alteração foi feita, qual teste falhou e a mensagem exibida.)_

**Explicação da correção:** _(preencher: commit que corrigiu e resultado do pipeline.)_
