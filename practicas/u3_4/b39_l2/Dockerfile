FROM python:3.11-slim
WORKDIR /app
ENV PYTHONUNBUFFERED=1 PYTHONDONTWRITEBYTECODE=1
COPY b39_l2/requirements.txt /tmp/requirements.txt
RUN pip install --no-cache-dir -r /tmp/requirements.txt
COPY b39_l1/cadena_b39.py /app/practicas/u3_4/b39_l1/cadena_b39.py
COPY b39_l2/contratos.py b39_l2/cadena_guardada.py b39_l2/api.py b39_l2/interfaz.py /app/practicas/u3_4/b39_l2/
USER 10001
EXPOSE 8000
HEALTHCHECK --interval=3s --timeout=2s --retries=10 CMD ["python", "-c", "import urllib.request; urllib.request.urlopen('http://127.0.0.1:8000/salud', timeout=1).close()"]
