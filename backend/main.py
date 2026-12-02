import sqlite3
import uuid
from fastapi import HTTPException, status
from sqlalchemy.exc import IntegrityError

from backend.models import (
    Entreprise,
    Offre,
    Utilisateur,
    Favori,
    Candidature
)
from backend.schemas import (
    InscriptionRequest,
    ConnexionRequest,
    TokenResponse,
    CandidatureCreate,
    CandidatureUpdate
)
from backend.auth import (
    hash_password,
    verify_password,
    create_access_token
)
from fastapi import FastAPI, Depends, Query, UploadFile, File, HTTPException, Form
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy.orm import Session
from sqlalchemy import func, or_

from backend.database import Base, SEED_DB_PATH, USING_POSTGRES, engine, get_db
from backend.models import Entreprise, Offre

from backend.dependencies import get_current_user
from backend.models import Utilisateur
from backend.cv_analyzer import analyze_cv, extract_text
# Création de l'application FastAPI
app = FastAPI(
    title="Opportunités Maroc API",
    description="API de recherche et de gestion des opportunités professionnelles au Maroc.",
    version="1.0.0"
)


@app.on_event("startup")
def initialiser_base_de_donnees():
    Base.metadata.create_all(bind=engine)
    if not USING_POSTGRES or not SEED_DB_PATH.exists():
        return

    # Sur une base PostgreSQL neuve, charger les données de démonstration sans
    # toucher aux comptes, favoris ou candidatures déjà enregistrés.
    from backend.database import SessionLocal

    db = SessionLocal()
    try:
        with sqlite3.connect(SEED_DB_PATH) as source:
            source.row_factory = sqlite3.Row
            for model in (Entreprise, Offre):
                table = model.__tablename__
                rows = [dict(row) for row in source.execute(f'SELECT * FROM "{table}"')]
                allowed = {column.name for column in model.__table__.columns}
                primary_key = next(iter(model.__table__.primary_key.columns)).name
                primary_key_column = getattr(model, primary_key)
                existing_ids = {
                    value for (value,) in db.query(primary_key_column).all()
                }
                mappings = {}
                for row in rows:
                    mapping = {
                        key: value for key, value in row.items() if key in allowed
                    }
                    identifier = mapping.get(primary_key)
                    if identifier is not None and identifier not in existing_ids:
                        # La seed contient des offer_id répétés; ne garder
                        # qu'une entrée par clé et rendre le chargement relançable.
                        mappings.setdefault(identifier, mapping)
                if mappings:
                    db.bulk_insert_mappings(model, list(mappings.values()))
                    db.commit()
    except Exception:
        db.rollback()
        raise
    finally:
        db.close()

# Autoriser la communication avec Streamlit
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:8501"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.post("/api/cv/analyser")
async def analyser_cv(
    fichier: UploadFile = File(...),
    utiliser_ia: bool = Form(False),
    utilisateur: Utilisateur = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Analyse un CV en mémoire et le compare à l'ensemble des offres."""
    filename = fichier.filename or ""
    if not filename.lower().endswith((".pdf", ".docx", ".txt")):
        raise HTTPException(status_code=400, detail="Formats acceptés : PDF, DOCX ou TXT.")
    contenu = await fichier.read(5 * 1024 * 1024 + 1)
    if len(contenu) > 5 * 1024 * 1024:
        raise HTTPException(status_code=413, detail="Le fichier ne doit pas dépasser 5 Mo.")
    try:
        texte = extract_text(filename, contenu)
        offres = db.query(Offre).all()
        return analyze_cv(texte, [
            {"offer_id": o.offer_id, "titre_poste": o.titre_poste,
             "nom_entreprise_source": o.nom_entreprise_source, "ville": o.ville,
             "description": o.description, "competences": o.competences,
             "secteur": o.secteur, "experience": o.experience,
             "niveau_etudes": o.niveau_etudes, "url_offre": o.url_offre}
            for o in offres
        ], use_ai=utiliser_ia)
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc


# Route d'accueil
@app.get("/")
def accueil():
    return {
        "message": "Bienvenue sur l'API Opportunités Maroc !",
        "status": "active"
    }


# Statistiques générales
@app.get("/api/stats")
def statistiques(db: Session = Depends(get_db)):

    total_entreprises = db.query(Entreprise).count()
    total_offres = db.query(Offre).count()

    total_casablanca = db.query(Entreprise).filter(
        Entreprise.ville == "Casablanca"
    ).count()

    villes = (
        db.query(Entreprise.ville, func.count(Entreprise.company_id))
        .filter(Entreprise.ville.isnot(None))
        .group_by(Entreprise.ville)
        .all()
    )

    secteurs = (
        db.query(Entreprise.secteur, func.count(Entreprise.company_id))
        .filter(Entreprise.secteur.isnot(None))
        .group_by(Entreprise.secteur)
        .all()
    )

    return {
        "total_entreprises": total_entreprises,
        "total_offres": total_offres,
        "total_casablanca": total_casablanca,
        "entreprises_par_ville": [
            {"ville": ville, "total": total}
            for ville, total in villes
        ],
        "entreprises_par_secteur": [
            {"secteur": secteur, "total": total}
            for secteur, total in secteurs
        ]
    }


# Recherche des entreprises
@app.get("/api/entreprises")
def rechercher_entreprises(
    q: str = "",
    ville: str = "",
    secteur: str = "",
    limit: int = Query(50, ge=1, le=200),
    offset: int = Query(0, ge=0),
    db: Session = Depends(get_db)
):

    query = db.query(Entreprise)

    if q:
        query = query.filter(
            or_(
                Entreprise.nom.ilike(f"%{q}%"),
                Entreprise.adresse.ilike(f"%{q}%")
            )
        )

    if ville:
        query = query.filter(Entreprise.ville == ville)

    if secteur:
        query = query.filter(Entreprise.secteur == secteur)

    total = query.count()

    resultats = query.order_by(
        Entreprise.nom
    ).offset(offset).limit(limit).all()

    return {
        "total": total,
        "entreprises": [
            {
                "company_id": e.company_id,
                "nom": e.nom,
                "secteur": e.secteur,
                "ville": e.ville,
                "adresse": e.adresse,
                "telephone": e.telephone,
                "email": e.email,
                "site_web": e.site_web,
                "google_maps": e.google_maps,
                "note_google": e.note_google,
                "latitude": e.latitude,
                "longitude": e.longitude,
            }
            for e in resultats
        ]
    }


# Recherche des offres
@app.get("/api/offres")
def rechercher_offres(
    q: str = "",
    ville: str = "",
    secteur: str = "",
    type_opportunite: str = "",
    limit: int = Query(50, ge=1, le=200),
    offset: int = Query(0, ge=0),
    db: Session = Depends(get_db)
):

    query = db.query(Offre)

    if q:
        query = query.filter(
            or_(
                Offre.titre_poste.ilike(f"%{q}%"),
                Offre.nom_entreprise_source.ilike(f"%{q}%"),
                Offre.description.ilike(f"%{q}%")
            )
        )

    if ville:
        query = query.filter(Offre.ville == ville)

    if secteur:
        query = query.filter(Offre.secteur == secteur)

    if type_opportunite:
        query = query.filter(
            Offre.type_opportunite == type_opportunite
        )

    total = query.count()

    resultats = query.order_by(
        Offre.date_collecte.desc()
    ).offset(offset).limit(limit).all()

    return {
        "total": total,
        "offres": [
            {
                "offer_id": o.offer_id,
                "titre_poste": o.titre_poste,
                "entreprise_id": o.entreprise_id,
                "nom_entreprise_source": o.nom_entreprise_source,
                "ville": o.ville,
                "secteur": o.secteur,
                "type_contrat": o.type_contrat,
                "type_opportunite": o.type_opportunite,
                "description": o.description,
                "date_publication": o.date_publication,
                "url_offre": o.url_offre,
                "url_candidature": o.url_candidature,
                "source": o.source,
                "statut_verification": o.statut_verification
            }
            for o in resultats
        ]
    }


@app.post("/api/auth/register", response_model=TokenResponse)
def inscription(
    data: InscriptionRequest,
    db: Session = Depends(get_db)
):
    email = str(data.email).strip().lower()

    # Vérifier la longueur réelle en octets pour bcrypt
    if len(data.mot_de_passe.encode("utf-8")) > 72:
        raise HTTPException(
            status_code=400,
            detail="Le mot de passe ne doit pas dépasser 72 octets."
        )

    # Vérifier si l'email existe déjà
    utilisateur_existant = db.query(Utilisateur).filter(
        Utilisateur.email == email
    ).first()

    if utilisateur_existant:
        raise HTTPException(
            status_code=409,
            detail="Cette adresse email est déjà utilisée."
        )

    nouvel_utilisateur = Utilisateur(
        utilisateur_id=str(uuid.uuid4()),
        nom_complet=data.nom_complet.strip(),
        email=email,
        mot_de_passe_hash=hash_password(data.mot_de_passe),
        is_active=True
    )

    try:
        db.add(nouvel_utilisateur)
        db.commit()
        db.refresh(nouvel_utilisateur)

    except IntegrityError:
        db.rollback()
        raise HTTPException(
            status_code=409,
            detail="Cette adresse email est déjà utilisée."
        )

    token = create_access_token(nouvel_utilisateur.utilisateur_id)

    return {
        "access_token": token,
        "token_type": "bearer",
        "utilisateur": {
            "utilisateur_id": nouvel_utilisateur.utilisateur_id,
            "nom_complet": nouvel_utilisateur.nom_complet,
            "email": nouvel_utilisateur.email
        }
    }



@app.post("/api/auth/login", response_model=TokenResponse)
def connexion(
    data: ConnexionRequest,
    db: Session = Depends(get_db)
):
    email = str(data.email).strip().lower()

    utilisateur = db.query(Utilisateur).filter(
        Utilisateur.email == email
    ).first()

    # Vérifier l'email et le mot de passe
    if (
        not utilisateur
        or not verify_password(
            data.mot_de_passe,
            utilisateur.mot_de_passe_hash
        )
    ):
        raise HTTPException(
            status_code=401,
            detail="Email ou mot de passe incorrect."
        )

    if not utilisateur.is_active:
        raise HTTPException(
            status_code=403,
            detail="Ce compte est désactivé."
        )

    token = create_access_token(utilisateur.utilisateur_id)

    return {
        "access_token": token,
        "token_type": "bearer",
        "utilisateur": {
            "utilisateur_id": utilisateur.utilisateur_id,
            "nom_complet": utilisateur.nom_complet,
            "email": utilisateur.email
        }
    }



@app.get("/api/auth/me")
def get_my_profile(
    utilisateur: Utilisateur = Depends(get_current_user)
):
    return {
        "utilisateur_id": utilisateur.utilisateur_id,
        "nom_complet": utilisateur.nom_complet,
        "email": utilisateur.email
    }



@app.post("/api/favoris")
def ajouter_favori(
    type_favori: str,
    reference_id: str,
    utilisateur: Utilisateur = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    # Vérifier le type de favori
    if type_favori not in ["offre", "entreprise"]:
        raise HTTPException(
            status_code=400,
            detail="Type de favori invalide."
        )

    # Vérifier si le favori existe déjà
    favori_existant = db.query(Favori).filter(
        Favori.utilisateur_id == utilisateur.utilisateur_id,
        Favori.type_favori == type_favori,
        Favori.reference_id == reference_id
    ).first()

    if favori_existant:
        raise HTTPException(
            status_code=409,
            detail="Ce favori existe déjà."
        )

    # Créer le nouveau favori
    nouveau_favori = Favori(
        favori_id=str(uuid.uuid4()),
        utilisateur_id=utilisateur.utilisateur_id,
        type_favori=type_favori,
        reference_id=reference_id
    )

    db.add(nouveau_favori)

    try:
        db.commit()
        db.refresh(nouveau_favori)
    except IntegrityError:
        db.rollback()
        raise HTTPException(
            status_code=400,
            detail="Impossible d'ajouter ce favori."
        )

    return {
        "message": "Favori ajouté avec succès.",
        "favori_id": nouveau_favori.favori_id,
        "type_favori": nouveau_favori.type_favori,
        "reference_id": nouveau_favori.reference_id
    }

@app.get("/api/favoris")
def afficher_favoris(
    utilisateur: Utilisateur = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    favoris = db.query(Favori).filter(
        Favori.utilisateur_id == utilisateur.utilisateur_id
    ).order_by(Favori.date_ajout.desc()).all()

    return [
        {
            "favori_id": favori.favori_id,
            "type_favori": favori.type_favori,
            "reference_id": favori.reference_id,
            "date_ajout": favori.date_ajout
        }
        for favori in favoris
    ]

@app.delete("/api/favoris/{favori_id}")

def supprimer_favori(
    favori_id: str,
    utilisateur: Utilisateur = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    favori = db.query(Favori).filter(
        Favori.favori_id == favori_id,
        Favori.utilisateur_id == utilisateur.utilisateur_id
    ).first()

    if not favori:
        raise HTTPException(
            status_code=404,
            detail="Favori introuvable."
        )

    db.delete(favori)
    db.commit()

    return {
        "message": "Favori supprimé avec succès."
    }


# ==========================================
# GESTION DES CANDIDATURES
# ==========================================

STATUTS_CANDIDATURE = [
    "À préparer",
    "Candidature envoyée",
    "En attente de réponse",
    "Entretien prévu",
    "Acceptée",
    "Refusée",
    "Relance nécessaire",
    "Archivée"
]


# Ajouter une candidature
@app.post("/api/candidatures")
def ajouter_candidature(
    data: CandidatureCreate,
    utilisateur: Utilisateur = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    # Vérifier que l'offre existe si un offer_id est fourni
    if data.offer_id:
        offre = db.query(Offre).filter(
            Offre.offer_id == data.offer_id
        ).first()

        if not offre:
            raise HTTPException(
                status_code=404,
                detail="Offre introuvable."
            )

    # Vérifier que l'entreprise existe si un entreprise_id est fourni
    if data.entreprise_id:
        entreprise = db.query(Entreprise).filter(
            Entreprise.company_id == data.entreprise_id
        ).first()

        if not entreprise:
            raise HTTPException(
                status_code=404,
                detail="Entreprise introuvable."
            )

    if data.statut not in STATUTS_CANDIDATURE:
        raise HTTPException(
            status_code=400,
            detail="Statut de candidature invalide."
        )

    nouvelle_candidature = Candidature(
        candidature_id=str(uuid.uuid4()),
        utilisateur_id=utilisateur.utilisateur_id,
        offer_id=data.offer_id,
        entreprise_id=data.entreprise_id,
        nom_candidat=data.nom_candidat or utilisateur.nom_complet,
        date_candidature=data.date_candidature,
        statut=data.statut,
        date_relance=data.date_relance,
        prochaine_action=data.prochaine_action,
        cv_fichier=data.cv_fichier,
        lettre_motivation_fichier=data.lettre_motivation_fichier,
        notes=data.notes
    )

    db.add(nouvelle_candidature)
    db.commit()
    db.refresh(nouvelle_candidature)

    return {
        "message": "Candidature ajoutée avec succès.",
        "candidature": {
            "candidature_id": nouvelle_candidature.candidature_id,
            "utilisateur_id": nouvelle_candidature.utilisateur_id,
            "offer_id": nouvelle_candidature.offer_id,
            "entreprise_id": nouvelle_candidature.entreprise_id,
            "nom_candidat": nouvelle_candidature.nom_candidat,
            "date_candidature": nouvelle_candidature.date_candidature,
            "statut": nouvelle_candidature.statut,
            "date_relance": nouvelle_candidature.date_relance,
            "prochaine_action": nouvelle_candidature.prochaine_action,
            "cv_fichier": nouvelle_candidature.cv_fichier,
            "lettre_motivation_fichier": nouvelle_candidature.lettre_motivation_fichier,
            "notes": nouvelle_candidature.notes
        }
    }


# Afficher les candidatures de l'utilisateur connecté
@app.get("/api/candidatures")
def afficher_candidatures(
    utilisateur: Utilisateur = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    candidatures = db.query(Candidature).filter(
        Candidature.utilisateur_id == utilisateur.utilisateur_id
    ).order_by(
        Candidature.date_candidature.desc()
    ).all()

    return [
        {
            "candidature_id": c.candidature_id,
            "offer_id": c.offer_id,
            "entreprise_id": c.entreprise_id,
            "nom_candidat": c.nom_candidat,
            "date_candidature": c.date_candidature,
            "statut": c.statut,
            "date_relance": c.date_relance,
            "prochaine_action": c.prochaine_action,
            "cv_fichier": c.cv_fichier,
            "lettre_motivation_fichier": c.lettre_motivation_fichier,
            "notes": c.notes
        }
        for c in candidatures
    ]


# Consulter une candidature précise
@app.get("/api/candidatures/{candidature_id}")
def detail_candidature(
    candidature_id: str,
    utilisateur: Utilisateur = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    candidature = db.query(Candidature).filter(
        Candidature.candidature_id == candidature_id,
        Candidature.utilisateur_id == utilisateur.utilisateur_id
    ).first()

    if not candidature:
        raise HTTPException(
            status_code=404,
            detail="Candidature introuvable."
        )

    return {
        "candidature_id": candidature.candidature_id,
        "offer_id": candidature.offer_id,
        "entreprise_id": candidature.entreprise_id,
        "nom_candidat": candidature.nom_candidat,
        "date_candidature": candidature.date_candidature,
        "statut": candidature.statut,
        "date_relance": candidature.date_relance,
        "prochaine_action": candidature.prochaine_action,
        "cv_fichier": candidature.cv_fichier,
        "lettre_motivation_fichier": candidature.lettre_motivation_fichier,
        "notes": candidature.notes
    }


# Modifier une candidature
@app.put("/api/candidatures/{candidature_id}")
def modifier_candidature(
    candidature_id: str,
    data: CandidatureUpdate,
    utilisateur: Utilisateur = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    candidature = db.query(Candidature).filter(
        Candidature.candidature_id == candidature_id,
        Candidature.utilisateur_id == utilisateur.utilisateur_id
    ).first()

    if not candidature:
        raise HTTPException(
            status_code=404,
            detail="Candidature introuvable."
        )

    modifications = data.model_dump(exclude_unset=True)

    if (
        "statut" in modifications
        and modifications["statut"] not in STATUTS_CANDIDATURE
    ):
        raise HTTPException(
            status_code=400,
            detail="Statut de candidature invalide."
        )

    for champ, valeur in modifications.items():
        setattr(candidature, champ, valeur)

    db.commit()
    db.refresh(candidature)

    return {
        "message": "Candidature modifiée avec succès.",
        "candidature_id": candidature.candidature_id,
        "statut": candidature.statut
    }


# Supprimer une candidature
@app.delete("/api/candidatures/{candidature_id}")
def supprimer_candidature(
    candidature_id: str,
    utilisateur: Utilisateur = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    candidature = db.query(Candidature).filter(
        Candidature.candidature_id == candidature_id,
        Candidature.utilisateur_id == utilisateur.utilisateur_id
    ).first()

    if not candidature:
        raise HTTPException(
            status_code=404,
            detail="Candidature introuvable."
        )

    db.delete(candidature)
    db.commit()

    return {
        "message": "Candidature supprimée avec succès."
    }
