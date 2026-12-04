FROM python:3.12-slim

# Evita geração de arquivos .pyc e ativa logs imediatos no terminal
ENV PYTHONDONTWRITEBYTECODE=1
ENV PYTHONUNBUFFERED=1

WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY app.py .
COPY templates/ ./templates/

EXPOSE 5000

# Executa com Gunicorn para estabilidade em produção/container
CMD ["gunicorn", "--bind", "0.0.0.0:5000", "--workers", "2", "app:app"]