from lxml import etree
import os
import json
import zipfile

from datetime import datetime
from langchain_openai import ChatOpenAI
from .convertir import convertir_doc_en_docx,convertir_pdf_en_docx,convertir_rtf_en_docx
from .xml_functions import extract_text_from_docx,modify_xml

# <h4> Acte d'Engagement </h4>

def identify_placeholders(document_text,Lots=None):
    """Identifie les placeholders et les champs à remplir avec o1-preview"""
    chat_model = ChatOpenAI(model="o1-preview")#o1-preview
    date_actuelle = datetime.today().strftime('%d/%m/%Y')
    
    prompt = f"""
Voici le contenu d'un formulaire acte d'engagement que mon entreprise doit remplir (avec un {{idX}} avant chaque run du document pour identifier les runs). 

---
{document_text}
---

Informations de l'entreprise candidate :
- **Nom de l'entreprise** : ENTREPRISE_EXEMPLE XXXXXXXX
- **Activité** : Travaux de menuiserie métallique et serrurerie - XXXXXX
- **Catégorie** : BTP et construction
- **Siège social** : X, RUE EXEMPLE 92XXX VILLE_EXEMPLE
- **Forme juridique** : Société par Actions Simplifiée 
- **SIRET** : XXX XXX XXX XXXXX
- **SIREN** : XXX XXX XXX
- **RCS** : Nanterre B XXX XXX XXX
- **Capital social** : XX.XXX,00 EUROS
- **Immatriculation** : XX-XX-XXXX
- **Code NAF** : XXXXX
- **TVA INTRACOMMUNAUTAIRE** : FR 50 XXX XXX XXX
- **Email entreprise** : contact@entreprise-exemple.fr
- **Email représentant légal** : dirigeant@entreprise-exemple.fr 
- **Téléphone** : XX XX XX XX XX
- **Fax** : XX XX XX XX XX
- **Représentant légal** : Monsieur DIRIGEANT EXEMPLE, PDG
- **RIB** :
  - **TITULAIRE DU COMPTE** : ENTREPRISE_EXEMPLE, 4 RUE JOSEPH LECLAINCHE 92230 VILLE_EXEMPLE
  - **Banque** : BANQUE_EXEMPLE 
  - **Adresse Banque** : XX-XX AVENUE EXEMPLE 94XXX VILLE_EXEMPLE CEDEX  
  - **Code banque** : XXXXX
  - **Code guichet** : XXXXX
  - **N° de compte** : XXXXXXXXXXX
  - **Domiciliation** : Banque_Exemple VILLE_EXEMPLE
  - **Clé RIB** : XX
  - **IBAN** : XXXX XXXX XXXX XXXX XXXX XXXX 5XX
  - **Code BIC** : XXXXXXXXXXXX

Informations supplémentaires :
- **Représentation légale** :
  - Pour les contrats, actes et documents juridiques, c'est Monsieur DIRIGEANT EXEMPLE en qualité de dirigeant, PDG de l'entreprise ENTREPRISE_EXEMPLE qui signe et qui s'engage pour le compte de l'entreprise ENTREPRISE_EXEMPLE STORES ET FERMETURES.
  - Monsieur DIRIGEANT EXEMPLE est le représentant légal de l'entreprise ENTREPRISE_EXEMPLE XXXX ET XXXXX.
- **Offre** :
  - Monsieur DIRIGEANT EXEMPLE engage la société ENTREPRISE_EXEMPLE XXXX ET XXXX sur la base de son offre
  - Monsieur DIRIGEANT EXEMPLE NE s’engage PAS pour son propre compte mais pour le compte de ENTREPRISE_EXEMPLE STORES ET FERMETURES
- **Sous-traitance et groupement** :
  - L'entreprise ne fait pas de la sous-traitance et ne travaille pas avec des cotraitants.
  - Elle ne candidate pas avec un groupement d'entreprises mais comme une entreprise unique (candidat individuel).
- **Avance** :
  - L'entreprise ne renonce pas au bénéfice de l'avance s'il existe. L'entreprise accepte de percevoir l'avance si elle est prévue.
"""
    if Lots != None:
        prompt+=f"""- **Lot(s) d'interêt** :
  - L'entreprise candidate pour le(s) lot(s): {Lots} de l'appel d'offre
"""

    prompt+=f"""- **Date et lieu de signature du formulaire** :
  - {date_actuelle} à VILLE_EXEMPLE


Instructions pour remplir le formulaire :
- Les {{idX}} avant chaque run du document sert à identifier les runs du document
- Les checkbox sont indiqués par les caractères ☒ ou ☐
- Utilise uniquement les informations fournies ci-dessus.
- Laisse vides les champs qui ne concernent pas l’entreprise ou pour lesquelles les informations ne sont pas claires.
- Ne laisse pas vide les champs pour lesquelles tu connais quoi remplir
- Plusieurs champs à remplir sont identifiés par la présence de pointillés (par exemple, "……………………", "………") mais pas seulement. Remplis ces champs avec les informations appropriées fournies.
- Avant de remplir une partie du formulaire, vérifie le titre de cette partie. Si le titre indique une section non applicable, ne remplis pas cette section.
- Ne soit pas contradictoire dans les réponses.
- Fais attention il y a parfois des runs spécifiques après le champ pour y mettre le nouveau contenu 

**Format de la réponse** :
- Retourne uniquement un objet JSON.
- Chaque clé doit être l’identifiant (`idX`) du run du document à modifier.
- Chaque valeur doit être le nouveau contenu exact du run correspondant à l’identifiant (`idX`).
- N'invente pas des nouveaux id, utilise seulement les ids existant entre accolades {{idX}} devant les runs du document
- Ne renvoie pas des valeurs vides
- N'écrase pas le texte de certains champ du formulaire
- Utilise les caractères ☒ ou ☐ pour les cases à cocher et n'enlève pas le texte à coté des cases à cocher



**Exemple de réponse attendue** :
```json
{{
  "id2334": "DIRIGEANT_EXEMPLE",
  "id2390": "ALEXANDRE",
  "id2537": "Qualité : Président Directeur Général",
  "id3563": "☒",
  "id3829": "☒ engage la société ENTREPRISE_EXEMPLE STORES ET FERMETURES",
  "id4116": "Téléphone : XX XX XX XX XX",
  ...
}}
    """
    response = "{}"
    try:
        # Appel à l'API OpenAI
        response = chat_model.invoke(prompt)
    except Exception as e:
        print("Erreur lors de requete OpenAI pour remplir AE : ",response)
        print("Prompt initial : ", prompt)
        return None
    
    # Extraire uniquement le JSON de la réponse
    try:
        # Vérifier si la réponse est déjà une chaîne de caractères
        if hasattr(response, 'content'):
            response_content = response.content
        else:
            response_content = str(response)
        
        # Chercher le début et la fin du bloc JSON
        json_start = response_content.find('{')
        json_end = response_content.rfind('}') + 1
        json_str = response_content[json_start:json_end]
        
        placeholders = json.loads(json_str)
        print("Placeholders identifiés:")
        print(placeholders)
    except json.JSONDecodeError as e:
        print("Erreur de décodage JSON:", e)
        print("Réponse brute du modèle:", response)
        placeholders = None
    
    return placeholders
    #return response

def fill_AE_docx(file_path,json_data,output_docx_path="AE.docx"):
    keys_to_delete = [key for key, value in json_data.items() if value.strip() == ""]  # Find keys with empty values
    for key in keys_to_delete:
        del json_data[key]  # Delete keys with empty values

    # Add a space after each remaining value
    for key in json_data:
        json_data[key] = " "+json_data[key]+" "

    output_dir = os.path.dirname(output_docx_path)
    if output_dir:
        os.makedirs(output_dir, exist_ok=True)

    with zipfile.ZipFile(file_path, 'r') as zip_read:
        # Mémoriser la liste des items + contenu
        items_content = {item.filename: zip_read.read(item.filename)
                         for item in zip_read.infolist()}

    document_xml = items_content['word/document.xml']
    #register_all_namespaces_from_string(document_xml)
    root_modified = modify_xml(document_xml,json_data)
    new_document_xml = etree.tostring(
        root_modified,
        encoding='utf-8',
        xml_declaration=True,
        standalone="yes"
    )

    with zipfile.ZipFile(output_docx_path, 'w') as zip_write:
        for filename, content in items_content.items():
            if filename == 'word/document.xml':
                # Écrire le contenu modifié
                zip_write.writestr(filename, new_document_xml)
            else:
                # Copier l’original
                zip_write.writestr(filename, content)




def AE(AE_filepath,Lots,output_path):
    #convert DOC AE to DOCX 
    if AE_filepath.lower().endswith(".doc"):
        print(f"Le fichier {AE_filepath} est au format .doc. Conversion en .docx...")
        AE_filepath = convertir_doc_en_docx(AE_filepath)
        if(AE_filepath == None):
            return "Erreur de conversion"

    if AE_filepath.lower().endswith(".pdf"):
        print(f"Le fichier {AE_filepath} est au format .pdf. Conversion en .docx...")
        AE_filepath = convertir_pdf_en_docx(AE_filepath)
        if(AE_filepath == None):
            return "erreur de conversion"
    
    if AE_filepath.lower().endswith(".rtf"):
        print(f"Le fichier {AE_filepath} est au format .rtf. Conversion en .docx...")
        AE_filepath = convertir_rtf_en_docx(AE_filepath)
        if(AE_filepath == None):
            return "erreur de conversion"

    # Extraction du texte du document
    document_text = extract_text_from_docx(AE_filepath,with_id=True)

    # Identification des placeholders
    placeholders = identify_placeholders(document_text,Lots)

    if(placeholders == None):
        return "Erreur de chatGPT"
    #print(document_text)

    if(placeholders is not None):
        if output_path.lower().endswith(".doc"):
            output_path = output_path.replace(".doc", ".docx")
        if output_path.lower().endswith(".pdf"):
            output_path = output_path.replace(".pdf", ".docx")
        if output_path.lower().endswith(".rtf"):
            output_path = output_path.replace(".rtf", ".docx")
        fill_AE_docx(AE_filepath,placeholders,output_path)

    return ""
    
