FROM python:3.12-slim

# Vincula a imagem do GHCR ao repositório no GitHub
LABEL org.opencontainers.image.source=https://github.com/LuisEduardoTrSa/ticketflow-api

# Versão recebida no build (pipeline) e exposta para a aplicação
ARG APP_VERSION=dev
ENV APP_VERSION=${APP_VERSION} \
    DATABASE_PATH=/data/ticketflow.db \
    PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1

WORKDIR /app

# Só as dependências de produção, com versão fixa (sem pytest, bandit etc.)
RUN pip install --no-cache-dir fastapi==0.165.2 uvicorn==0.56.0

COPY main.py .

# Usuário sem privilégios, dono apenas da pasta do banco
RUN useradd --create-home appuser && mkdir /data && chown appuser /data
USER appuser

EXPOSE 8000

# Health check sem instalar curl: usa o próprio Python
HEALTHCHECK --interval=30s --timeout=5s --start-period=5s --retries=3 \
    CMD ["python", "-c", "import urllib.request; urllib.request.urlopen('http://localhost:8000/health', timeout=3)"]

# --no-access-log: o middleware da aplicação já registra cada requisição
CMD ["uvicorn", "main:app", "--host", "0.0.0.0", "--port", "8000", "--no-access-log"]
