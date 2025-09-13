# Utiliser l'image Python officielle
FROM python:3.10-bullseye
ENV DEBIAN_FRONTEND=noninteractive

# Installer supervisor
RUN apt-get update && \
    apt-get install -y --no-install-recommends \
        supervisor \
        default-jre \
        libreoffice-writer && \
    rm -rf /var/lib/apt/lists/*
# Créer un dossier de travail
WORKDIR /app

# Copier les fichiers requirements
COPY requirements.txt /app/

# Installer les dépendances Python
RUN pip install --no-cache-dir -r requirements.txt

# Copier tout le contenu du projet dans /app
COPY . /app

# Créer le dossier logs et définir les permissions
RUN mkdir -p /app/logs && chmod -R 777 /app/logs

# Copier notre fichier de config supervisord (on va le créer dans la suite)
COPY supervisord.conf /etc/supervisor/conf.d/supervisord.conf

# Exposer le port 80 pour Flask
EXPOSE 80

# Lancer supervisord
CMD ["/usr/bin/supervisord", "-c", "/etc/supervisor/conf.d/supervisord.conf"]
