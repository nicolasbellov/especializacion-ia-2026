FROM python:3.11-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1

WORKDIR /app

COPY requirements-runtime.txt .
RUN pip install --no-cache-dir -r requirements-runtime.txt

COPY servicio/ servicio/
COPY gate2/ gate2/
COPY src/ src/

COPY citas_demo.py logging_rag.py servicio_rag.py indexar_corpus.py recuperacion.py ./

COPY data/corpus_b24_l3/ data/corpus_b24_l3/
COPY prompts/booking_core_ai/ prompts/booking_core_ai/

RUN useradd --create-home --uid 10001 app
USER app

EXPOSE 8000

HEALTHCHECK --interval=5s --timeout=3s --retries=3 \
    CMD python -c "import urllib.request as u; u.urlopen('http://127.0.0.1:8000/salud')"

CMD ["uvicorn", "servicio.main:app", "--host", "0.0.0.0", "--port", "8000", "--no-access-log"]