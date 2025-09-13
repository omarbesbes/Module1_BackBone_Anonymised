from app import create_app
from app.models import db,DocumentAttestation
from dotenv import load_dotenv

app = create_app()

LABELS = [
    "Attestation URSSAF",
    "Attestation de capacités",
    "Attestation décennale et responsabilité civile",
    "Attestation_Caisse_de_congés_payés",
    "Attestation_Prévoyance",
    "Attestation_sur_l'honneur",
    "Certificats de capacite",
    "DECLARATION EFFECTIF ET CHIFFRE AFFAIRES",
    "K-bis",
    "LISTE DE REFERENCES",
    "LISTE DES EQUIPEMENTS",
    "Liste des salariés étrangers soumis à autorisation de travail",
    "PROBTP-Attestation de cotisations",
    "Qualibat",
    "RIB",
    "ENTREPRISE_EXEMPLE Attestation fiscal",
    "ENTREPRISE_EXEMPLE Bilan client n-2",
    "ENTREPRISE_EXEMPLE Bilan client n-1",
    "ENTREPRISE_EXEMPLE Bilan client n",
    "ENTREPRISE_EXEMPLE Liasse TDFC n-2",
    "ENTREPRISE_EXEMPLE Liasse TDFC n-1",
    "ENTREPRISE_EXEMPLE Liasse TDFC n",
    "Attestation RNE",
    "Attestation fiscale",
    "Autre attestation 1",
    "Autre attestation 2",
    "Autre attestation 3",
]
def init_document_attestations():
    for lbl in LABELS:
        exists = DocumentAttestation.query.filter_by(label=lbl).first()
        if not exists:
            new_doc = DocumentAttestation(label=lbl, filename=None)
            db.session.add(new_doc)
    db.session.commit()

if __name__ == "__main__":
    load_dotenv("cle.env", override=True) 
    with app.app_context():
        db.create_all()
        init_document_attestations()
        
    app.run(debug=False, host="0.0.0.0", port=80)
