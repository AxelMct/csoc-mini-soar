"""Détecteur de brute force SSH.

Interroge Elasticsearch, repère les IP avec trop d'échecs de connexion
sur une fenêtre de temps, puis envoie une alerte au webhook Tines.
"""
import os
from datetime import datetime, timezone

import requests
from dotenv import load_dotenv
from elasticsearch import Elasticsearch

load_dotenv()  # charge les variables du fichier .env

ES_URL = os.getenv("ES_URL", "http://localhost:9200")
TINES_WEBHOOK_URL = os.getenv("TINES_WEBHOOK_URL")
INDEX = "auth-logs"
THRESHOLD = 5      # nombre d'échecs à partir duquel on alerte
WINDOW = "60m"     # fenêtre d'analyse


def find_brute_force(es):
    """Retourne les IP dépassant le seuil d'échecs dans la fenêtre."""
    response = es.search(
        index=INDEX,
        size=0,  # on veut seulement les agrégations, pas les documents
        query={
            "bool": {
                "filter": [
                    {"range": {"@timestamp": {"gte": f"now-{WINDOW}"}}},
                    {"term": {"event.outcome.keyword": "failure"}},
                ]
            }
        },
        aggs={
            "by_ip": {
                "terms": {"field": "source.ip.keyword", "min_doc_count": THRESHOLD},
                "aggs": {"users": {"terms": {"field": "user.name.keyword"}}},
            }
        },
    )
    return response["aggregations"]["by_ip"]["buckets"]


def build_alert(bucket):
    """Transforme un résultat d'agrégation en alerte structurée."""
    attempts = bucket["doc_count"]
    return {
        "alert_type": "ssh_brute_force",
        "source_ip": bucket["key"],
        "failed_attempts": attempts,
        "targeted_users": [u["key"] for u in bucket["users"]["buckets"]],
        "window": WINDOW,
        "severity": "high" if attempts >= 10 else "medium",
        "detected_at": datetime.now(timezone.utc).isoformat(),
    }


def send_to_tines(alert):
    """Envoie l'alerte au webhook Tines (ou l'affiche si non configuré)."""
    if not TINES_WEBHOOK_URL:
        print("TINES_WEBHOOK_URL absent : mode simulation, alerte non envoyée.")
        return
    r = requests.post(TINES_WEBHOOK_URL, json=alert, timeout=10)
    r.raise_for_status()  # lève une erreur si Tines répond 4xx/5xx
    print(f"Alerte envoyée à Tines (HTTP {r.status_code})")


if __name__ == "__main__":
    es = Elasticsearch(ES_URL)
    buckets = find_brute_force(es)
    if not buckets:
        print("Aucune activité suspecte détectée.")
    for bucket in buckets:
        alert = build_alert(bucket)
        print(f"ALERTE : {alert}")
        send_to_tines(alert)