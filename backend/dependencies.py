
from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from sqlalchemy.orm import Session

from backend.database import get_db
from backend.models import Utilisateur
from backend.auth import decode_access_token


# Récupérer le token envoyé dans l'en-tête Authorization
security = HTTPBearer()


def get_current_user(
    credentials: HTTPAuthorizationCredentials = Depends(security),
    db: Session = Depends(get_db)
):
    # Récupérer le token
    token = credentials.credentials

    # Vérifier et décoder le token JWT
    utilisateur_id = decode_access_token(token)

    if not utilisateur_id:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Token invalide ou expiré.",
            headers={"WWW-Authenticate": "Bearer"}
        )

    # Rechercher l'utilisateur dans la base de données
    utilisateur = db.query(Utilisateur).filter(
        Utilisateur.utilisateur_id == utilisateur_id
    ).first()

    if not utilisateur:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Utilisateur introuvable."
        )

    if not utilisateur.is_active:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Ce compte est désactivé."
        )

    return utilisateur
