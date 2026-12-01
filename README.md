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

- **Interface :** Streamlit (`frontend/app.py`).
- **API :** FastAPI (`backend/main.py`), documentation interactive sur `/docs`.
- **Données :** SQLite et base seed de démonstration contenant les entreprises et les offres.
- **Analyse de CV :** locale par défaut; Groq Cloud facultatif.

## Lancer en local (Windows PowerShell)

```powershell
py -m venv venv
.\venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
Copy-Item .env.example .env
```

Dans `.env`, définissez une valeur longue et aléatoire pour `SECRET_KEY`. `GROQ_API_KEY` est facultative.

Terminal 1 — API :

```powershell
uvicorn backend.main:app --reload --port 8000
```

Terminal 2 — interface :

```powershell
streamlit run frontend/app.py
```

L’interface est disponible sur `http://localhost:8501` et la documentation de l’API sur `http://localhost:8000/docs`.

## Déploiement gratuit

Le déploiement utilise **FastAPI Cloud Hobby** pour l’API et **Streamlit Community Cloud** pour l’interface. Les deux plateformes annoncent une offre gratuite; FastAPI Cloud indique qu’aucune carte bancaire n’est requise sur Hobby. Les offres, quotas et conditions peuvent évoluer.

### 1. Déployer l’API FastAPI

1. Connectez-vous au [tableau de bord FastAPI Cloud](https://fastapicloud.com/).
2. Créez une application depuis GitHub et sélectionnez `WISSALCHAKI/INTERNGO`, branche `main`, dossier racine du dépôt.
3. Si GitHub demande d’installer l’application FastAPI Cloud, limitez son accès au dépôt `INTERNGO`.
4. FastAPI Cloud utilise `pyproject.toml` pour trouver l’application `backend.main:app` et ses dépendances.
5. Créez une base PostgreSQL gratuite sur [Supabase](https://supabase.com/), ouvrez **Connect**, choisissez **Session pooler**, puis copiez l’URL fournie. Dans les variables de FastAPI Cloud, ajoutez cette URL sous `DATABASE_URL` en l’enregistrant comme **Secret**, puis ajoutez un `SECRET_KEY` long également marqué **Secret**. N’ajoutez pas `DATABASE_PATH` lorsque `DATABASE_URL` est renseignée.
6. Ajoutez `GROQ_API_KEY` comme secret uniquement si vous souhaitez activer l’analyse générative.
7. Attendez que le déploiement se termine, puis vérifiez l’adresse de l’API et son chemin `/docs`.

### 2. Déployer l’interface Streamlit

1. Connectez-vous à [Streamlit Community Cloud](https://share.streamlit.io/) avec GitHub.
2. Créez une application depuis `WISSALCHAKI/INTERNGO`, branche `main`, fichier `frontend/app.py`.
3. Dans les secrets de l’application Streamlit, ajoutez l’adresse FastAPI obtenue à l’étape précédente :

```toml
API_URL = "https://<adresse-de-ton-api>.fastapicloud.dev"
```

4. Déployez l’application et vérifiez l’inscription, la recherche, le tableau de bord et l’analyse locale.

### Persistance et limites de l’offre gratuite

Les comptes, favoris et candidatures sont conservés dans PostgreSQL après le redémarrage ou le redéploiement de l’API. Les entreprises et offres de démonstration sont chargées automatiquement une seule fois, à la création d’une base vide. Une base Supabase gratuite peut être mise en pause après une semaine d’activité insuffisante; ses données et sa configuration restent restaurables pendant un an. Il faudra alors reprendre le projet depuis le tableau de bord Supabase. Les services gratuits peuvent aussi appliquer des quotas.

## Configuration

| Variable | Service | Rôle |
|---|---|---|
| `SECRET_KEY` | FastAPI Cloud | Signature des jetons d’authentification; à enregistrer comme secret. |
| `DATABASE_URL` | FastAPI Cloud | URL PostgreSQL Supabase à enregistrer comme secret; nécessaire pour conserver les données en production. |
| `DATABASE_PATH` | Local uniquement | Chemin SQLite facultatif si `DATABASE_URL` n’est pas renseignée. |
| `API_URL` | Streamlit Cloud | URL publique du backend FastAPI. |
| `GROQ_API_KEY` | FastAPI Cloud, facultative | Active les conseils génératifs Groq. |
| `GROQ_MODEL` | FastAPI Cloud, facultative | Modèle utilisé pour l’analyse générative. |

## Données et secrets

Le fichier `.env`, les bases personnelles, les comptes locaux, les environnements virtuels et les fichiers temporaires sont exclus de Git. Seule la base seed nettoyée, sans comptes, favoris ni candidatures personnelles, est publiée. Les CV ne sont pas conservés; si l’utilisateur active Groq, le texte du CV est transmis au fournisseur pour l’analyse.
