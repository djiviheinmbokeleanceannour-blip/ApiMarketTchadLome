

import enum
from datetime import datetime

from sqlalchemy import (
    Boolean,
    CheckConstraint,
    DateTime,
    Enum,
    Float,
    ForeignKey,
    Integer,
    MetaData,
    String,
    Text,
    UniqueConstraint,
    func,
)
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, relationship

# Noms de contraintes stables : indispensable pour que Alembic puisse
# les modifier ou les supprimer plus tard sans erreur.
NAMING_CONVENTION = {
    "ix": "ix_%(column_0_label)s",
    "uq": "uq_%(table_name)s_%(column_0_name)s",
    "ck": "ck_%(table_name)s_%(constraint_name)s",
    "fk": "fk_%(table_name)s_%(column_0_name)s_%(referred_table_name)s",
    "pk": "pk_%(table_name)s",
}


class Base(DeclarativeBase):
    metadata = MetaData(naming_convention=NAMING_CONVENTION)


# --------------------------------------------------------------------------
# Listes de valeurs fixes (enum)
# --------------------------------------------------------------------------
class Role(str, enum.Enum):
    VENDEUSE = "VENDEUSE"
    ACHETEUSE = "ACHETEUSE"
    ADMIN = "ADMIN"


class Statut(str, enum.Enum):
    EN_ATTENTE_VENDEUSE = "EN_ATTENTE_VENDEUSE"
    VALIDEE = "VALIDEE"
    PRISE_EN_CHARGE = "PRISE_EN_CHARGE"
    REFUSEE = "REFUSEE"
    ANNULEE = "ANNULEE"
    EXPIREE = "EXPIREE"


class TypeOption(str, enum.Enum):
    LOT = "LOT"
    CHOIX_LIBRE = "CHOIX_LIBRE"


class ModePrix(str, enum.Enum):
    PAR_UNITE = "PAR_UNITE"
    POUR_LE_LOT = "POUR_LE_LOT"


# --------------------------------------------------------------------------
# Tables
# --------------------------------------------------------------------------
class Utilisateur(Base):
    __tablename__ = "utilisateurs"
    __table_args__ = (
        CheckConstraint("latitude IS NULL OR latitude BETWEEN -90 AND 90", name="latitude_valide"),
        CheckConstraint("longitude IS NULL OR longitude BETWEEN -180 AND 180", name="longitude_valide"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    email: Mapped[str] = mapped_column(String(255), unique=True, index=True)
    # Nullable : un compte créé via un réseau social n'a pas de mot de passe.
    mot_de_passe_hache: Mapped[str | None] = mapped_column(String(255))
    nom_complet: Mapped[str] = mapped_column(String(150))
    role: Mapped[Role] = mapped_column(Enum(Role, name="role"))
    pays: Mapped[str] = mapped_column(String(60))
    ville: Mapped[str] = mapped_column(String(80))
    telephone_whatsapp: Mapped[str] = mapped_column(String(30))
    est_verifie: Mapped[bool] = mapped_column(Boolean, server_default="false")
    # Localisation de la vendeuse (visible seulement de l'Administrateur)
    adresse_marche: Mapped[str | None] = mapped_column(String(255))
    latitude: Mapped[float | None] = mapped_column(Float)
    longitude: Mapped[float | None] = mapped_column(Float)
    date_creation: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())

    produits: Mapped[list["Produit"]] = relationship(back_populates="vendeuse")


class Categorie(Base):
    __tablename__ = "categories"

    id: Mapped[int] = mapped_column(primary_key=True)
    nom: Mapped[str] = mapped_column(String(80), unique=True)

    produits: Mapped[list["Produit"]] = relationship(back_populates="categorie")


class Produit(Base):
    __tablename__ = "produits"

    id: Mapped[int] = mapped_column(primary_key=True)
    vendeuse_id: Mapped[int] = mapped_column(ForeignKey("utilisateurs.id"), index=True)
    categorie_id: Mapped[int] = mapped_column(ForeignKey("categories.id"), index=True)
    titre: Mapped[str] = mapped_column(String(200))
    description: Mapped[str] = mapped_column(Text)
    est_actif: Mapped[bool] = mapped_column(Boolean, server_default="true", index=True)
    date_creation: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    date_modification: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now()
    )

    vendeuse: Mapped["Utilisateur"] = relationship(back_populates="produits")
    categorie: Mapped["Categorie"] = relationship(back_populates="produits")
    images: Mapped[list["ImageProduit"]] = relationship(back_populates="produit", cascade="all, delete-orphan")
    variantes: Mapped[list["VarianteCouleur"]] = relationship(back_populates="produit", cascade="all, delete-orphan")
    paliers: Mapped[list["PalierPrix"]] = relationship(back_populates="produit", cascade="all, delete-orphan")


class VarianteCouleur(Base):
    __tablename__ = "variantes_couleur"
    __table_args__ = (UniqueConstraint("produit_id", "nom_couleur", name="uq_variantes_couleur_produit_nom"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    produit_id: Mapped[int] = mapped_column(ForeignKey("produits.id", ondelete="CASCADE"), index=True)
    nom_couleur: Mapped[str] = mapped_column(String(60))

    produit: Mapped["Produit"] = relationship(back_populates="variantes")


class ImageProduit(Base):
    __tablename__ = "images_produit"

    id: Mapped[int] = mapped_column(primary_key=True)
    produit_id: Mapped[int] = mapped_column(ForeignKey("produits.id", ondelete="CASCADE"), index=True)
    url: Mapped[str] = mapped_column(String(500))
    # Couleur liée (facultatif). Si la couleur est supprimée, l'image reste au produit.
    variante_id: Mapped[int | None] = mapped_column(ForeignKey("variantes_couleur.id", ondelete="SET NULL"))

    produit: Mapped["Produit"] = relationship(back_populates="images")


class PalierPrix(Base):
    """Option de vente : lot prédéfini ou choix libre, prix par unité ou pour le lot."""

    __tablename__ = "paliers_prix"
    __table_args__ = (
        CheckConstraint("quantite_min >= 1", name="quantite_min_positive"),
        CheckConstraint("quantite_max IS NULL OR quantite_max >= quantite_min", name="quantite_max_valide"),
        CheckConstraint("prix_fcfa > 0", name="prix_positif"),
        # Un lot a une quantité fixe.
        CheckConstraint("type <> 'LOT' OR quantite_max = quantite_min", name="lot_quantite_fixe"),
        # Un prix « pour le lot entier » suppose une quantité fixe.
        CheckConstraint("mode_prix <> 'POUR_LE_LOT' OR quantite_max = quantite_min", name="prix_lot_quantite_fixe"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    produit_id: Mapped[int] = mapped_column(ForeignKey("produits.id", ondelete="CASCADE"), index=True)
    type: Mapped[TypeOption] = mapped_column(Enum(TypeOption, name="type_option"))
    quantite_min: Mapped[int] = mapped_column(Integer)
    quantite_max: Mapped[int | None] = mapped_column(Integer)  # NULL = « et plus »
    mode_prix: Mapped[ModePrix] = mapped_column(Enum(ModePrix, name="mode_prix"))
    prix_fcfa: Mapped[int] = mapped_column(Integer)

    produit: Mapped["Produit"] = relationship(back_populates="paliers")
    composition: Mapped[list["CompositionLot"]] = relationship(back_populates="palier", cascade="all, delete-orphan")


class CompositionLot(Base):
    """Répartition par couleur d'un lot prédéfini (ex. 12 pièces = 3 rouges, 5 noirs...)."""

    __tablename__ = "compositions_lot"
    __table_args__ = (
        UniqueConstraint("palier_id", "variante_id", name="uq_compositions_lot_palier_variante"),
        CheckConstraint("quantite > 0", name="quantite_positive"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    palier_id: Mapped[int] = mapped_column(ForeignKey("paliers_prix.id", ondelete="CASCADE"), index=True)
    variante_id: Mapped[int] = mapped_column(ForeignKey("variantes_couleur.id", ondelete="CASCADE"))
    quantite: Mapped[int] = mapped_column(Integer)

    palier: Mapped["PalierPrix"] = relationship(back_populates="composition")


class DemandeAchat(Base):
    __tablename__ = "demandes_achat"
    __table_args__ = (
        CheckConstraint("quantite_totale > 0", name="quantite_positive"),
        CheckConstraint("prix_applique > 0", name="prix_positif"),
        CheckConstraint("total_produits_fcfa > 0", name="total_positif"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    code_demande: Mapped[str] = mapped_column(String(20), unique=True)
    acheteuse_id: Mapped[int] = mapped_column(ForeignKey("utilisateurs.id"), index=True)
    produit_id: Mapped[int] = mapped_column(ForeignKey("produits.id"), index=True)
    palier_id: Mapped[int] = mapped_column(ForeignKey("paliers_prix.id"))
    quantite_totale: Mapped[int] = mapped_column(Integer)
    # Prix figés à l'envoi : une modification ultérieure des options ne les change pas.
    prix_applique: Mapped[int] = mapped_column(Integer)
    total_produits_fcfa: Mapped[int] = mapped_column(Integer)
    statut: Mapped[Statut] = mapped_column(
        Enum(Statut, name="statut"),
        default=Statut.EN_ATTENTE_VENDEUSE,
        server_default=Statut.EN_ATTENTE_VENDEUSE.value,
        index=True,
    )
    date_creation: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), index=True)
    date_reponse: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    date_prise_en_charge: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    # Évite d'envoyer plusieurs fois le rappel de 24 h à l'Administrateur.
    rappel_envoye: Mapped[bool] = mapped_column(Boolean, default=False, server_default="false")

    lignes: Mapped[list["LigneDemande"]] = relationship(back_populates="demande", cascade="all, delete-orphan")


class LigneDemande(Base):
    __tablename__ = "lignes_demande"
    __table_args__ = (
        UniqueConstraint("demande_id", "variante_id", name="uq_lignes_demande_demande_variante"),
        CheckConstraint("quantite > 0", name="quantite_positive"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    demande_id: Mapped[int] = mapped_column(ForeignKey("demandes_achat.id", ondelete="CASCADE"), index=True)
    variante_id: Mapped[int] = mapped_column(ForeignKey("variantes_couleur.id"))
    quantite: Mapped[int] = mapped_column(Integer)

    demande: Mapped["DemandeAchat"] = relationship(back_populates="lignes")


class Parametre(Base):
    """Réglages modifiables sans republier l'application (texte du bandeau des frais, délais)."""

    __tablename__ = "parametres"

    cle: Mapped[str] = mapped_column(String(80), primary_key=True)
    valeur: Mapped[str] = mapped_column(Text)
