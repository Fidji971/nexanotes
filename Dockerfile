# ---- Étape 1 : build -------------------------------------------------------
# Les dépendances sont installées ici, dans un environnement virtuel isolé.
# Rien de cette étape (cache pip, fichiers temporaires) n'arrive dans l'image finale,
# seul /opt/venv est recopié.
# Image de base épinglée par digest : un tag comme 3.12-slim peut être déplacé ;
# la mise à jour du digest se fait volontairement, par une PR relue
FROM python:3.12-slim@sha256:5b5fe805d367f8f5a359ded6ab2652b7f9a206453ee6ee789c0045ba6ec15016 AS build

WORKDIR /build
COPY requirements.txt .
RUN python -m venv /opt/venv \
 && /opt/venv/bin/pip install --no-cache-dir -r requirements.txt

# ---- Étape 2 : exécution ---------------------------------------------------
FROM python:3.12-slim@sha256:5b5fe805d367f8f5a359ded6ab2652b7f9a206453ee6ee789c0045ba6ec15016

ENV PATH="/opt/venv/bin:$PATH" \
    PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    NEXANOTES_DB=/app/data/nexanotes.db

# Correctifs de sécurité Debian publiés après la construction de l'image de base
# (openssl, zstd… signalés par image-scan). On ne garde pas les index apt dans l'image.
RUN apt-get update \
 && apt-get upgrade -y --no-install-recommends \
 && rm -rf /var/lib/apt/lists/*

# Utilisateur dédié, non root, avec un UID élevé et non nul
RUN useradd --uid 10001 --no-create-home --shell /usr/sbin/nologin nexanotes

WORKDIR /app
COPY --from=build /opt/venv /opt/venv
# Le code appartient à root et reste en lecture seule pour l'utilisateur applicatif
COPY app/ ./app/
COPY wsgi.py .
# Seul le dossier de la base SQLite est accessible en écriture
RUN mkdir -p /app/data && chown 10001:10001 /app/data

USER 10001

EXPOSE 5000
# --no-control-socket : interface d'administration de gunicorn inutile ici (et qui
# voudrait écrire dans un HOME que l'utilisateur non root n'a pas)
CMD ["gunicorn", "--no-control-socket", "-b", "0.0.0.0:5000", "wsgi:app"]
