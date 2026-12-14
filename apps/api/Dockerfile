# Image du service des demandes. À construire depuis la racine du dépôt :
#   docker build -f apps/api/Dockerfile -t ugc-api .
FROM python:3.13-slim

ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 PIP_NO_CACHE_DIR=1
WORKDIR /srv

COPY apps/api/requirements.txt apps/api/requirements.txt
RUN pip install -r apps/api/requirements.txt

# La grille de prix est partagée avec le site : une seule source de vérité.
COPY apps/site/src/data/pricing.json apps/site/src/data/site.json apps/site/src/data/
COPY apps/api/app apps/api/app

# Le service ne tourne pas en administrateur.
RUN useradd --create-home --uid 10001 service
USER service

WORKDIR /srv/apps/api
ENV PRICING_PATH=/srv/apps/site/src/data/pricing.json SITE_PATH=/srv/apps/site/src/data/site.json PORT=8000
EXPOSE 8000
CMD ["sh", "-c", "uvicorn app.main:app --host 0.0.0.0 --port ${PORT} --no-server-header"]
