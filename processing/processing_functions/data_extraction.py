import json
import os
import tiktoken
import re

from langchain_openai import ChatOpenAI
from langchain_community.document_loaders import TextLoader
from langchain.document_loaders import  TextLoader
from .convertir import convertir_doc_en_docx,convertir_rtf_en_docx

from .file_loading import load_full_pdf_with_pdfplumber
from .xml_functions import extract_text_from_docx

def clean_and_parse_json(response_content):
  json_match = re.search(r'```json\n(.*?)\n```', response_content, re.DOTALL)
  if not json_match:
      raise ValueError("No JSON code block found")
  
  json_str = json_match.group(1)
  json_str = json_str.replace('\xa0', ' ').replace('\t', ' ')
  json_str = ''.join(c for c in json_str if ord(c) >= 32 or c in '\n\r')
  json_str = json_str.encode('utf-8').decode('utf-8-sig')
  
  return json.loads(json_str)

def add_text(rc_text,new_text):
  encoding = tiktoken.encoding_for_model("gpt-4o")
  tokens = encoding.encode(new_text) 
  tokens_rc_text = encoding.encode(rc_text)
  updated_rc_text = rc_text
  
  # Comparer la longueur totale des tokens avec 27000
  if (len(tokens) + len(tokens_rc_text) < 27000):
      updated_rc_text += new_text
  return updated_rc_text
   

# Fonction pour extraire les données d'un document "Règlement de consultation" (RC) et d'un document décrivant l'entreprise ENTREPRISE_EXEMPLE
def extract_data_from_RC(rc_paths):
  rc_text = ""

  for rc_path in rc_paths:
    
    rc_path_lower = rc_path.lower()
    print(rc_path_lower)

    if rc_path_lower.endswith(".pdf"):
      rc_text = add_text(rc_text,load_full_pdf_with_pdfplumber(rc_path)+"\n\n")
    elif rc_path_lower.endswith(".txt"):
      loader = TextLoader(rc_path)
      rc_text = add_text(rc_text,loader.load()[0].page_content+"\n\n")
    elif rc_path_lower.endswith(".docx") or rc_path_lower.endswith(".doc"):
      if rc_path_lower.endswith(".doc"):
        print(f"Le fichier {rc_path} est au format .doc. Conversion en .docx...")
        rc_path = convertir_doc_en_docx(rc_path)
        if(rc_path == None):
            continue
      rc_text = add_text(rc_text,extract_text_from_docx(rc_path,with_id=False)+"\n\n")
    elif rc_path_lower.endswith(".rtf"):
      rc_path = convertir_rtf_en_docx(rc_path)
      if(rc_path == None):
          continue
      rc_text = add_text(rc_text,extract_text_from_docx(rc_path,with_id=False)+"\n\n")
    else:
      continue

  chat_model = ChatOpenAI(model="o1-mini")#"o1-mini"#very important part
  prompt = f"""
  Voici le contenu du document "Règlement de consultation" d'appel d'offre à laquelle l'entreprise ENTREPRISE_EXEMPLE STORES ET FERMETURES candidate:
  ---
  {rc_text}
  ---
  """
  prompt+="""

  Tu es un assistant chargé d'extraire des informations précises depuis un document de type "Règlement de consultation".
  L'entreprise qui candidate est ENTREPRISE_EXEMPLE STORE ET FERMETURES dont l'activité principale est: SERRURERIE, Travaux de menuiserie métallique, stores, fermetures, serrureries industrielles, vente de matériels de quincaillerie de serrurerie et divers.
  En ce qui concerne la menuiserie ENTREPRISE_EXEMPLE STORE ET FERMETURES ne fait que de la menuiserie métallique et non pas du bois ni du pvc ou plastique.


  Les informations à extraire du document sont:

  1) Identification complète de l’acheteur (type de l'entreprise si disponible, avec l'adresse postale complète si disponible).

  2) L'objet de la consultation

  3) Liste de tous les lots de l'appel d'offres si le marché est alloti: 
    -Exemple de format attendu : ["Lot 1-MACROLOT A-12 Charpente", "Lot 1-MACROLOT A-13 Couverture", ..., "Lot 8-11 Etanchéité - Végétalisations", ...] ou bien liste vide si marché non alloti

  4) L'objet de la candidature. 
    Il y a trois options possibles:
      - Option 1: "pour le marché public (en cas de non allotissement)"
      - Option 2: "pour tous les lots de la procédure de passation du marché public"
      - Option 3: "pour le lot n°……… ou les lots n°……………  de la procédure de passation du marché public (en cas d'allotissement)"
    En lisant le Règlement de consultation, détermine laquelle de ces 3 options s'applique.
    - Si c'est l'option 3, si il est indiqué dans le "Règlement de consultation" qu'un ou plusieurs lot(s) sont les objet(s) de la consultation (p. ex. lot n°8 serrurerie), 
      indiquer seulement ce(s) lot(s) sous forme de liste. 
    - Sinon indiquer le(s) numéro(s) de lot(s) correspondant(s) aux compétences/domaine d'expertise de l'entreprise ENTREPRISE_EXEMPLE sous forme de liste.

  **Exemple de réponse attendue** :
  {
    "identification_acheteur": "Communauté d'Agglomération Coulommiers Pays de Brie en groupement de commandes avec la Commune de Coulommiers, 13 rue du Général de Gaulle, 77120 COULOMMIERS",
    "objet_consultation": "CONTRUCTION D’UN COMPLEXE MULTISPORTS Quartier des Templiers à COULOMMIERS (77)",
    "liste_tous_les_lots": ["Lot 1-MACROLOT A-12 Charpente", "Lot 1-MACROLOT A-13 Couverture", "Lot 8-11 Etanchéité - Végétalisations"],
    "objet_candidature": {
      "option_choisie": 3,
      "lots": ["Lot 07 Serrurerie","Lot 1-MACROLOT A-12 Fermetures"]
    }
  }
    
  Les informations doivent être extraites dans ce format JSON, sans ajouter ou modifier les clés. Le dictionnaire de sortie ne doit contenir que les clés suivantes :
  - "identification_acheteur"
  - "objet_consultation"
  - "liste_tous_les_lots"
  - "objet_candidature", qui ne contient que les clés "option_choisie" et "lots".

  Réponds uniquement en JSON (pas de texte explicatif).
  Note: si un lot est dans un macrolot alors indique celà    
  """
  response = "{}"
  try:
      # Appel à l'API OpenAI
      response = chat_model.invoke(prompt)
  except Exception as e:
      print("Erreur lors de requete OpenAI pour remplir AE : ",response)
      print("Prompt initial : ", prompt)
      return rc_text,{}
  # Appeler l'API ChatGPT-4o via langchain_openai
  try:
      # Vérifier si la réponse est déjà une chaîne de caractères
      response_content = response.content if hasattr(response, 'content') else str(response)

      response_clean = clean_and_parse_json(response_content)
      return rc_text,response_clean
  except json.JSONDecodeError as e:
      print("Erreur de décodage JSON:", e)
      print("Réponse brute du modèle:", response)
      return rc_text,{}
  

def extract_additional_data_from_RC(rc_text,Lots):
  chat_model = ChatOpenAI(model="o1-mini")#"o1-mini"#very important part
  prompt = f"""Voici le contenu du document "Règlement de consultation" d'appel d'offre à laquelle l'entreprise ENTREPRISE_EXEMPLE STORES ET FERMETURES candidate:
---

{rc_text}

---

Le marché est alloti et l’entreprise candidate a sélectionné les lots suivants pour cet appel d’offres :
{Lots}

Tu es un assistant chargé d'extraire des informations précises depuis des documents de type "Règlement de consultation". 

  """
  prompt+="""
Ta tâche consiste à extraire précisément les informations suivantes :

1) Informations relatives à la visite de site :
    -Caractère de la visite du site (Exemples de valeurs possibles : Obligatoire, Facultative, Non mentionnée, Sans objet, Conseillée, Obligatoire seulement pour la MACROLOT A, etc.)
    -Personne à contacter pour la visite du site (Nom, adresse email, numéro de téléphone si disponibles)
    -Date et heure de la visite (Préciser si ces informations sont présentes, sinon indiquer “Pas Mentionné”)
    -Lieu de rendez-vous pour la visite (Préciser si ces informations sont présentes, sinon indiquer “Pas Mentionné”)

2) Date limite de la candidature (Deadline): Extraire la date limite de dépôt des candidatures.

**Exemple de réponse attendue**:
{
  "visite_de_site": {
    "caractere": "Obligatoire",
    "cate_heure": "Pas Mentionné",
    "lieu_rdv": "Pas Mentionné",
    "personne_a_contacter": "M. Fabien Duval DST, Email: accueil@crespieres.fr, Tél: 01 30 54 44 12 ou 06 62 43 14 51"
  },
  "date_limite_candidature": "31/01/2025"
}

Les informations doivent être extraites dans ce format JSON, sans ajouter ou modifier les clés. Le dictionnaire de sortie ne doit contenir que les clés suivantes :
  - "visite_de_site", qui ne contient que les clés "caractere", "cate_heure", "lieu_rdv" et "personne_a_contacter".
  - "date_limite_candidature"

Réponds uniquement en format JSON, sans aucun texte explicatif supplémentaire."""

  #response = chat_model.invoke(prompt)
  response = "{}"
  try:
      # Appel à l'API OpenAI
      response = chat_model.invoke(prompt)
  except Exception as e:
      print("Erreur lors de requete OpenAI pour remplir AE : ",response)
      print("Prompt initial : ", prompt)
      return {}
  # Appeler l'API ChatGPT-4o via langchain_openai
  try:
      # Vérifier si la réponse est déjà une chaîne de caractères
      response_content = response.content if hasattr(response, 'content') else str(response)

      response_clean = clean_and_parse_json(response_content)
      return response_clean
  except json.JSONDecodeError as e:
      print("Erreur de décodage JSON:", e)
      print("Réponse brute du modèle:", response)
      return {}

