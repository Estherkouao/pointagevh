#!/bin/bash

set -e

echo "🚀 Démarrage de l'application..."

# ------------------------------------------------------------

# Dossiers media

# ------------------------------------------------------------

mkdir -p /app/media
mkdir -p /app/media/audios
mkdir -p /app/media/videos
mkdir -p /app/media/profile_photos

chmod -R 755 /app/media

# ------------------------------------------------------------

# Attente de la base de données (optionnel)

# ------------------------------------------------------------

echo "🔄 Application des migrations..."
python manage.py migrate --noinput

# ------------------------------------------------------------

# Création du superuser si inexistant

# ------------------------------------------------------------

echo "👤 Vérification du compte administrateur..."

python manage.py shell << EOF
from django.contrib.auth import get_user_model

User = get_user_model()

username = "admin"
email = "[admin@example.com](mailto:admin@example.com)"
password = "admin123"

if not User.objects.filter(username=username).exists():
User.objects.create_superuser(
username=username,
email=email,
password=password
)
print("✅ Superuser créé")
else:
print("ℹ️ Superuser déjà existant")
EOF

# ------------------------------------------------------------

# Fichiers statiques

# ------------------------------------------------------------

echo "📦 Collecte des fichiers statiques..."
python manage.py collectstatic --noinput

# ------------------------------------------------------------

# Gunicorn

# ------------------------------------------------------------

echo "🚀 Lancement Gunicorn..."

exec gunicorn config.wsgi:application 
--bind 0.0.0.0:${PORT:-8000} 
--workers 3 
--timeout 600
