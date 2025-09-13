import json
import tiktoken
from langchain_openai import ChatOpenAI
from langchain_core.prompts import ChatPromptTemplate
from langchain.chains import LLMChain
import re

from .file_loading import *

# <h4>Fiche Recapitulatif de l'appel d'offre</h4>

def clean_and_parse_json(response_content):
    json_match = re.search(r'```json\n(.*?)\n```', response_content, re.DOTALL)
    if not json_match:
        raise ValueError("No JSON code block found")
    
    json_str = json_match.group(1)
    json_str = json_str.replace('\xa0', ' ').replace('\t', ' ')
    json_str = ''.join(c for c in json_str if ord(c) >= 32 or c in '\n\r')
    json_str = json_str.encode('utf-8').decode('utf-8-sig')
    
    return json.loads(json_str)

def is_file_relevant(file_path: str) -> bool:
    """
    Renvoie False si le fichier est considéré comme non pertinent en fonction de mots-clés dans son chemin.
    """
    # Convertir le path en minuscule pour une comparaison insensible à la casse
    path_lower = file_path.lower()
    # Liste des mots-clés à filtrer
    unwanted_keywords = ["coupe","graphique","chassis","plan","pc","permis","architect","elec","struct","façade","construct","graph","techn","carrelage","faience","trace"]
    for keyword in unwanted_keywords:
        if keyword in path_lower:
            return False
    return True

def refine_fiche(fiche_dict: str, doc_text: str, llm) -> str:
    fiche_json_str = json.dumps(fiche_dict, ensure_ascii=False, indent=2)
    
    prompt = f"""Tu es un assistant BTP (bâtiment et travaux publics). 
Tu travailles chez l'entreprise ENTREPRISE_EXEMPLE STORE ET FERMETURES qui candidate pour un appel d'offre. 
Ta mission est de lire des documents d'appel d'offre et de remplir une fiche résumé sur l'appel d'offre.
Le template de la fiche est déjà prêt et partiellement remplie.

Voici le document d'appel d'offre que tu dois lire :
---
{doc_text}
--- 

Tu disposes d'un JSON (partiellement rempli) qui est la fiche résumé d'appel d'offre à compléter :
---
{fiche_json_str}
---

Complète ou enrichis les champs du JSON UNIQUEMENT à partir d'informations exactes extraites du document. 
Ne modifie pas les informations déjà présentes si elles ne sont pas contradictoires.
Si une section est manquante dans le document, laisse le champ tel quel (ne pas supprimer la clé et ne pas altérer la valeur).
Ne génère pas d'informations fictives et n’écrase jamais des informations déjà remplies.

Réponds exclusivement avec le JSON final mis à jour (sans aucun texte explicatif).
Assure-toi que le JSON est bien formé et valide."""
    response = "{}"
    try:
        # Appel à l'API OpenAI
        response = llm.invoke(prompt)
    except Exception as e:
        print("Erreur lors de requete OpenAI pour remplir refiner la fiche : ",response)
        print("Prompt initial : ", prompt)
        return fiche_dict
    try:
        response_content = response.content if hasattr(response, 'content') else str(response)

        response_clean = clean_and_parse_json(response_content)
        
        return response_clean
    except Exception as e:
        print("Erreur : ", e)
        print("reponse brute: ", response)
        return fiche_dict  # si problème on renvoie la fiche inchangée
    
def refine_fiche_first(fiche_json_str: str, doc_text: str, llm) -> str:
    #avec o1-mini
    prompt = f"""Tu es un assistant BTP (bâtiment et travaux publics). 
Tu travailles chez l'entreprise ENTREPRISE_EXEMPLE STORE ET FERMETURES qui candidate pour un appel d'offre. 
Ta mission est de lire des documents d'appel d'offre et de remplir une fiche résumé sur l'appel d'offre.
Le template de la fiche est déjà prêt.

Voici le document d'appel d'offre que tu dois lire :
---
{doc_text}
--- 

Tu disposes d'un JSON (partiellement rempli) qui est la fiche résumé d'appel d'offre à compléter :
---
{fiche_json_str}
---

Complète ou enrichis les champs du JSON UNIQUEMENT à partir d'informations exactes extraites du document. 
Si une section est manquante dans le document, laisse le champ tel quel (ne pas supprimer la clé et ne pas altérer la valeur).
Ne génère pas d'informations fictives et n’écrase jamais des informations déjà remplies.

Réponds exclusivement avec le JSON final mis à jour (sans aucun texte explicatif).
Assure-toi que le JSON est bien formé et valide."""
    response = "{}"
    try:
        # Appel à l'API OpenAI
        response = llm.invoke(prompt)
    except Exception as e:
        print("Erreur lors de requete OpenAI pour refine_fiche_first : ",response)
        print("Prompt initial : ", prompt)
        return updated_fiche
    
    try:
        response_content = response.content if hasattr(response, 'content') else str(response)

        updated_fiche = clean_and_parse_json(response_content)

    except json.JSONDecodeError as e:
        print("Erreur de parsing JSON :", e)
        print("reponse brute: ", response)
        updated_fiche = json.loads(fiche_json_str)
    return updated_fiche


def decide_relevance(fiche_json_str: str, excerpt: str, llm) -> bool:
    prompt = ChatPromptTemplate.from_messages([
        ("system", """Tu es un assistant BTP (bâtiment et travaux publics). 
Tu travailles chez l'entreprise ENTREPRISE_EXEMPLE STORE ET FERMETURES qui candidate pour un appel d'offre. 
L'entreprise veut créer une fiche résumé à propos de l'appel d'offre.
Le template de la fiche est déjà prêt et elle est partiellement remplie.

Tu vas lire un extrait d'un document du dossier d'appel d'offre.
Ce document peut être un document pertinent pour le remplissage de la fiche résumé comme il peut ne pas l'être.
Ta tâche est de dire, à partir de l'extrait fourni, si le document parait pertient pour enrichir la fiche résumé ou parait non pertinent 
**Exemple de documents non pertinents: ** 
    -Document concernant un lot qui n'est pas un lot d'interet.
    -Pièce Graphique
    -Rapport technique ou plan
    -Acte d'engagement
"""),
        ("user", """Voici la Fiche JSON existante :
---
{fiche_json_str}
---

Voici l'extrait du document pour évaluer la pertinence du document pour la fiche résumé:
---
{excerpt}
---

Réponds uniquement par "OUI" si c'est pertinent pour la fiche résumé ou "NON" si ce n'est pas pertinent pour la fiche résumé.
""")
    ])
    chain = LLMChain(llm=llm, prompt=prompt)
    try:
        output = chain.invoke({"fiche_json_str": fiche_json_str, "excerpt": excerpt})
        return "oui" in output["text"].strip().lower()
    except Exception as e:
        print(f"Erreur lors de l'évaluation de la pertinence : {e}")
        return False


def creer_fiche(dossier_appel_offre,rc_paths,Lots=[],output_path="fiche_resume.txt",sef_presentation_path="SEF_competences.txt",llm1=None,llm4=None,llm4_mini=None):
    llm1 = ChatOpenAI(model="o1-mini") #o1-mini
    llm4 = ChatOpenAI(model="gpt-4o", temperature=0.0)
    llm4_mini = ChatOpenAI(model="gpt-4o-mini", temperature=0.0)

    # Étape 1 : Pré-remplissage
    rc_text = ""
    for rc_path in rc_paths:
        rc_text += load_full_text(rc_path)
    #sef_text = load_full_text(sef_presentation_path)

    # Fiche initiale
    fiche = {
        "Identification_acheteur": {
            "Nom_avec_details": "",
            "Adresse_complete": "",
            "Coordonnees": "",
            "Statut_juridique": ""
        },
        "Objet_de_la_consultation": {
            "Intitule_precis_du_marche": "",
            "Description_generale": "",
            "Contexte": ""
        },
        "Type_de_procedure_et_de_marche": {
            "Procedure": "",
            "Forme_du_marche": "",
            "Liste_lots_interet": []
        },
        "Visite_de_site": {
            "Caractere": "",
            "Date_heure": "",
            "Lieu_rdv": "",
            "Personne_a_contacter": ""
        },
        "Principaux_interlocuteurs": {
            "Maitre_oeuvre_et_coordonnees": "",
            "Controleur_technique_et_coordonnees": "",
            "Coordinateur_SPS_et_coordonnees": "",
            "Autres_intervenants_et_coordonnees": ""
        },
        "Calendrier_previsionnel": {
            "Date_lancement_consultation": "",
            "Date_limite_remise_offres": "",
            "Duree_globale_chantier": "",
            "Jalons_principaux": ""
        },
        "Criteres_attribution_ponderation": {
            "Criteres": "",
            "Ponderations": "",
            "Mentions_particulieres": ""
        },
        "Modalites_contenu_offres": {
            "Format": "",
            "Plateforme_de_depot": "",
            "Pieces_obligatoires": "",
            "Variante_sous_traitance": ""
        },
        "Dispositions_particulieres": {
            "Clauses_insertion_sociale": "",
            "Exigences_environnementales": "",
            "Assurances_garanties": "",
            "Obligations_SPS": "",
            "Autres": ""
        },
        "Observations_points_critiques": {
            "Contraintes_specifiques": "",
            "Vigilances_techniques": "",
            "Penalites": "",
            "Autres_risques": ""
        },
        "Conclusion_synthese_finale": {
            "Rappel_date_limite_offres": "",
            "Resume_budget": "",
            "Points_cles": ""
        }
    }
    fiche["Type_de_procedure_et_de_marche"]["Liste_lots_interet"]=Lots
    
    # Met à jour la fiche initiale avec RC et ENTREPRISE_EXEMPLE
    squelette_json_str = json.dumps(fiche, ensure_ascii=False, indent=2)
    fiche = refine_fiche_first(squelette_json_str, "Voici le document réglement de consultation d'un appel d'offre: \n\n***\n\n"+ rc_text + 
                         "\n\n***\n\n ", llm1)
    fiche["Type_de_procedure_et_de_marche"]["Liste_lots_interet"]=Lots

    all_files = load_all_files(dossier_appel_offre)
    total = len(all_files)
    encoding = tiktoken.encoding_for_model("gpt-4o")
    # Étape 2 : Parcourir les fichiers
    for i,file_path in enumerate(all_files):
        if((i%20) == 0):
            with open(output_path, "w", encoding="utf-8") as f:
                f.write(json.dumps(fiche, ensure_ascii=False, indent=2))

        if not is_file_relevant(file_path) or (file_path in rc_paths):
            continue


        excerpt = load_doc_excerpt(file_path)
        if len(excerpt)>0 and decide_relevance(fiche, excerpt, llm4_mini):
            full_text = load_full_text(file_path)
            if len(full_text)==0:
                continue
            tokens = encoding.encode(full_text) 
            if len(tokens) > 26000:
                continue
            #print(full_text)
            fiche = refine_fiche(fiche, full_text, llm4)
            fiche["Type_de_procedure_et_de_marche"]["Liste_lots_interet"]=Lots
            # On réaffiche la fiche via placeholder_fiche



    # Étape 3 : Export final
    with open(output_path, "w", encoding="utf-8") as f:
        f.write(json.dumps(fiche, ensure_ascii=False, indent=2))

    return fiche
