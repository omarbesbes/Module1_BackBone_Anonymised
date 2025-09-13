import os
import io
import time
import shutil  # Pour supprimer dossiers/fichiers localement si besoin
import zipfile
import json
from processing.processing_functions import *


import tempfile
import google.auth
from googleapiclient.http import MediaIoBaseDownload, MediaFileUpload
from googleapiclient.errors import HttpError
import pandas as pd
from google.oauth2 import service_account
from googleapiclient.discovery import build
from googleapiclient.http import MediaIoBaseDownload
from googleapiclient.http import MediaFileUpload
import io
from googleapiclient.errors import HttpError
import pickle

from google_auth_oauthlib.flow import InstalledAppFlow
from google.auth.transport.requests import Request
from .module_traitement import *
from dotenv import load_dotenv
from app import create_app
from flask import current_app
from app.models import DriveConfig



# Pour extraire du .7z
try:
    import py7zr  # pip install py7zr
except ImportError:
    py7zr = None

# Pour extraire du .rar
try:
    import rarfile  # pip install rarfile
except ImportError:
    rarfile = None

# -------------------------------------------------
# Configuration
# Dossiers temporaires en local
LOCAL_DOWNLOAD_PATH = "./temp_input"
LOCAL_OUTPUT_PATH = "./temp_output"
# -------------------------------------------------

def get_size(path):
    """
    Calcule la taille d'un fichier ou la taille totale d'un dossier (récursivement).
    """
    if os.path.isfile(path):
        return os.path.getsize(path)
    else:
        total_size = 0
        for root, dirs, files in os.walk(path):
            for f in files:
                fp = os.path.join(root, f)
                total_size += os.path.getsize(fp)
        return total_size


def add_folder_to_zip(folder_path, zip_file, base_folder):
    """
    Ajoute tout le contenu d'un dossier (folder_path) dans l'archive 'zip_file'.
    'base_folder' représente la racine à partir de laquelle on calcule le chemin relatif.
    """
    for root, dirs, files in os.walk(folder_path):
        for file_name in files:
            full_path = os.path.join(root, file_name)
            # Construire le chemin relatif pour l'archive (pour conserver l'arborescence).
            relative_path = os.path.relpath(full_path, start=base_folder)
            zip_file.write(full_path, arcname=relative_path)


def extract_archive_to_temp(archive_path):
    """
    Détecte le type d'archive (zip, 7z, rar, etc.) en se basant sur l'extension du fichier
    et l'extrait dans un dossier temporaire. Renvoie le chemin de ce dossier temporaire.
    
    Lève une exception si le format n'est pas géré ou si la bibliothèque adéquate n'est pas installée.
    """
    archive_lower = archive_path.lower()
    temp_dir = tempfile.mkdtemp()
    #print(temp_dir,archive_path)
    # .zip
    if archive_lower.endswith(".zip"):
        with zipfile.ZipFile(archive_path, 'r') as z:
            z.extractall(temp_dir)

    # .7z
    elif archive_lower.endswith(".7z"):
        if py7zr is None:
            raise RuntimeError("Le support du format 7z nécessite la librairie 'py7zr' non installée.")
        with py7zr.SevenZipFile(archive_path, 'r') as z:
            z.extractall(path=temp_dir)

    # .rar
    elif archive_lower.endswith(".rar"):
        if rarfile is None:
            raise RuntimeError("Le support du format RAR nécessite la librairie 'rarfile' non installée.")
        with rarfile.RarFile(archive_path, 'r') as r:
            r.extractall(path=temp_dir)

    else:
        # Cas non géré : on ne fait rien de spécial (vous pouvez personnaliser la suite).
        # Ici, on lève une exception pour signaler qu'on ne sait pas extraire ce format.
        os.rmdir(temp_dir)  # nettoyer le répertoire vide
        raise RuntimeError(f"Format de fichier non géré ou inconnu : {archive_path}")

    return temp_dir


def compresser_tout_incluant_plus_gros(dossier):
    """
    1. Identifie l'élément le plus volumineux (dossier, .zip, .7z, .rar, etc.) dans `dossier`.
    2. Crée un ZIP final qui porte le nom de cet élément (ajout de .zip si nécessaire).
    3. Ajoute le CONTENU de cet élément principal dans le ZIP (en l'extrayant si nécessaire).
    4. Ajoute également tous les autres éléments du dossier.
    5. Supprime tout, sauf le ZIP final.
    """
    # 1) Lister les éléments dans le dossier
    contenu = [elem for elem in os.listdir(dossier) if not elem.endswith("_merged.zip")]
    if not contenu:
        print("Le dossier est vide. Rien à faire.")
        return

    chemins = [os.path.join(dossier, elem) for elem in contenu]
    plus_gros_element = max(chemins, key=get_size)
    nom_plus_gros = os.path.basename(plus_gros_element)

    print(nom_plus_gros)

    # 2) Nom du ZIP final
    #    Si le plus gros est un dossier ou n'importe quelle archive,
    #    on dérive simplement en ajoutant ".zip" si ce n'est pas déjà l'extension.
    """
    if os.path.isdir(plus_gros_element):
        nom_zip_final = nom_plus_gros + "_merged.zip"
    else:
        # On regarde s'il finit déjà par ".zip"
        if nom_plus_gros.lower().endswith(".zip"):
            nom_zip_final = nom_plus_gros[:-4]+"_merged.zip"
        else:
            # Dans tous les autres cas, on ajoute ".zip"
            nom_zip_final = nom_plus_gros + "_merged.zip"

    """
    nom_zip_final = os.path.basename(dossier)+"_merged.zip"
    chemin_zip_final = os.path.join(dossier, nom_zip_final)
    print("*****",nom_zip_final,chemin_zip_final)

    # 3) Créer le ZIP final et commencer à y ajouter le contenu
    with zipfile.ZipFile(chemin_zip_final, mode='w', compression=zipfile.ZIP_DEFLATED) as zf:
        # 3a) Ajouter le **contenu** du plus gros élément
        if os.path.isdir(plus_gros_element):
            # Cas : c'est un dossier -> on ajoute directement son contenu
            add_folder_to_zip(plus_gros_element, zf, dossier)
        else:
            # Cas : c'est un fichier (peut-être .zip, .7z, .rar, etc.)
            archive_ext = os.path.splitext(plus_gros_element)[1].lower()
            if archive_ext in [".zip", ".7z", ".rar"]:
                # On l'extrait d'abord dans un répertoire temporaire
                temp_dir = extract_archive_to_temp(plus_gros_element)
                # Puis on ajoute ce contenu au zip final
                add_folder_to_zip(temp_dir, zf, temp_dir)
                # On peut supprimer le dossier temporaire tout de suite après
                shutil.rmtree(temp_dir, ignore_errors=True)
            else:
                # Fichier non géré comme archive ou inconnu : on l'ajoute directement.
                # (par exemple un .pdf de grande taille, etc.)
                zf.write(plus_gros_element, arcname=nom_plus_gros)

        # 3b) Ajouter **tous les autres** éléments (ceux qui ne sont pas le plus gros)
        for elem in contenu:
            if elem == nom_plus_gros:
                continue  # déjà géré
            chemin_elem = os.path.join(dossier, elem)

            if os.path.isfile(chemin_elem):
                zf.write(chemin_elem, arcname=elem)
            else:
                # Sous-dossier
                add_folder_to_zip(chemin_elem, zf, dossier)

    # 4) Nettoyer le dossier : tout supprimer sauf le zip final
    for elem in os.listdir(dossier):
        if elem == nom_zip_final:
            continue  # on conserve le zip final
        chemin_elem = os.path.join(dossier, elem)
        if os.path.isfile(chemin_elem) or os.path.islink(chemin_elem):
            os.remove(chemin_elem)
        else:
            shutil.rmtree(chemin_elem)

    print(f"Zip final créé : {chemin_zip_final}")
    return chemin_zip_final

SCOPES = ['https://www.googleapis.com/auth/drive','https://www.googleapis.com/auth/gmail.compose']

def get_drive_service():
    SCOPES = ['https://www.googleapis.com/auth/drive','https://www.googleapis.com/auth/gmail.compose']
    creds = None
    token_path = 'token.json'
    
    if os.path.exists(token_path):
        creds = Credentials.from_authorized_user_file(token_path, SCOPES)

    if creds and creds.valid:
        # OK, rien à faire
        pass
    elif creds and creds.expired and creds.refresh_token:
        # Tenter un refresh
        try:
            creds.refresh(Request())
        except Exception as e:
            print("Erreur lors du refresh. Besoin de ré-authentifier via l'UI.", e)
            raise Exception("REFRESH_ERROR")
    else:
        # Soit pas de creds, soit pas de refresh_token. 
        # => on ne peut pas auto-régénérer, 
        # => on doit faire la re-auth en cliquant sur le bouton
        raise Exception("NO_VALID_TOKEN")

    # A ce stade, creds est valide
    service = build('drive', 'v3', credentials=creds)
    return service


def list_subfolders(service, parent_folder_id):
    """
    Retourne la liste des sous-dossiers (non 'trashed')
    à l'intérieur du dossier parent parent_folder_id.
    """
    query = (
        f"'{parent_folder_id}' in parents and "
        "mimeType = 'application/vnd.google-apps.folder' and "
        "trashed = false"
    )
    response = service.files().list(
        q=query,
        spaces="drive",
        fields="files(id, name)",
    ).execute()
    return response.get('files', [])


def download_folder_contents(service, folder_id, local_path):
    """
    Télécharge tous les fichiers et sous-dossiers depuis
    un dossier Drive (folder_id) vers le chemin local local_path.
    """
    if not os.path.exists(local_path):
        os.makedirs(local_path, exist_ok=True)

    query = f"'{folder_id}' in parents and trashed = false"
    response = service.files().list(
        q=query,
        spaces="drive",
        fields="files(id, name, mimeType)"
    ).execute()
    files = response.get('files', [])

    for f in files:
        file_id = f['id']
        file_name = f['name']
        mime_type = f['mimeType']

        if mime_type == 'application/vnd.google-apps.folder':
            # Sous-dossier => descente récursive
            new_local_path = os.path.join(local_path, file_name)
            download_folder_contents(service, file_id, new_local_path)
        else:
            # Fichier => le télécharger
            local_file_path = os.path.join(local_path, file_name)
            request = service.files().get_media(fileId=file_id)
            fh = io.BytesIO()

            downloader = MediaIoBaseDownload(fh, request)
            done = False
            while not done:
                status, done = downloader.next_chunk()
                if status:
                    print(f"Download {file_name}: {int(status.progress() * 100)}%.")

            # Écrire le contenu dans un fichier local
            with open(local_file_path, 'wb') as out:
                out.write(fh.getvalue())

    return local_path


def delete_folder(service, folder_id):
    """ Supprime (définit comme 'trashed') un dossier sur Google Drive. """
    try:
        service.files().delete(fileId=folder_id).execute()
        print(f"Dossier Drive (ID={folder_id}) supprimé.")
    except HttpError as error:
        print(f"Erreur lors de la suppression du dossier ID={folder_id}: {error}")


def create_drive_folder(service, parent_folder_id, folder_name):
    """
    Crée un sous-dossier sur Google Drive sous `parent_folder_id`.
    Retourne l'ID du nouveau dossier.
    """
    file_metadata = {
        "name": folder_name,
        "parents": [parent_folder_id],
        "mimeType": "application/vnd.google-apps.folder"
    }
    folder = service.files().create(body=file_metadata, fields="id").execute()
    return folder.get('id')


def upload_folder_contents(service, local_path, parent_folder_id):
    """
    Upload récursivement tous les fichiers/sous-dossiers
    de `local_path` vers un dossier Drive `parent_folder_id`.
    """
    # On crée d'abord un dossier qui portera le même nom que le dossier local
    folder_name = os.path.basename(local_path)
    remote_folder_id = create_drive_folder(service, parent_folder_id, folder_name)

    # Parcourt récursivement le contenu local
    for root, dirs, files in os.walk(local_path):
        # Calculer le chemin relatif par rapport à local_path
        relative_path = os.path.relpath(root, local_path)

        # Dossiers: on les crée avant d'uploader les fichiers
        # mais ici on fait simple: on crée un sous-dossier dans Drive
        # si on n'est pas à la racine de local_path.
        if relative_path != ".":
            # Chercher l'ID du dossier parent (à simplifier ou à complexifier selon votre logique)
            # Ici, on va re-créer la même structure dans Drive.
            # => On split le path, on crée dossier par dossier
            folder_id = remote_folder_id
            parts = relative_path.split(os.sep)  # sous-dossiers
            created_folder_path = ""
            for p in parts:
                folder_id = create_drive_folder(service, folder_id, p)
                created_folder_path = os.path.join(created_folder_path, p)

            current_drive_parent_id = folder_id
        else:
            # On est à la racine => c'est le dossier principal déjà créé
            current_drive_parent_id = remote_folder_id

        # Uploader les fichiers
        for filename in files:
            file_path = os.path.join(root, filename)
            file_metadata = {
                "name": filename,
                "parents": [current_drive_parent_id],
            }
            media = MediaFileUpload(file_path, resumable=True)
            service.files().create(body=file_metadata, media_body=media).execute()
            print(f"Fichier uploadé: {file_path}")

    return remote_folder_id


def traiter_appel_offre(input_folder_local, output_folder_local):
    """
    ICI, vous intégrez VOTRE MODULE de traitement.
    - Parcourir le dossier `input_folder_local` qui contient l'appel d'offre.
    - Extraire les formulaires, les remplir...
    - Générer un nouveau dossier complet dans `output_folder_local`.

    Pour l'exemple, on va juste copier tout le contenu d'entrée.
    Mais adaptez ici votre logique métier réelle.
    """
    print(input_folder_local)
    if os.path.isdir(input_folder_local):
        # Cas d'un dossier
        input_zip = compresser_tout_incluant_plus_gros(input_folder_local)
    elif os.path.isfile(input_folder_local) and input_folder_local.lower().endswith('.zip'):
        # Cas d'un fichier zip
        input_zip = input_folder_local
    else:
        print("hi")
        raise ValueError(f"Chemin d'entrée non valide : {input_folder_local}")
    
    print("output_folder_local : ",output_folder_local)
    if os.path.exists(output_folder_local):
        shutil.rmtree(output_folder_local)
    
    need_validation,_ = pre_traiter_dce(input_zip)

    #il faut que si le marché est alloti l'utilisateur confirme le choix des lots et on passe après au traitement_final_dce en passant les informations dans data 

    #shutil.copy(input_zip, output_folder_local+".zip")
    print(f"Traitement du dossier {input_zip} -> {output_folder_local}")
    return (need_validation,input_zip)

def check_database_for_en_cours(service, drive_config):
    # Récupérer tous les AO en cours
    en_cours = AppelOffre.query.filter_by(statut_appel_offre="EN_COURS").all()
    if not en_cours:
        return

    for ao in en_cours:
        print(f"[INFO] Début de traitement final pour AO ID={ao.id}, objet={ao.objet_consultation}")

        extracted_folder = ao.extracted_folder
        response_dc = {}
        selected_rc = []
        if ao.response_dc_json:
            response_dc = json.loads(ao.response_dc_json)
        if ao.rc_suspects_json:
            selected_rc = json.loads(ao.rc_suspects_json)

        # Récupérer les lots qui intéressent l'utilisateur
        selected_lots = []
        if ao.Liste_lots_interet:
            selected_lots = json.loads(ao.Liste_lots_interet)

        final_zip=""
        # Traitement final
        try:
            final_zip = traitement_final_dce(
                extracted_folder=extracted_folder,
                response_dc=response_dc,
                selected_rc=selected_rc,
                Lots=selected_lots
            )
        except Exception as e1:
            print("Erreur lors du traitement final : ",e1)
            continue
        
        #Renommer (os.rename) le zip final en utilisant la proposition
        #    On ajoute l'extension .zip
        new_zip_basename = give_name(response_dc)
        new_zip_name = os.path.join(os.path.dirname(final_zip), f"{new_zip_basename}.zip")

        try:
            os.rename(final_zip, new_zip_name)
            print(f"[INFO] Fichier ZIP renommé en : {new_zip_name}")
            final_zip = new_zip_name
        except Exception as e:
            # On utilise malgré tout l'ancien
            print(f"[WARNING] Erreur lors du renommage du ZIP: {e}")

        # Uploader le ZIP final
        try:
            file_metadata = {
                'name': os.path.basename(final_zip),
                'parents': [drive_config.output_folder_id]
            }
            media = MediaFileUpload(final_zip, mimetype='application/zip', resumable=True)
            service.files().create(body=file_metadata, media_body=media).execute()
        except Exception as e1:
            print("Erreur lors de l'upload du resultat vers le drive final : ",e1)
            continue

        try:
            # Supprimer le zip local
            os.remove(final_zip)
        except Exception as e1:
            print("Erreur lors de la suppression du zip local : ",e1)
            continue

        # Mise à jour du statut
        ao.statut_appel_offre = "TERMINE"
        db.session.commit()

        print(f"[INFO] Traitement final terminé pour AO ID={ao.id}")

def check_drive_for_new_folders(service, drive_config):
    subfolders = list_subfolders(service, drive_config.watch_folder_id)
    if not subfolders:
        print("Aucun nouveau dossier trouvé. (Attente...)")
    else:
         # 1) Lister les sous-dossiers (Appels d'offres) dans drive_config.watch_folder_id
        for folder_info in subfolders:
            folder_id = folder_info["id"]
            folder_name = folder_info["name"]
            print(f"\n=== Nouveau dossier détecté: {folder_name} (ID={folder_id}) ===")

            # 2) Télécharger localement
            local_input_path = os.path.join(LOCAL_DOWNLOAD_PATH, folder_name)
            download_folder_contents(service, folder_id, local_input_path)

            # 3) Traitement / appel au module
            local_output_path = os.path.join(LOCAL_OUTPUT_PATH, folder_name)
            try:
                need_val , input_zip_file = traiter_appel_offre(local_input_path, local_output_path)
                if need_val:
                    print("needs email")
                    try:
                        #send email fin de pré-traitement
                        to_email = drive_config.notif_email or current_app.config["MAIL_RECEVANT_NOTIF"]
                        gmail_send_message("Validation requise",f"Veuillez ouvrir la platforme pour valider les lots pour l'appel d'offre {folder_name}",to_email,current_app.config["MAIL_ENVOYANT_NOTIF"])
                    except Exception as e1:
                        print("Erreur lors de l'envoie de l'email : ",e1)
                # 4) Supprimer le dossier source du Drive
                delete_folder(service, folder_id)
            except Exception as e2:
                print("Erreur lors du pré-traitement : ",e2)

            shutil.rmtree(local_input_path, ignore_errors=True)

def check_drive_for_zip_files(service, drive_config):
    """
    Vérifie la présence de fichiers .zip dans le dossier surveillé sur Google Drive.
    Pour chaque fichier .zip trouvé :
        - Télécharge le fichier localement.
        - Passe le fichier à pre_traiter_dce.
        - Envoie une notification par email.
        - Supprime le fichier .zip du Drive.
        - Nettoie les fichiers locaux temporaires.
    """
    query = f"'{drive_config.watch_folder_id}' in parents and trashed = false and mimeType = 'application/zip'"
    response = service.files().list(
        q=query,
        spaces="drive",
        fields="files(id, name)"
    ).execute()
    zip_files = response.get('files', [])

    if not zip_files:
        print("Aucun fichier .zip trouvé. (Attente...)")
        return

    for zip_info in zip_files:
        zip_id = zip_info['id']
        zip_name = zip_info['name']
        print(f"\n=== Nouveau fichier ZIP détecté: {zip_name} (ID={zip_id}) ===")

        # Définir les chemins locaux
        local_zip_path = os.path.join(LOCAL_DOWNLOAD_PATH, zip_name)
        output_folder_local = os.path.join(LOCAL_OUTPUT_PATH, os.path.splitext(zip_name)[0])

        try:
            # Télécharger le fichier .zip
            request = service.files().get_media(fileId=zip_id)
            with open(local_zip_path, 'wb') as f:
                downloader = MediaIoBaseDownload(f, request)
                done = False
                while not done:
                    status, done = downloader.next_chunk()
                    if status:
                        print(f"Download {zip_name}: {int(status.progress() * 100)}%.")

            # Traiter le fichier .zip
            need_val, _ = traiter_appel_offre(local_zip_path, output_folder_local)
            if(need_val):
                print("needs email")
                # Envoyer une notification par email
                try:
                    to_email = drive_config.notif_email or current_app.config["MAIL_RECEVANT_NOTIF"]
                    gmail_send_message(
                        "Validation requise",
                        f"Veuillez ouvrir la plateforme pour valider les lots pour l'appel d'offre {zip_name}",
                        to_email,
                        current_app.config["MAIL_ENVOYANT_NOTIF"]
                    )
                except Exception as e1:
                    print("Erreur lors de l'envoie de l'email ",e1)

            # Supprimer le fichier .zip du Drive
            delete_folder(service, zip_id)

            # Supprimer le fichier .zip local
            os.remove(local_zip_path)

        except Exception as e:
            print(f"Erreur lors du traitement du fichier ZIP {zip_name}: {e}")
            # Vous pouvez ajouter des actions supplémentaires comme logger l'erreur ou envoyer un email d'alerte


def main():
    load_dotenv("cle.env")
    while True:
        print("Démarrage du watcher...")
        # On peut lire la base ici
        drive_config = DriveConfig.query.first()
        if not drive_config or not drive_config.watch_folder_id or not drive_config.output_folder_id:
            print("Pas de watch_folder_id ou pas de output_folder_id => on dort 5 min")
            db.session.remove()
            time.sleep(30)
            continue

        print("watch_folder_id : ",drive_config.watch_folder_id)
        print("output_folder_id : ",drive_config.output_folder_id)

        try:
            service = get_drive_service()  # Tente de charger/refresh
        except Exception as e:
            print(f"Impossible d'obtenir get_drive_service : {e}")
            print("Attente 5min, puis retente...")
            db.session.remove()
            time.sleep(30)
            continue

        # Si on arrive ici c'est qu'on a un service valide
        try:
            _ = get_credentials_email()  # pareil pour l'email
        except Exception as e:
            print(f"Erreur sur get_credentials_email : {e}")
            print("Attente 5min, puis retente...")
            db.session.remove()
            time.sleep(30)
            continue

        try:
            # Vérifier si de nouveaux dossiers Drive
            try:
                check_drive_for_new_folders(service, drive_config)
            except Exception as e1:
                print("Erreur lors du check des dossiers sur le drive : ",e1)

            time.sleep(10)

            # Vérifier si de nouveaux fichiers ZIP Drive
            try:
                check_drive_for_zip_files(service, drive_config)
            except Exception as e1:
                print("Erreur lors du check des fichiers zip sur le drive : ",e1)

            # Vérifier si des AO en cours dans la BDD
            time.sleep(30)
            try:
                check_database_for_en_cours(service, drive_config)
            except Exception as e1:
                print("Erreur lors du traitement des AO EN_COURS : ",e1)

            # Fermer la session pour forcer la recréation au prochain usage       
            db.session.remove()
            # Attendre 60 secondes avant de rescanner
            time.sleep(300)

        except KeyboardInterrupt:
            print("Arrêt manuel par l'utilisateur.")
            break
        except Exception as e:
            print(f"Erreur inattendue: {e}")
            # Vous pouvez logger l'erreur, envoyer un email, etc.
            db.session.remove()
            time.sleep(300)



if __name__ == "__main__":
    app = create_app()
    with app.app_context():
        main()