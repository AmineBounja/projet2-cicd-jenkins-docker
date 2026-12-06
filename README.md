# Projet 2 : Pipeline CI/CD avec Jenkins et Docker

Application web Python (**Flask**) testée avec **Pytest**, conteneurisée avec **Docker**, versionnée avec **Git/GitHub** et automatisée par un **pipeline Jenkins** complet (build, tests, publication sur Docker Hub, récupération, déploiement et vérification automatique).

## Architecture du pipeline CI/CD

```mermaid
flowchart LR
    A["1. Checkout GitHub"] --> B["2. Installer les dépendances"]
    B --> C["3. Exécuter les tests unitaires"]
    C --> D["4. Construire l'image Docker"]
    D --> E["5. Publier sur Docker Hub"]
    E --> F["6. Récupérer depuis Docker Hub"]
    F --> G["7. Déployer le conteneur"]
    G --> H["8. Vérifier l'application"]
```

## Structure du projet

```text
projet2-cicd-jenkins-docker/
├── app.py                        # Application web Flask (UI + API REST + /health)
├── templates/
│   └── index.html                # Interface web TaskFlow CI/CD
├── static/
│   └── style.css                 # Feuille de style
├── tests/
│   ├── __init__.py
│   └── test_app.py               # Tests unitaires Pytest
├── scripts/
│   └── verify_deployment.sh      # Script de vérification post-déploiement
├── jenkins/
│   ├── Dockerfile                # Image Jenkins LTS avec Python 3 et Docker CLI
│   └── docker-compose.yml        # Lancement rapide de Jenkins en local
├── Dockerfile                    # Conteneurisation de l'application Flask (Gunicorn)
├── .dockerignore
├── Jenkinsfile                   # Définition déclarative des 8 étapes du pipeline
├── requirements.txt              # Dépendances de production
├── requirements-dev.txt          # Dépendances de développement et de test
├── pytest.ini                    # Configuration Pytest
├── .gitignore
├── .gitattributes                # Force LF pour les scripts shell et Docker/Jenkins
└── README.md
```

## Correspondance avec le cahier des charges

| Exigence | Implémentation |
| --- | --- |
| Application web Flask | [app.py](app.py), [templates/index.html](templates/index.html), [static/style.css](static/style.css) |
| Tests unitaires Pytest | [tests/test_app.py](tests/test_app.py), [pytest.ini](pytest.ini) |
| Versionnement Git/GitHub | Dépôt Git initialisé + [.gitignore](.gitignore) + [.gitattributes](.gitattributes) |
| Dockerfile | [Dockerfile](Dockerfile) (image `python:3.11-slim`, utilisateur non-root, `HEALTHCHECK`, `gunicorn`) |
| 1. Récupérer le code source depuis GitHub | Étape `1. Checkout GitHub` dans [Jenkinsfile](Jenkinsfile) |
| 2. Installer les dépendances | Étape `2. Installer les dépendances` (`venv` + `requirements-dev.txt`) |
| 3. Exécuter les tests unitaires | Étape `3. Exécuter les tests unitaires` (`pytest --junitxml=reports/junit.xml`) |
| 4. Construire l'image Docker (artefact) | Étape `4. Construire l'image Docker` (`docker build`) |
| 5. Publier l'image sur Docker Hub | Étape `5. Publier l'image sur Docker Hub` (`docker login` + `docker push`) |
| 6. Récupérer l'image depuis Docker Hub | Étape `6. Récupérer l'image depuis Docker Hub` (`docker rmi` + `docker pull`) |
| 7. Déployer dans un conteneur Docker | Étape `7. Déployer le conteneur Docker` (`docker run -d`) |
| 8. Vérifier automatiquement le bon fonctionnement | Étape `8. Vérifier l'application` ([scripts/verify_deployment.sh](scripts/verify_deployment.sh)) |

---

## 1. Exécution et tests en local

### Lancer les tests unitaires

```bash
python -m venv .venv
# Windows PowerShell :
.venv\Scripts\Activate.ps1
# Linux / macOS :
# source .venv/bin/activate

pip install -r requirements-dev.txt
pytest
```

### Lancer l'application Flask en local

```bash
python app.py
```

Ouvrez ensuite : http://127.0.0.1:5000

Endpoints disponibles :
- `GET /` : Interface web TaskFlow CI/CD
- `GET /health` : État du service (`{"status": "ok", ...}`)
- `GET /api/info` : Métadonnées (`version`, `environment`, `build`)
- `GET /api/tasks`, `POST /api/tasks`, `PATCH /api/tasks/<id>/toggle`, `DELETE /api/tasks/<id>`

---

## 2. Tester le build Docker en local

```bash
docker build -t flask-cicd-app:local .
docker run -d --name flask-cicd-local -p 5000:5000 flask-cicd-app:local
curl http://127.0.0.1:5000/health
docker rm -f flask-cicd-local
```

---

## 3. Versionner et pousser sur GitHub

Créez un dépôt vide sur GitHub (par exemple `projet2-cicd-jenkins-docker`), puis reliez votre dépôt local :

```bash
git remote add origin https://github.com/<votre-utilisateur>/projet2-cicd-jenkins-docker.git
git branch -M main
git push -u origin main
```

---

## 4. Configurer et exécuter le pipeline Jenkins

### A. Démarrer Jenkins avec Docker Compose

Assurez-vous que **Docker Desktop** est démarré, puis lancez :

```bash
docker compose -f jenkins/docker-compose.yml up -d --build
```

Récupérez le mot de passe initial administrateur Jenkins :

```bash
docker exec jenkins-cicd cat /var/jenkins_home/secrets/initialAdminPassword
```

Accédez à Jenkins sur http://localhost:8080, installez les plugins suggérés (dont **Git**, **Pipeline**, **JUnit**, **Credentials Binding**) et créez votre compte administrateur.

### B. Ajouter les identifiants Docker Hub

1. Dans Jenkins : **Manage Jenkins → Credentials → System → Global credentials → Add Credentials**.
2. Type : **Username with password**.
3. **Username** : votre identifiant Docker Hub.
4. **Password** : votre mot de passe ou Access Token Docker Hub.
5. **ID** : `dockerhub-credentials` (doit correspondre à `DOCKERHUB_CREDENTIALS_ID` dans le `Jenkinsfile`).

### C. Créer le job Pipeline

1. **New Item** → saisissez un nom (ex. `projet2-flask-cicd`) → choisissez **Pipeline** → **OK**.
2. (Optionnel) Dans **Build Triggers**, cochez **GitHub hook trigger for GITScm polling** si vous configurez un webhook GitHub.
3. Dans **Pipeline** :
   - **Definition** : `Pipeline script from SCM`
   - **SCM** : `Git`
   - **Repository URL** : `https://github.com/<votre-utilisateur>/projet2-cicd-jenkins-docker.git`
   - **Branch Specifier** : `*/main`
   - **Script Path** : `Jenkinsfile`
4. Cliquez sur **Save**, puis **Build with Parameters** (en vérifiant votre `DOCKERHUB_USER`).

Une fois le pipeline terminé, l'application déployée est accessible sur : http://localhost:5000
