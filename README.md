# Smart Home IoT Platform

**Projet de fin de module : Cloud Computing et Internet des Objets (IoT)**
S5 – Informatique Appliquée – Année universitaire 2026–2027
Sujet 2 – Smart Home

---

## 1. Présentation du projet

Smart Home est une plateforme IoT permettant de superviser et de commander les équipements d'une maison intelligente à travers une interface Web.

Le système repose sur des objets connectés virtuels qui communiquent avec une plateforme centrale via le protocole MQTT. Les données sont collectées par une passerelle, traitées par une plateforme locale, enregistrées dans une base de données SQLite et affichées sur un tableau de bord Web.

L'ensemble de l'architecture est déployé avec Docker Compose.

## 2. Fonctionnalités principales

- Simulation de capteurs de température et de mouvement.
- Simulation d'une porte intelligente.
- Simulation de deux actionneurs : lampe et chauffage.
- Communication bidirectionnelle via MQTT.
- Supervision des équipements depuis un Dashboard Web.
- Commande manuelle de la lampe et du chauffage.
- Mise à jour des états à partir des retours réels des actionneurs.
- Gestion des modes PRESENCE et ABSENCE.
- Automatisation de l'éclairage lors d'une détection de mouvement en mode PRESENCE.
- Détection d'une ouverture de porte en mode ABSENCE et génération d'une alerte de sécurité.
- Enregistrement des mesures, états, commandes et événements.
- Authentification du Dashboard.
- Persistance des données avec des volumes Docker.
- Déploiement multi-services avec Docker Compose.

## 3. Architecture technique

| Couche | Technologie | Rôle |
|---|---|---|
| Objets IoT | Python | Simulation des capteurs et actionneurs |
| Passerelle Edge | Python, Paho MQTT | Réception, validation et transfert des messages |
| Communication | Eclipse Mosquitto, MQTT | Transport des mesures et commandes |
| Plateforme | Python | Traitement des données et automatisations |
| Stockage | SQLite | Conservation des données |
| Application | Flask, HTML, CSS, JavaScript | Interface de supervision |
| Déploiement | Docker, Docker Compose | Conteneurisation des services |

### Schéma d'architecture

Le schéma détaillé de l'architecture est disponible dans :

`docs/architecture.png`

## 4. Structure du projet

```text
SmartHome/
├── database/
├── docs/
│   ├── architecture.dot
│   └── architecture.png
├── screenshots/
├── mosquitto/
│   └── config/
│       └── mosquitto.conf
├── src/
│   ├── dashboard/
│   │   ├── app.py
│   │   └── templates/
│   │       └── index.html
│   ├── devices/
│   │   ├── temperature.py
│   │   ├── motion.py
│   │   ├── door.py
│   │   ├── lamp.py
│   │   └── heater.py
│   ├── gateway/
│   │   └── gateway.py
│   └── platform/
│       └── collector.py
├── .env.example
├── .gitignore
├── Dockerfile
├── docker-compose.yml
├── requirements.txt
└── README.md
```

## 5. Prérequis

Les outils suivants sont nécessaires :

- Linux (Kali Linux ou distribution compatible).
- Docker.
- Docker Compose.
- Python 3.
- Git.
- Un navigateur Web.

Aucun matériel IoT physique ni compte Cloud payant n'est nécessaire.

## 6. Installation et configuration

### 6.1. Récupération du projet

```bash
git clone https://github.com/Mouna111888/SmartHome-IoT.git
cd SmartHome-IoT
```

### 6.2. Configuration des variables d'environnement

Créer le fichier `.env` à partir du modèle :

```bash
cp .env.example .env
```

Configurer les variables suivantes dans `.env` :

- `MQTT_USERNAME` : nom d'utilisateur MQTT.
- `MQTT_PASSWORD` : mot de passe MQTT.
- `DASHBOARD_USERNAME` : identifiant du Dashboard.
- `DASHBOARD_PASSWORD` : mot de passe du Dashboard.
- `FLASK_SECRET_KEY` : clé secrète de l'application Flask.
- `MQTT_BROKER` : adresse du broker MQTT.
- `MQTT_PORT` : port MQTT.

Utiliser des mots de passe forts et des valeurs secrètes personnelles.

**Important :** le fichier `.env` contient des informations confidentielles. Il ne doit jamais être publié sur GitHub. Le fichier `.env.example` sert uniquement de modèle de configuration.

## 7. Déploiement avec Docker Compose

### 7.1. Construction et lancement

Depuis le répertoire du projet :

```bash
docker compose up -d --build
```

Sur l'environnement Kali utilisé pendant le développement, la commande peut être :

```bash
sudo /usr/local/bin/docker-compose up -d --build
```

### 7.2. Vérification des services

```bash
sudo /usr/local/bin/docker-compose ps
```

### 7.3. Consultation des journaux

```bash
sudo /usr/local/bin/docker-compose logs -f
```

Pour consulter les journaux d'un service particulier :

```bash
sudo /usr/local/bin/docker-compose logs -f gateway
```

## 8. Accès au Dashboard

Ouvrir un navigateur et accéder à :

`http://127.0.0.1:5001`

L'accès au Dashboard nécessite une authentification avec les identifiants configurés dans `.env`.

Le Dashboard permet de :

- Consulter les mesures des capteurs.
- Visualiser l'état des équipements.
- Commander la lampe et le chauffage.
- Changer le mode de fonctionnement.
- Consulter les événements et les alertes.

## 9. Communication MQTT

Le protocole MQTT est utilisé pour assurer la communication entre les objets, la passerelle et la plateforme.

### 9.1. Convention de nommage des topics

| Topic | Description |
|---|---|
| `smarthome/devices/+/telemetry` | Remontée des mesures des capteurs |
| `smarthome/platform/telemetry` | Données transférées vers la plateforme |
| `smarthome/devices/{device_id}/command` | Commandes destinées aux actionneurs |
| `smarthome/devices/{device_id}/state` | États rapportés par les actionneurs |

### 9.2. Format des messages JSON

Les messages contiennent notamment :

- `device_id` : identifiant de l'équipement.
- `timestamp` : date et heure du message.
- Les valeurs ou états associés à l'équipement.

Exemple de message de télémétrie :

```json
{
  "device_id": "temperature_01",
  "timestamp": "2026-12-18T12:00:00+00:00",
  "temperature": 24.5
}
```

Exemple de commande :

```json
{
  "device_id": "lamp_01",
  "timestamp": "2026-12-18T12:00:00+00:00",
  "command": "ON"
}
```

## 10. Stockage et persistance

La plateforme utilise SQLite pour enregistrer les données.

Les principales tables utilisées sont :

- `device_messages` : messages et données reçus des équipements.
- `settings` : paramètres de fonctionnement, notamment le mode de la maison.
- `commands` : historique des commandes envoyées.
- `events` : événements, alertes et changements de mode.

Un volume Docker nommé `smart_home_db` assure la persistance de la base de données.

Les données sont ainsi conservées lors du redémarrage des conteneurs.

## 11. Sécurité

Les mesures de sécurité mises en place comprennent :

- Authentification du Dashboard.
- Authentification du broker MQTT.
- Désactivation des connexions MQTT anonymes.
- Stockage des identifiants et secrets dans `.env`.
- Exclusion du fichier `.env` du dépôt Git.
- Validation des commandes et des messages reçus.
- Contrôle des actionneurs autorisés.

Le broker MQTT utilise un fichier de mots de passe et refuse les connexions anonymes.

## 12. Automatisations

### Automatisation 1 : éclairage automatique

Lorsque le mode PRESENCE est actif et qu'un mouvement est détecté, la plateforme déclenche une commande d'allumage de la lampe.

### Automatisation 2 : alerte de sécurité

Lorsque le mode ABSENCE est actif et que la porte s'ouvre, la plateforme génère un événement `SECURITY_ALERT`.

Les événements sont enregistrés dans la base SQLite.

## 13. Tests et validation

Les tests réalisés portent notamment sur :

| Test | Résultat attendu |
|---|---|
| Démarrage Docker Compose | Tous les services démarrent |
| Communication MQTT | Connexion des équipements au broker |
| Réception des mesures | Données enregistrées dans SQLite |
| Commande de la lampe | État rapporté mis à jour |
| Commande du chauffage | État rapporté mis à jour |
| Mode PRESENCE | Déclenchement de l'éclairage automatique |
| Mode ABSENCE | Génération d'une alerte lors de l'ouverture de la porte |
| Authentification | Refus des accès non authentifiés |
| Persistance | Conservation des données après redémarrage |

## 14. Difficultés rencontrées

Les principales difficultés rencontrées pendant le développement concernent :

- La configuration de la communication MQTT entre les conteneurs.
- La gestion de l'authentification MQTT.
- La configuration des variables d'environnement.
- La gestion des connexions entre les différents services.
- La synchronisation entre les commandes et les états rapportés.
- La configuration des volumes Docker pour assurer la persistance.

Ces difficultés ont été résolues progressivement à travers des tests et des corrections.

## 15. Perspectives d'amélioration

Plusieurs améliorations peuvent être envisagées :

- Ajouter d'autres capteurs et actionneurs.
- Ajouter des statistiques et des graphiques historiques.
- Améliorer le système de notification des alertes.
- Ajouter des filtres au journal des événements.
- Mettre en place une communication HTTPS.
- Ajouter une gestion avancée des utilisateurs et des permissions.

---

**Projet réalisé dans le cadre du module Cloud Computing et Internet des Objets (IoT) – S5 Informatique Appliquée – 2026/2027.**
