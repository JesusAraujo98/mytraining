FROM python:3.12-slim

# Sin shell de root en runtime — el proceso corre como usuario sin privilegios
RUN useradd --create-home --uid 1000 pilon

WORKDIR /srv/auth-service

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY app ./app
COPY migrations ./migrations
COPY alembic.ini .

USER pilon
EXPOSE 8080

# Las migraciones NO corren aquí — van en un Job/initContainer aparte
# con: alembic upgrade head  (misma imagen, ver infra-requirements.md)
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8080"]
