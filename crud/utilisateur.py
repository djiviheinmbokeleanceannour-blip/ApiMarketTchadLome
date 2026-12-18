from sqlalchemy import select
from sqlalchemy.orm import Session

from models.models import Role, Utilisateur
from schemas.utilisateur import UtilisateurCreation
from security import hacher_mot_de_passe


def obtenir_par_email(db: Session, email: str) -> Utilisateur | None:
    return db.scalar(select(Utilisateur).where(Utilisateur.email == email.lower()))


def creer_utilisateur(db: Session, donnees: UtilisateurCreation) -> Utilisateur:
    utilisateur = Utilisateur(
        email=donnees.email.lower(),
        mot_de_passe_hache=hacher_mot_de_passe(donnees.mot_de_passe),
        nom_complet=donnees.nom_complet,
        role=Role(donnees.role),
        pays=donnees.pays,
        ville=donnees.ville,
        telephone_whatsapp=donnees.telephone_whatsapp,
    )
    db.add(utilisateur)
    db.commit()
    db.refresh(utilisateur)
    return utilisateur