from typing import Literal

from pydantic import BaseModel, ConfigDict, EmailStr, Field

from models.models import Role


class UtilisateurCreation(BaseModel):
    email: EmailStr
    mot_de_passe: str = Field(min_length=8, max_length=128)
    nom_complet: str = Field(min_length=2, max_length=150)
    role: Literal["VENDEUSE", "ACHETEUSE"]
    pays: str = Field(min_length=2, max_length=60)
    ville: str = Field(min_length=2, max_length=80)
    telephone_whatsapp: str = Field(min_length=8, max_length=30)


class UtilisateurPublic(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    email: EmailStr
    nom_complet: str
    role: Role
    pays: str
    ville: str
    est_verifie: bool