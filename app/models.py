from flask_sqlalchemy import SQLAlchemy
import json
from datetime import datetime, timezone

db = SQLAlchemy()

class AppelOffre(db.Model):
    __tablename__ = 'appels'
    id = db.Column(db.Integer, primary_key=True)
    identification_acheteur = db.Column(db.Text)
    objet_consultation = db.Column(db.Text)
    type_marche = db.Column(db.Text)
    
    # On stocke les listes dans des colonnes de type Text, contenant du JSON
    Listes_tous_les_lots = db.Column(db.Text)
    Liste_lots_interet = db.Column(db.Text)

    visite_de_site_caractere = db.Column(db.Text)
    visite_de_site_personne_a_contacter = db.Column(db.Text)
    Date_heure = db.Column(db.Text)
    Lieu_rdv = db.Column(db.Text)
    Date_limite_candidature = db.Column(db.Text)
    
    statut_appel_offre = db.Column(db.Text, default="EN_COURS")
    date_traitement = db.Column(db.DateTime, default=datetime.now(timezone.utc))

    extracted_folder = db.Column(db.Text, nullable=True)  # Chemin d'extraction local
    response_dc_json = db.Column(db.Text, nullable=True)         # Stockage JSON des données extraites
    rc_suspects_json = db.Column(db.Text, nullable=True)         # Liste RC candidats (JSON)


    def __repr__(self):
        return f"<AppelOffre #{self.id} - {self.objet_consultation}>"
    
class DocumentAttestation(db.Model):
    __tablename__ = 'document_attestations'
    id = db.Column(db.Integer, primary_key=True)
    label = db.Column(db.String(200), unique=True, nullable=False)
    filename = db.Column(db.String(255), nullable=True)

    def __repr__(self):
        return f"<DocumentAttestation label={self.label}, filename={self.filename}>"
    
class DriveConfig(db.Model):
    __tablename__ = 'drive_config'
    id = db.Column(db.Integer, primary_key=True)
    watch_folder_id = db.Column(db.String(255))
    output_folder_id = db.Column(db.String(255))
    notif_email = db.Column(db.String(255))  # <-- nouveau champ

    def __repr__(self):
        return f"<DriveConfig watch={self.watch_folder_id}, output={self.output_folder_id}, notif_email={self.notif_email}>"
