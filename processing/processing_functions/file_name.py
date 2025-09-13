from langchain_openai import ChatOpenAI

def give_name(response_dc):
    """Identifie les placeholders et les champs à remplir avec o1-preview"""
    chat_model = ChatOpenAI(model="gpt-4o-mini")#o1-preview
    
    prompt = f"""Je veux un nom de fichier de la forme:
    [DATE_DE_REMISE_OFFRE: MOIS-JOUR-ANNEE] – [NOM_DU_CLIENT] – [LIEU] – [CONTEXTE].
    Exemple: 02-03-2025-I3F-PORT_MARLY-REHA_128_LGT
    Explication de l'exemple: Le 3 février le candidat doit rendre un dossier pour I3F, il s’agit d’une réhabilitation de 128 Logement à port Marly.

    Voici les données:
    - Date limite de candidature: {response_dc.get("date_limite_candidature","")}
    - Identification acheteur: {response_dc.get("identification_acheteur","")}
    - Objet consultation: {response_dc.get("objet_consultation","")}

    Propose-moi un unique nom de fichier SANS espaces superflus, 
    par exemple: "01-31-2025-REHA-xxxx-yyyy".
    Ne renvoie que le nom de fichier sans texte explicatif
    """
    response = "{}"
    try:
        # Appel à l'API OpenAI
        response = chat_model.invoke(prompt)
    except Exception as e:
        print("Erreur lors de requete OpenAI pour remplir AE : ",response)
        print("Prompt initial : ", prompt)
        return None
    
    if hasattr(response, 'content'):
        response_content = response.content
    else:
        response_content = str(response)
    
    print("Nom du zip créé:")
    print(response_content)
    
    return response_content
