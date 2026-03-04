#!/bin/bash

# Script de démarrage pour l'application de gestion locative

echo "=== Installation des dépendances ==="
pip3 install -r requirements.txt

echo "=== Installation des dépendances supplémentaires ==="
pip3 install python-decouple dj-database-url

echo "=== Migrations de la base de données ==="
python3 manage.py makemigrations
python3 manage.py migrate

echo "=== Création du superutilisateur (optionnel) ==="
echo "Voulez-vous créer un superutilisateur ? (y/n)"
read -r response
if [[ "$response" =~ ^([yY][eE][sS]|[yY])$ ]]; then
    python3 manage.py createsuperuser
fi

echo "=== Collecte des fichiers statiques ==="
python3 manage.py collectstatic --noinput

echo "=== Démarrage du serveur de développement ==="
echo "Le serveur sera accessible sur http://127.0.0.1:8000"
python3 manage.py runserver 0.0.0.0:8000

