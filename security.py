import os
from datetime import datetime, timedelta, timezone

import jwt
from dotenv import load_dotenv
from pwdlib import PasswordHash

load_dotenv()

SECRET_KEY = os.getenv("SECRET_KEY")
if not SECRET_KEY:
    raise RuntimeError("SECRET_KEY manquante dans le fichier .env")

ALGORITHM = "HS256"
DUREE_JETON_MINUTES = 60 * 24

password_hash = PasswordHash.recommended()


def hacher_mot_de_passe(mot_de_passe: str) -> str:
    return password_hash.hash(mot_de_passe)


def verifier_mot_de_passe(mot_de_passe: str, empreinte: str) -> bool:
    return password_hash.verify(mot_de_passe, empreinte)


def creer_jeton(utilisateur_id: int) -> str:
    expiration = datetime.now(timezone.utc) + timedelta(minutes=DUREE_JETON_MINUTES)
    contenu = {"sub": str(utilisateur_id), "exp": expiration}
    return jwt.encode(contenu, SECRET_KEY, algorithm=ALGORITHM)


def lire_jeton(jeton: str) -> dict | None:
    try:
        return jwt.decode(jeton, SECRET_KEY, algorithms=[ALGORITHM])
    except jwt.PyJWTError:
        return None