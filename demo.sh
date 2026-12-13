#!/usr/bin/env bash
# demo.sh : rejoue la démo complète en une commande
# Chaîne : Docker (ELK) -> logs simulés -> détection Python -> webhook Tines
# Usage : ./demo.sh

set -e                      # arrête le script à la première erreur
cd "$(dirname "$0")"        # se place à la racine du projet
source .venv/bin/activate   # active l'environnement Python

# 1. Démarrer ELK et attendre qu'Elasticsearch réponde
echo "[1/4] Démarrage d'ELK..."
docker compose up -d
until curl -s http://localhost:9200 >/dev/null; do sleep 2; done

# 2. Repartir d'un index propre (sinon le détecteur compterait 24, 36... échecs)
#    "|| true" : on ignore l'erreur si l'index n'existe pas encore
echo "[2/4] Nettoyage des anciens logs..."
curl -s -X DELETE http://localhost:9200/auth-logs >/dev/null || true

# 3. Générer le trafic normal et l'attaque brute force
echo "[3/4] Génération des logs..."
python src/log_generator.py

# 4. Détecter l'attaque et envoyer l'alerte à Tines
#    Tines enchaîne ensuite : Enrich IP -> Triage -> Notify analyst
echo "[4/4] Détection et envoi à Tines..."
python src/detector.py

echo "Démo terminée. Vérifie Tines (Events) et ta boîte mail."