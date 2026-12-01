from sqlalchemy import Column, Text, Integer, Float, ForeignKey, Boolean, DateTime
from sqlalchemy.sql import func
from sqlalchemy import Column, Text, Integer, Float, ForeignKey
from backend.database import Base


class Entreprise(Base):
    __tablename__ = "entreprises"

    company_id = Column(Text, primary_key=True)
    place_id = Column(Text)
    nom = Column(Text)
    nom_normalise = Column(Text)
    secteur = Column(Text)
    categorie_google = Column(Text)
    ville = Column(Text)
    adresse = Column(Text)
    telephone = Column(Text)
    email = Column(Text)
    telephone_normalise = Column(Text)
    site_web = Column(Text)
    site_web_domaine = Column(Text)
    google_maps = Column(Text)
    latitude = Column(Float)
    longitude = Column(Float)
    note_google = Column(Float)
    nombre_avis_google = Column(Float)
    source = Column(Text)
    date_collecte = Column(Text)
    statut_site_web = Column(Text)
    statut_telephone = Column(Text)
    doublon_potentiel_nom_ville = Column(Integer)
    a_verifier = Column(Integer)


class Offre(Base):
    __tablename__ = "offres"

    offer_id = Column(Text, primary_key=True)
    titre_poste = Column(Text)
    entreprise_id = Column(Text, ForeignKey("entreprises.company_id"))
    nom_entreprise_source = Column(Text)
    ville = Column(Text)
    secteur = Column(Text)
    type_contrat = Column(Text)
    type_opportunite = Column(Text)
    niveau_etudes = Column(Text)
    experience = Column(Text)
    competences = Column(Text)
    description = Column(Text)
    date_publication = Column(Text)
    date_limite = Column(Text)
    salaire = Column(Text)
    url_offre = Column(Text)
    url_candidature = Column(Text)
    source = Column(Text)
    date_collecte = Column(Text)
    statut_verification = Column(Text)



class Candidature(Base):
    __tablename__ = "candidatures"

    # Identifiant unique de la candidature
    candidature_id = Column(Text, primary_key=True)

    # Relation avec l'utilisateur connecté
    utilisateur_id = Column(
        Text,
        ForeignKey("utilisateurs.utilisateur_id"),
        nullable=False
    )

    # Relations avec l'offre et l'entreprise
    offer_id = Column(
        Text,
        ForeignKey("offres.offer_id"),
        nullable=True
    )

    entreprise_id = Column(
        Text,
        ForeignKey("entreprises.company_id"),
        nullable=True
    )

    # Informations sur la candidature
    nom_candidat = Column(Text)
    date_candidature = Column(Text)

    # Suivi de la candidature
    statut = Column(Text, default="À préparer")
    date_relance = Column(Text)
    prochaine_action = Column(Text)

    # Documents associés
    cv_fichier = Column(Text)
    lettre_motivation_fichier = Column(Text)

    # Notes personnelles
    notes = Column(Text)



class Favori(Base):
    __tablename__ = "favoris"

    favori_id = Column(Text, primary_key=True)

    utilisateur_id = Column(
        Text,
        ForeignKey("utilisateurs.utilisateur_id"),
        nullable=False
    )

    type_favori = Column(Text, nullable=False)

    reference_id = Column(Text, nullable=False)

    date_ajout = Column(
        DateTime,
        server_default=func.now()
    )


class Utilisateur(Base):
    __tablename__ = "utilisateurs"

    utilisateur_id = Column(Text, primary_key=True)

    nom_complet = Column(Text, nullable=False)

    email = Column(
        Text,
        unique=True,
        nullable=False,
        index=True
    )

    mot_de_passe_hash = Column(Text, nullable=False)

    date_creation = Column(
        DateTime,
        server_default=func.now()
    )

    is_active = Column(
        Boolean,
        default=True,
        nullable=False
    )