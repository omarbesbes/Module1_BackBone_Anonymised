from flask import Blueprint, render_template, request, redirect, url_for, flash, current_app, session
from .models import db, AppelOffre,DocumentAttestation,DriveConfig
from werkzeug.utils import secure_filename
from processing.drive_watcher import get_drive_service
import json
import os
from google_auth_oauthlib.flow import Flow


def extract_folder_id(drive_link: str) -> str:
    """
    Exemple: 
       https://drive.google.com/drive/folders/XXXXXXXXXXX?usp=sharing
    On veut récupérer: XXXXXXXXXXX
    """
    if not drive_link:
        return ""

    parts = drive_link.split('/folders/')
    if len(parts) < 2:
        # cas où le lien ne contient pas /folders/
        return drive_link  # ou ""

    # Prendre tout après /folders/
    rest = parts[1]
    # Couper si on a un '?'
    rest = rest.split('?')[0]
    # Enlever éventuellement un trailing /
    rest = rest.strip('/')

    return rest

def lire_3_dernier_CA(file_path="./chiffres_d_affaires.txt"):
    data = []
    with open(file_path, "r", encoding="utf-8") as f:
        lines = f.readlines()
    for line in lines:
        line = line.strip()
        if not line:
            continue
        parts = line.split(", ")
        if len(parts) == 2:
            data.append((parts[0], parts[1]))
    return data


def ecrire_3_dernier_CA(data, file_path="./chiffres_d_affaires.txt"):
    with open(file_path, "w", encoding="utf-8") as f:
        for (periode, ca) in data:
            f.write(f"{periode}, {ca}\n")

main_bp = Blueprint('main', __name__)

@main_bp.route('/')
def index():
    needs_google_auth = False
    try:
        service = get_drive_service()  # On tente d'obtenir un service
    except Exception as e:
        # Si erreur => on suppose qu'on a un token invalide
        needs_google_auth = True
    # On affiche tous les appels, sauf ceux ARCHIVE
    appels = AppelOffre.query \
        .filter(AppelOffre.statut_appel_offre != "ARCHIVE") \
        .order_by(AppelOffre.date_traitement.desc()) \
        .all()
    return render_template('index.html', appels=appels, needs_google_auth=needs_google_auth)

@main_bp.route('/archive')
def archive():
    # Sélectionner uniquement ceux dont statut=ARCHIVE
    appels_archives = AppelOffre.query \
        .filter_by(statut_appel_offre="ARCHIVE") \
        .order_by(AppelOffre.date_traitement.desc()) \
        .all()
    return render_template('archive.html', appels=appels_archives)

@main_bp.route('/validate/<int:appel_id>', methods=['GET', 'POST'])
def validate_lots(appel_id):
    appel = AppelOffre.query.get_or_404(appel_id)

    # Charger les lots depuis la base (format JSON -> Python)
    tous_les_lots = []
    lots_interet = []

    if appel.Listes_tous_les_lots:
        tous_les_lots = json.loads(appel.Listes_tous_les_lots)  
    if appel.Liste_lots_interet:
        lots_interet = json.loads(appel.Liste_lots_interet)

    if request.method == 'POST':
        # Récupérer la liste cochée dans le formulaire
        selected_lots = request.form.getlist('lots')

        # Mise à jour BDD (rapide)
        appel.Liste_lots_interet = json.dumps(selected_lots, ensure_ascii=False)
        appel.statut_appel_offre = "EN_COURS"
        db.session.commit()

        # On redirige immédiatement (sans attendre la fin)
        flash("Lots enregistrés. Le traitement final est lancé en arrière-plan.", "info")
        return redirect(url_for('main.index'))
    # Méthode GET => on affiche la page
    return render_template(
        'validate.html',
        appel=appel,
        tous_les_lots=tous_les_lots,
        lots_interet=lots_interet
    )


@main_bp.route('/settings', methods=['GET', 'POST'])
def settings():
    # Lecture du fichier CA
    data_ca = []
    path_ca = os.path.join(".", "chiffres_d_affaires.txt")  
    # ou un chemin absolu si besoin
    if os.path.exists(path_ca):
        data_ca = lire_3_dernier_CA(path_ca)
    else:
        # par défaut, on crée un "squelette" 
        data_ca = [
            ("Exercice du 01/10/2020 au 30/09/2021", "2 925 600"),
            ("Exercice du 01/10/2021 au 30/09/2022", "4 000 676"),
            ("Exercice du 01/10/2022 au 30/09/2023", "4 952 272"),
        ]
        ecrire_3_dernier_CA(data_ca, path_ca)
    # Récupérer tous les documents existants (triés par id ou label)
    docs = DocumentAttestation.query.order_by(DocumentAttestation.id).all()
    drive_config_db = DriveConfig.query.first()
    if request.method == 'POST':
        action = request.form.get("action")
        
        # Vérifier si l'utilisateur vient de soumettre le formulaire CA
        if action == "updateCA":
            # Récupérer les nouvelles valeurs
            new_periode_1 = request.form.get("periode_1", "").strip()
            new_ca_1      = request.form.get("ca_1", "").strip()
            new_periode_2 = request.form.get("periode_2", "").strip()
            new_ca_2      = request.form.get("ca_2", "").strip()
            new_periode_3 = request.form.get("periode_3", "").strip()
            new_ca_3      = request.form.get("ca_3", "").strip()

            # Construire la nouvelle liste
            new_data = [
                (new_periode_1, new_ca_1),
                (new_periode_2, new_ca_2),
                (new_periode_3, new_ca_3),
            ]
            # Écrire dans le fichier
            ecrire_3_dernier_CA(new_data, path_ca)
            flash("Chiffres d'affaires mis à jour avec succès.", "success")
            return redirect(url_for("main.settings"))

        elif action == "updateDOCS":
            for doc in docs:
                field_name = f"file_{doc.id}"
                if field_name in request.files:
                    file_ = request.files[field_name]
                    if file_ and file_.filename != '':
                        # Sécuriser le nom
                        filename = secure_filename(file_.filename)

                        # Sauvegarder physiquement
                        save_path = os.path.join(
                            current_app.config["UPLOAD_FOLDER"], 
                            filename
                        )
                        os.makedirs(current_app.config["UPLOAD_FOLDER"], exist_ok=True)
                        file_.save(save_path)
                        
                        # Mettre à jour la BDD: 
                        # le doc (DocumentAttestation) a maintenant ce nouveau filename
                        doc.filename = filename

                        flash(f"Fichier uploadé pour {doc.label}: {filename}", "success")

            db.session.commit()

        elif action == "updateDRIVE":
            watch_folder_link = request.form.get("watch_folder_link", "").strip()
            output_folder_link = request.form.get("output_folder_link", "").strip()
            notif_email = request.form.get("notif_email", "").strip()

            watch_id = extract_folder_id(watch_folder_link)
            output_id = extract_folder_id(output_folder_link)

            if not drive_config_db:
                drive_config_db = DriveConfig()
                db.session.add(drive_config_db)

            drive_config_db.watch_folder_id = watch_id
            drive_config_db.output_folder_id = output_id
            drive_config_db.notif_email = notif_email

            db.session.commit()
            flash("IDs Drive et e-mail notification mis à jour avec succès.", "success")
            return redirect(url_for("main.settings"))

        return redirect(url_for('main.settings'))

    # GET => affiche le formulaire
    drive_config_data = {}
    if drive_config_db:
        # pour l'affichage, on reconstruit éventuellement un lien complet, par ex :
        drive_config_data['watch_folder_id_link'] = f"https://drive.google.com/drive/folders/{drive_config_db.watch_folder_id}" if drive_config_db.watch_folder_id else ""
        drive_config_data['output_folder_id_link'] = f"https://drive.google.com/drive/folders/{drive_config_db.output_folder_id}" if drive_config_db.output_folder_id else ""
        # Le champ 'notif_email' n'a pas besoin d'être transformé, on le prend tel quel
        drive_config_data['notif_email'] = drive_config_db.notif_email or ""
    return render_template('settings.html', docs=docs,data_ca=data_ca,drive_config=drive_config_data)

@main_bp.route('/archiver/<int:appel_id>', methods=['POST', 'GET'])
def archiver_appel(appel_id):
    """Passe le statut d'un AO de TERMINE à ARCHIVE."""
    ao = AppelOffre.query.get_or_404(appel_id)
    if ao.statut_appel_offre == 'TERMINE':
        ao.statut_appel_offre = 'ARCHIVE'
        db.session.commit()
        flash(f"Appel d'offre #{ao.id} archivé.", "info")
    return redirect(url_for('main.index'))


@main_bp.route('/desarchiver/<int:appel_id>', methods=['POST', 'GET'])
def desarchiver_appel(appel_id):
    """Passe le statut d'un AO ARCHIVE à TERMINE."""
    ao = AppelOffre.query.get_or_404(appel_id)
    if ao.statut_appel_offre == 'ARCHIVE':
        ao.statut_appel_offre = 'TERMINE'
        db.session.commit()
        flash(f"Appel d'offre #{ao.id} désarchivé (statut=TERMINE).", "info")
    return redirect(url_for('main.archive'))


@main_bp.route('/arreter/<int:appel_id>', methods=['POST', 'GET'])
def arreter_appel(appel_id):
    """Passe le statut d'un AO de EN_COURS à ARRETE (ou autre)"""
    ao = AppelOffre.query.get_or_404(appel_id)
    if ao.statut_appel_offre == 'EN_COURS':
        ao.statut_appel_offre = 'ARRETE'
        db.session.commit()
        flash(f"Appel d'offre #{ao.id} arrêté.", "warning")
    return redirect(url_for('main.index'))



@main_bp.route('/google_auth')
def google_auth():
    """
    1) Initialise le flow OAuth 'web server'.
    2) Construit l'URL de redirection (vers comptes Google).
    3) Redirige l'utilisateur vers cette URL.
    """
    # On indique où se trouve votre fichier JSON
    client_secrets_file = "client_secret.json"
    # Le SCOPES doit correspondre à ce que vous aviez : Drive + Gmail
    SCOPES = ['https://www.googleapis.com/auth/drive','https://www.googleapis.com/auth/gmail.compose']

    flow = Flow.from_client_secrets_file(
        client_secrets_file=client_secrets_file,
        scopes=SCOPES,
        redirect_uri="https://xxxxxxxxxxx/google_callback",  # EXACTEMENT le même
    )

    # Générer l'URL vers laquelle on va rediriger l'utilisateur
    # En "offline" pour récupérer un refresh token. 
    # "include_granted_scopes" = true pour éviter de redemander 50 fois
    authorization_url, state = flow.authorization_url(
        access_type='offline',
        include_granted_scopes='true',
        prompt='consent'
    )

    # On stocke le state dans la session pour la récupérer ensuite
    session['oauth_state'] = state

    return redirect(authorization_url)


@main_bp.route('/google_callback')
def google_callback():
    """
    1) Google redirige ici après login
    2) On récupère le code et le state dans l'URL
    3) On appelle flow.fetch_token(...) pour obtenir des credentials
    4) On enregistre le token (json) dans 'token.json'
    5) On redirige l'utilisateur vers la page souhaitée (ex: index ou settings)
    """
    client_secrets_file = "client_secret.json"
    SCOPES = ['https://www.googleapis.com/auth/drive','https://www.googleapis.com/auth/gmail.compose']

    flow = Flow.from_client_secrets_file(
        client_secrets_file=client_secrets_file,
        scopes=SCOPES,
        redirect_uri="https://xxxxxxxxxxx/google_callback"
    )
    
    # Récupérer le state stocké
    flow.fetch_token(authorization_response=request.url)
    creds = flow.credentials  # google.oauth2.credentials.Credentials

    # Sauvegarder le jeton dans un fichier 'token.json'
    token_path = 'token.json'  # ou un autre chemin dans /app
    with open(token_path, 'w') as token_file:
        token_file.write(creds.to_json())

    flash("Authentification Google réussie. Le token a été mis à jour.", "success")
    return redirect(url_for('main.index'))
