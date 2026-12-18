from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from crud.utilisateur import creer_utilisateur, obtenir_par_email
from db.database import get_db
from schemas.utilisateur import UtilisateurCreation, UtilisateurPublic

router = APIRouter(tags=["Authentification"])


@router.post(
    "/inscription",
    response_model=UtilisateurPublic,
    status_code=status.HTTP_201_CREATED,
)
def inscription(donnees: UtilisateurCreation, db: Session = Depends(get_db)):
    if obtenir_par_email(db, donnees.email):
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Cet e-mail est déjà utilisé",
        )
    return creer_utilisateur(db, donnees)