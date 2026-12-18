from fastapi import FastAPI

from routers import auth

app = FastAPI(title="Marché Togo-Tchad")

app.include_router(auth.router)


@app.get("/")
def accueil():
    return {"message": "L'API fonctionne"}