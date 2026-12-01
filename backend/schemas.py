
from pydantic import BaseModel, EmailStr, Field


class InscriptionRequest(BaseModel):
    nom_complet: str = Field(min_length=2, max_length=100)
    email: EmailStr
    mot_de_passe: str = Field(min_length=8, max_length=72)


class ConnexionRequest(BaseModel):
    email: EmailStr
    mot_de_passe: str


class UtilisateurResponse(BaseModel):
    utilisateur_id: str
    nom_complet: str
    email: EmailStr


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    utilisateur: UtilisateurResponse



from typing import Optional
from pydantic import BaseModel, Field


class CandidatureCreate(BaseModel):
    offer_id: Optional[str] = None
    entreprise_id: Optional[str] = None
    nom_candidat: Optional[str] = None
    date_candidature: Optional[str] = None
    statut: str = "À préparer"
    date_relance: Optional[str] = None
    prochaine_action: Optional[str] = None
    cv_fichier: Optional[str] = None
    lettre_motivation_fichier: Optional[str] = None
    notes: Optional[str] = None


class CandidatureUpdate(BaseModel):
    statut: Optional[str] = None
    date_candidature: Optional[str] = None
    date_relance: Optional[str] = None
    prochaine_action: Optional[str] = None
    cv_fichier: Optional[str] = None
    lettre_motivation_fichier: Optional[str] = None
    notes: Optional[str] = None
