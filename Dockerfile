FROM python:3.12-slim

WORKDIR /project

COPY requirements.txt .

RUN python3 -m pip install --no-cache-dir -r requirements.txt

RUN groupadd -g 10001 appuser && \
    useradd -u 10001 -g 10001 appuser

COPY app/ app/
COPY alembic.ini .
COPY alembic/ alembic/

USER 10001:10001

EXPOSE 8000

CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]