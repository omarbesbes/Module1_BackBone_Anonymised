#Les importations nécessaires pour le fonctionnement du programme
import ast
import shutil
import json
import os
import sys
from dotenv import load_dotenv
from datetime import datetime, timezone
from processing.processing_functions import *
import shutil
import ast
from typing import List, Dict, Any, Optional
from flask import current_app

from app.models import db, AppelOffre, DocumentAttestation


###############################################################################
#                       FONCTIONS OUTILS / UTILITAIRES
###############################################################################

def remove_prefix(text: str, prefix: str) -> str:
    """
    Supprime le préfixe `prefix` au début de `text`.
    """
    if text.startswith(prefix):
        result = text[len(prefix):]
        if result.startswith('/'):
            result = result[1:]
        return result
    return text


def liste_tous_les_chemins(extracted_folder: str) -> List[str]:
    """
    Retourne la liste de tous les chemins relatifs dans le dossier `extracted_folder`.
    On parcourt récursivement le dossier.
    """
    chemins = []
    for root, _, files in os.walk(extracted_folder):
        for file in files:
            chemins.append(os.path.relpath(os.path.join(root, file), extracted_folder))
    return chemins


def filtrer_chemins(query: str, liste_chemins: List[str]) -> List[str]:
    """
    Retourne les chemins dont le nom contient la chaîne `query` (minuscule).
    """
    query = query.lower().strip()
    if not query:
        return liste_chemins
    return [chemin for chemin in liste_chemins if query in chemin.lower()]


###############################################################################
#                       FONCTIONS DE « WORKFLOW »
###############################################################################

def extract_zip(zip_file_path: str, destination_folder: str) -> str:
    """
    1) Copie locale d'un fichier ZIP (optionnel si vous l'avez déjà).
    2) Extrait le contenu dans `destination_folder`.
    3) Retourne le chemin complet du dossier extrait.

    :param zip_file_path: Chemin du fichier ZIP à extraire.
    :param destination_folder: Dossier dans lequel extraire.
    :return: Chemin du dossier extrait.
    """
    # Assurez-vous que le dossier existe
    os.makedirs(destination_folder, exist_ok=True)

    # Ex: on suppose que zip_file_path est déjà un chemin local.
    # Si vous recevez un fichier en mémoire, il faudrait l'écrire d'abord sur le disque.
    
    # On définit le chemin où on va décompresser
    extracted_folder = os.path.splitext(zip_file_path)[0]
    extracted_folder = os.path.join(destination_folder, os.path.basename(extracted_folder))
    # On retire .zip dans le nom
    if extracted_folder.endswith('.'):
        extracted_folder = extracted_folder.rstrip('.')

    # Si le dossier existe déjà, on y ajoute un suffixe pour le rendre unique.
    if os.path.exists(extracted_folder):
        count = 1
        new_extracted_folder = f"{extracted_folder}_{count}"
        while os.path.exists(new_extracted_folder):
            count += 1
            new_extracted_folder = f"{extracted_folder}_{count}"
        extracted_folder = new_extracted_folder

    # Effectue l'extraction
    print(f"[INFO] Extraction de {zip_file_path} vers {extracted_folder}...")
    process_root_zip(zip_file_path, extracted_folder)
    print(f"[INFO] Extraction terminée.")

    return extracted_folder


def find_rc_documents(
    extracted_folder: str, 
    top_n: int = 5, 
    embeddings_cache: Optional[Dict] = None
) -> List[str]:
    """
    Recherche les chemins probables de Règlement de Consultation (RC).
    Utilise la fonction `fetch_RC_paths` (votre code existant).
    
    :param extracted_folder: Chemin du dossier déjà extrait.
    :param top_n: Nombre max de chemins proposés par `fetch_RC_paths`.
    :param embeddings_cache: Cache d'embeddings si vous en utilisez un, sinon None.
    :return: Liste des chemins RC détectés.
    """
    if embeddings_cache is None:
        embeddings_cache = {}

    rc_paths_found = fetch_RC_paths(extracted_folder, embeddings_cache, top_n)
    return rc_paths_found



def extract_data_and_lots_from_rc(rc_paths: List[str]) -> Dict[str, Any]:
    """
    Exécute votre logique d'extraction (ex: `extract_data_from_RC`) pour récupérer 
    des informations, dont la liste des lots.

    :param rc_paths: Liste de chemins de RC sélectionnés.
    :return: Un dictionnaire contenant les informations extraites, 
             exemple: {
                "objet_candidature": { "lots": [...] },
                ...
             }
    """
    if not rc_paths:
        raise ValueError("Aucun chemin RC fourni.")
    
    print("[INFO] Extraction des données depuis RC...")
    response_DC = extract_data_from_RC(rc_paths)  # vient de votre code
    print("[INFO] Extraction terminée.")

    return response_DC


def validate_or_update_lots(
    detected_lots: List[str], 
    manual_lots: List[str] = None
) -> List[str]:
    """
    Simule la logique de validation ou de mise à jour des lots.
    - Si `detected_lots` est vide, on utilise `manual_lots`.
    - Sinon, on peut choisir de garder ou de remplacer par `manual_lots`.
    """
    if detected_lots and (manual_lots is None or len(manual_lots) == 0):
        # on garde les lots détectés
        return detected_lots
    # sinon on prend la liste manuelle
    return manual_lots or []


def fill_dc1_dc2(
    extracted_folder: str, 
    response_DC: Dict[str, Any],
    Lots : List[str],
    dc1_template_path: str = './DC1-2019_1.docx',
    dc2_template_path: str = './DC2-2019.docx'
) -> None:
    """
    Remplit DC1/DC2 et écrit le résultat dans le dossier `extracted_folder`.

    :param extracted_folder: Dossier où seront rangés les documents remplis.
    :param response_DC: Données d'extraction (output de extract_data_from_RC).
    :param dc1_template_path: Chemin du modèle DC1.
    :param dc2_template_path: Chemin du modèle DC2.
    """
    outputdc1_path = os.path.join(extracted_folder, 'REPONSE', 'CANDIDATURE', 'DC1-2019.docx')
    outputdc2_path = os.path.join(extracted_folder, 'REPONSE', 'CANDIDATURE', 'DC2-2019.docx')
    
    os.makedirs(os.path.dirname(outputdc1_path), exist_ok=True)

    print("[INFO] Remplissage DC1/DC2 en cours...")
    fill_DC1(dc1_template_path, response_DC,Lots, outputdc1_path)
    fill_DC2(dc2_template_path, response_DC,Lots, outputdc2_path)
    print("[INFO] DC1/DC2 remplis.")


def fill_ae_for_lot(
    extracted_folder: str,
    lot_name: str,
    ae_path: str
) -> None:
    """
    Remplit l'Acte d'Engagement (AE) pour un lot donné.

    :param extracted_folder: Dossier où sera rangé l'AE rempli.
    :param lot_name: Nom (ou code) du lot concerné.
    :param ae_path: Chemin du modèle d'AE utilisé (fichier docx).
    """
    output_ae_path = os.path.join(extracted_folder, 'REPONSE', 'OFFRE', os.path.basename(ae_path))
    os.makedirs(os.path.dirname(output_ae_path), exist_ok=True)

    print(f"[INFO] Remplissage de l'AE pour le lot {lot_name}...")
    status = AE(ae_path, [lot_name], output_ae_path)
    if status:
        print(f"[ERREUR] Problème lors du remplissage AE pour {lot_name}: {status}")
    else:
        print(f"[INFO] AE rempli pour le lot {lot_name}.")


def find_ae_documents_for_lot(
    extracted_folder: str,
    lot: str,
    embeddings_cache: Optional[Dict] = None
) -> List[str]:
    """
    Recherche les chemins probables d'AE pour un lot donné.
    """
    if embeddings_cache is None:
        embeddings_cache = {}
    return fetch_AE_paths(extracted_folder, lot, embeddings_cache)


def create_final_zip_and_fiche(
    extracted_folder: str,
    rc_paths: List[str],
    lots: List[str],
    remove_temp: bool = True
) -> str:
    """
    Génère un résumé projet (fiche résumé), zippe le dossier final,
    et (optionnellement) supprime les fichiers temporaires.

    :param extracted_folder: Dossier qu'on veut zipper.
    :param rc_paths: Les RC utilisés (pour la fiche).
    :param lots: Les lots utilisés (pour la fiche).
    :param remove_temp: Si True, on supprime les dossiers temporaires après zippage.
    :return: Chemin du ZIP final.
    """
    # 1) Créer la fiche et la stocker en base
    output_fiche_resume = os.path.join(extracted_folder, "fiche_resume.txt")
    try:
        fiche = creer_fiche(extracted_folder, rc_paths, lots, output_fiche_resume)
    except Exception as e:
        print("Erreur lors de la création de la fiche résumé")
    
    # Sauvegarde DB (si nécessaire)
    try:
        create_table_if_not_exists()
        save_fiche_in_db(fiche)
    except Exception as e:
        print("Erreur lors de l'enregistrement de la fiche dans la base de données")

    # 2) Création du zip
    zip_output = extracted_folder + "_rempli.zip"
    print(f"[INFO] Zippage du dossier '{extracted_folder}' vers {zip_output} ...")
    shutil.make_archive(extracted_folder + "_rempli", 'zip', extracted_folder)
    print(f"[INFO] Archive créée: {zip_output}")

    # 3) Cleanup éventuel
    if remove_temp:
        try:
            # Supprime l'archive initiale (ex: mon_fichier.zip) si besoin
            initial_zip = extracted_folder + ".zip"
            if os.path.exists(initial_zip):
                os.remove(initial_zip)
            
            # Supprime le dossier extrait
            if os.path.exists(extracted_folder):
                shutil.rmtree(extracted_folder, ignore_errors=True)
        except Exception as e:
            print(f"[ERREUR] lors de la suppression des fichiers temporaires: {e}")

    return zip_output

def pre_traiter_dce(file):
    #Recevoir le ZIP, l'enregistrer
    local_zip_path = file

    print(local_zip_path)

    #Extraire
    extracted_folder = extract_zip(local_zip_path, "./temp_output")
    print(extracted_folder)

    #Trouver les RC
    rc_suspects = find_rc_documents(extracted_folder)
    print(rc_suspects)

    #Extraire les données depuis RC
    rc_text, response_dc = extract_data_and_lots_from_rc(rc_suspects[:5])
    print(response_dc)
    detected_lots = response_dc.get("objet_candidature", {}).get("lots", [])
    detected_lots_str = ", ".join(detected_lots) if isinstance(detected_lots, list) else str(detected_lots)
    print(detected_lots_str)
    print("********")
    response_dc_add = extract_additional_data_from_RC(rc_text,detected_lots_str)
    print(response_dc_add)
    response_dc = response_dc | response_dc_add
    
    #enregistrer dans la bases des appels d'offre avec status de EN_ATTENTE_VALIDATION
    identification_acheteur = response_dc.get("identification_acheteur", "")
    objet_consultation = response_dc.get("objet_consultation", "")
    option = response_dc.get("objet_candidature", {}).get("option_choisie", 3)
    Listes_tous_les_lots = []
    statut_appel_offre = ""
    need_validation = True
    if(option != 1):
        type_marche = "Alloti"
        Listes_tous_les_lots= response_dc.get("liste_tous_les_lots", [])
        statut_appel_offre      = "EN_ATTENTE_VALIDATION"
    else:
        type_marche = "Non Alloti"
        if(len(detected_lots)>0):
            try:
                response_dc["objet_candidature"]["lots"]=None
            except:
                print("erreur")
        statut_appel_offre = "EN_COURS"
        need_validation = False

    
    
    visite = response_dc.get("visite_de_site", {})
    visite_de_site_caractere = "Pas mentionné"
    Date_heure = "Pas mentionné"
    Lieu_rdv = "Pas mentionné"
    visite_de_site_personne_a_contacter = "Pas mentionné"
    if(len(visite)>0):
        if("caractere" in visite):
            visite_de_site_caractere = visite["caractere"]
        if("cate_heure" in visite):
            Date_heure=visite["cate_heure"]
        if("lieu_rdv" in visite):
            Lieu_rdv=visite["lieu_rdv"]
        if("personne_a_contacter" in visite):
            visite_de_site_personne_a_contacter=visite["personne_a_contacter"]

    Date_limite_candidature = response_dc.get("date_limite_candidature", "")


    json_Listes_tous_les_lots = json.dumps(Listes_tous_les_lots, ensure_ascii=False)
    json_Liste_lots_interet = json.dumps(detected_lots, ensure_ascii=False)

    nouvel_ao = AppelOffre(
        identification_acheteur            = identification_acheteur,
        objet_consultation                 = objet_consultation,
        type_marche                        = type_marche,
        Listes_tous_les_lots               = json_Listes_tous_les_lots,
        Liste_lots_interet                 = json_Liste_lots_interet,
        visite_de_site_caractere           = visite_de_site_caractere,
        visite_de_site_personne_a_contacter= visite_de_site_personne_a_contacter,
        Date_heure                         = Date_heure,
        Lieu_rdv                           = Lieu_rdv,
        Date_limite_candidature            = Date_limite_candidature,
        statut_appel_offre                 = statut_appel_offre,
        date_traitement                    = datetime.now(timezone.utc),
        extracted_folder                   = extracted_folder,  # <-- on stocke
        response_dc_json                   = json.dumps(response_dc, ensure_ascii=False),  # <-- on stocke
        rc_suspects_json                   = json.dumps(rc_suspects[:5], ensure_ascii=False)    # <-- on stocke
    )
    db.session.add(nouvel_ao)
    db.session.commit()


    #fin de pré-traitement
    return (need_validation,{"extracted_folder":extracted_folder,"response_dc":response_dc,"selected_rc":rc_suspects[:5]})

    

def traitement_final_dce(extracted_folder,response_dc,selected_rc,Lots):
    #Validation/mise à jour de la liste des lots
    final_lots = validate_or_update_lots(Lots, manual_lots=[])

    #Remplir DC1/DC2
    fill_dc1_dc2(extracted_folder, response_dc, final_lots)

    filled_AE = []
    if(len(final_lots)>0):
        #Pour chaque lot, trouver un AE et le remplir
        for lot in final_lots:
            ae_candidates = find_ae_documents_for_lot(extracted_folder, lot)
            # Choisir l'AE (auto ou manuel)...
            if ae_candidates and not(ae_candidates[0] in filled_AE):
                fill_ae_for_lot(extracted_folder, lot, ae_candidates[0])  # ex: on prend le premier
                filled_AE.append(ae_candidates[0])
            else:
                print(f"[WARNING] Aucun AE trouvé pour le lot {lot}")
    else:
        ae_candidates = find_ae_documents_for_lot(extracted_folder, "")
        # Choisir l'AE (auto ou manuel)...
        if ae_candidates and not(ae_candidates[0] in filled_AE):
            fill_ae_for_lot(extracted_folder, "", ae_candidates[0])  # ex: on prend le premier
            filled_AE.append(ae_candidates[0])
        else:
            print(f"[WARNING] Aucun AE trouvé")


    # Créer le dossier REPONSE/CANDIDATURE s’il n’existe pas
    candidature_dir = os.path.join(extracted_folder, "REPONSE", "CANDIDATURE")
    os.makedirs(candidature_dir, exist_ok=True)

    docs_in_db = DocumentAttestation.query.all()

    # Copier les fichiers réels (s’ils existent) dans le dossier REPONSE/CANDIDATURE
    user_docs_folder = current_app.config["UPLOAD_FOLDER"]

    for doc in docs_in_db:
        if doc.filename:
            src = os.path.join(user_docs_folder, doc.filename)
            if os.path.exists(src):
                dst = os.path.join(candidature_dir, doc.filename)
                shutil.copy2(src, dst)
            else:
                print(f"[WARNING] Le fichier {doc.filename} est référencé mais introuvable.")
        else:
            print(f"[INFO] Pas de fichier pour {doc.label}")

    #Créer le ZIP final + fiche résumé
    final_zip = create_final_zip_and_fiche(extracted_folder, selected_rc, final_lots)

    return final_zip
