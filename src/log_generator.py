"""Générateur de logs d'authentification SSH simulés.

Envoie des événements dans Elasticsearch (index: auth-logs).
Mélange du trafic normal et une attaque brute force.
"""

import random
import time
from datetime import datetime, timezone

from elasticsearch import Elasticsearch

ES_URL = "http://localhost:9200"
INDEX = "auth-logs"

# Trafic légitime : utilisateurs connus, IP internes
NORMAL_USERS = ["alice", "bob", "carol", "dave"]
NORMAL_IPS = ["10.0.0.11", "10.0.0.12", "10.0.0.13", "10.0.0.14"]

# Attaquant simulé : IP externe qui teste plusieurs comptes
ATTACKER_IP = "185.220.101.45"
ATTACK_USERS = ["root", "admin", "test", "oracle", "ubuntu"]


def make_event(ip, user, outcome):
    """Construit un document de log (champs inspirés du schéma ECS d'Elastic)."""
    return {
        "@timestamp": datetime.now(timezone.utc).isoformat(),
        "event": {"category": "authentication", "outcome": outcome},
        "source": {"ip": ip},
        "user": {"name": user},
        "host": {"name": "srv-ssh-01"},
        "message": f"SSH login {outcome} for {user} from {ip}",
    }


def send_normal_traffic(es, count=20):
    """Envoie surtout des succès, avec quelques échecs (fautes de frappe)."""
    for _ in range(count):
        outcome = "success" if random.random() < 0.9 else "failure"
        es.index(
            index=INDEX,
            document=make_event(
                random.choice(NORMAL_IPS), random.choice(NORMAL_USERS), outcome
            ),
        )
        time.sleep(0.15)


def send_brute_force(es, attempts=12):
    """Simule un brute force : beaucoup d'échecs depuis une même IP externe."""
    for _ in range(attempts):
        es.index(
            index=INDEX,
            document=make_event(ATTACKER_IP, random.choice(ATTACK_USERS), "failure"),
        )
        time.sleep(0.1)


if __name__ == "__main__":
    es = Elasticsearch(ES_URL)
    print("Envoi du trafic normal...")
    send_normal_traffic(es)
    print("Envoi de l'attaque brute force...")
    send_brute_force(es)
    es.indices.refresh(index=INDEX)  # rend les documents visibles immédiatement
    print(f"Terminé. Total de documents : {es.count(index=INDEX)['count']}")