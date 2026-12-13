# CSOC Mini-SOAR

Mini plateforme de détection et de réponse automatisée à une attaque brute force SSH.

## Architecture

```
Log generator (Python) -> Elasticsearch -> Detector (Python) -> Webhook Tines
                                                                    |
                                        Enrich IP -> Triage -> Email + Discord
```

## Stack

| Brique | Rôle |
|---|---|
| Python | Génération de logs, détection, envoi d'alerte |
| Elasticsearch + Kibana (Docker) | Stockage, requêtes, dashboard |
| Tines | Playbook SOAR : enrichissement, triage, notification |
| Git | Versionnage |

## Lancer la démo

1. Installer Docker Desktop et Python 3.11+
2. `python3 -m venv .venv && source .venv/bin/activate`
3. `pip install -r requirements.txt`
4. Créer `.env` à partir de `.env.example` et renseigner `TINES_WEBHOOK_URL`
5. Importer `tines/ssh_brute_force_response.json` dans Tines, puis copier la nouvelle URL du webhook dans `.env` (elle est régénérée à l'import)
6. Créer la credential Tines `discord_webhook` (domaine autorisé : `discord.com`)
7. Importer `kibana/ssh_auth_monitoring.ndjson` (Stack Management > Saved Objects)
8. Lancer `./demo.sh`

## Choix de conception

- Le détecteur calcule la sévérité, Tines ajoute le contexte (enrichissement IP).
- Le verdict vrai/faux positif reste à l'analyste (human in the loop).
- Deux canaux de notification indépendants (e-mail et Discord) pour éviter un point de défaillance unique.
- Sécurité Elasticsearch désactivée pour la démo locale : à activer (TLS, authentification) en production.

## Limites et évolutions

- Mapping Elasticsearch automatique : définir un mapping explicite (type `ip`) en production.
- Détection Tor estimée via `proxy` + `hosting` : utiliser la liste officielle des nœuds de sortie Tor.
- Triage par règles : brancher un LLM par API pour les cas ambigus.