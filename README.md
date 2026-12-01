# InternGo — Opportunités Maroc

InternGo est une plateforme de démonstration pour explorer les entreprises et les offres professionnelles au Maroc, suivre des candidatures et analyser l’adéquation d’un CV avec les offres.

## Fonctionnalités

- Tableau de bord avec indicateurs et graphiques interactifs.
- Recherche et filtrage des entreprises et des offres collectées.
- Création de compte et connexion avec jetons JWT.
- Gestion des favoris et suivi des candidatures.
- Analyse de CV PDF, DOCX ou TXT : résumé, compétences, correspondances et conseils.
- Analyse locale sans service externe; analyse générative facultative via Groq Cloud.

## Architecture

- **Frontend :** Streamlit (`frontend/app.py`).
- **Backend :** API REST FastAPI (`backend/main.py`), documentation interactive sur `/docs`.
- **Données :** SQLite avec une base seed de démonstration (entreprises et offres). Les comptes sont créés dans la base d’exécution.
- **Analyse IA :** Groq Cloud est facultatif; sans clé, l’analyse locale reste disponible.

## Lancer en local (Windows PowerShell)

```powershell
py -m venv venv
.\venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
Copy-Item .env.example .env
```

Dans `.env`, remplacez `SECRET_KEY` par une longue valeur aléatoire. `GROQ_API_KEY` reste facultative; ajoutez-y votre clé Groq uniquement si vous activez l’analyse générative.

Terminal 1 — API :

```powershell
uvicorn backend.main:app --reload --port 8000
```

Terminal 2 — interface :

```powershell
streamlit run frontend/app.py
```

L’interface locale est disponible sur `http://localhost:8501` et la documentation de l’API sur `http://localhost:8000/docs`.

## Déploiement de démonstration

Le déploiement utilise deux services gratuits : l’API FastAPI sur Render et l’interface Streamlit Community Cloud. Les deux plateformes se lient au dépôt GitHub.

### 1. API FastAPI sur Render

1. Créez un dépôt GitHub contenant ce projet et poussez la branche `main`.
2. Dans Render, choisissez **New → Blueprint**, puis sélectionnez ce dépôt. Render lira `render.yaml` et construira le service `interngo-api`.
3. Dans les variables d’environnement du service Render, ajoutez `GROQ_API_KEY` si vous voulez l’analyse IA générative. Ne mettez jamais cette clé dans GitHub.
4. Après le déploiement, vérifiez `https://<adresse-api-render>/` et `https://<adresse-api-render>/docs`.

### 2. Interface Streamlit Community Cloud

1. Connectez Streamlit Community Cloud à GitHub et choisissez ce dépôt, la branche `main` et `frontend/app.py` comme fichier principal.
2. Dans les paramètres avancés / secrets de l’application, indiquez l’URL de l’API Render :

```toml
API_URL = "https://<adresse-api-render>"
```

3. Déployez l’application et vérifiez l’inscription, la recherche d’offres et le tableau de bord.

### Limites du mode gratuit

Le service Render gratuit peut se mettre en veille après une période sans activité, donc le premier chargement peut être lent. Le fichier SQLite du service gratuit est éphémère : les comptes, favoris et candidatures de démonstration peuvent être réinitialisés au redémarrage ou au redéploiement. La base seed fournit les entreprises et les offres à chaque nouveau démarrage. Pour conserver les données durablement, il faudra migrer vers une base PostgreSQL hébergée.

## Variables de configuration

| Variable | Requise | Utilisation |
|---|---:|---|
| `SECRET_KEY` | Oui pour l’API | Signature des jetons d’authentification. Render la génère automatiquement via `render.yaml`. |
| `DATABASE_PATH` | Non | Chemin SQLite; en local, la base du projet est utilisée par défaut. |
| `API_URL` | Non en local | URL du backend lue par Streamlit; à définir dans les secrets Community Cloud. |
| `GROQ_API_KEY` | Non | Active les analyses génératives Groq lorsque l’utilisateur coche l’option. |
| `GROQ_MODEL` | Non | Modèle Groq; valeur par défaut `openai/gpt-oss-120b`. |

## Données et secrets

La base personnelle locale, le fichier `.env`, les environnements virtuels et les fichiers temporaires sont exclus de Git. Seule la base seed nettoyée, qui ne contient pas les comptes, favoris ou candidatures locales, est destinée au dépôt. Les CV ne sont pas enregistrés par la plateforme; lorsqu’on choisit l’analyse Groq, leur texte est envoyé au fournisseur pour cette analyse.
