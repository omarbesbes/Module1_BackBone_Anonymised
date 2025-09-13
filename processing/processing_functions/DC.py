from docx import Document
from lxml import etree
import os
import re
from lxml import etree
from .convertir import convertir_doc_en_docx

#Fonction pour modifier les sections du document Word
def modify_section_paragraphs(doc, section_title, new_paragraphs):

    # Namespace pour les documents Word
    nsmap = {'w': 'http://schemas.openxmlformats.org/wordprocessingml/2006/main'}

    # XML sous-jacent
    document_element = doc._element
    body = document_element.find("w:body", namespaces=nsmap)

    found_section_table = False
    paragraphs_to_remove = []
    next_section_table = None

    # Parcourir les éléments du document
    for child in body:
        tag = etree.QName(child.tag).localname

        if tag == "tbl":  # Détection d'une table
            for table in doc.tables:
                if table._element == child:
                    # Vérifier si cette table contient le titre recherché
                    if not found_section_table:
                        for row in table.rows:
                            for cell in row.cells:
                                if section_title.strip() in cell.text.strip():
                                    found_section_table = True
                                    break
                            if found_section_table:
                                break
                        if found_section_table:
                            continue

                    # Détection de la table suivante (nouveau titre)
                    if found_section_table:
                        for row in table.rows:
                            for cell in row.cells:
                                if "A -" in cell.text or "B -" in cell.text or "C -" in cell.text:
                                    next_section_table = child  # Nouvelle section détectée
                                    break
                            if next_section_table:
                                break
                        if next_section_table:
                            break

        elif tag == "p" and found_section_table and not next_section_table:
            # Collecter les paragraphes entre les deux tables
            for paragraph in doc.paragraphs:
                if paragraph._element == child:
                    paragraphs_to_remove.append(paragraph)
                    break
    
    # Supprimer uniquement les paragraphes collectés
    if paragraphs_to_remove:
        last_paragraph = paragraphs_to_remove[-1]._element
        parent = last_paragraph.getparent()
        index = parent.index(last_paragraph)
        index-=len(paragraphs_to_remove)
    for paragraph in paragraphs_to_remove:
        p_element = paragraph._element
        p_element.getparent().remove(p_element)
    
    # Insérer les nouveaux paragraphes à la fin de l'emplacement des paragraphes supprimés

    for new_paragraph in reversed(new_paragraphs):  # Reverser pour conserver l'ordre
        new_paragraph_element = etree.Element("{http://schemas.openxmlformats.org/wordprocessingml/2006/main}p")
        text_element = etree.SubElement(new_paragraph_element, "{http://schemas.openxmlformats.org/wordprocessingml/2006/main}r")
        t_element = etree.SubElement(text_element, "{http://schemas.openxmlformats.org/wordprocessingml/2006/main}t")
        t_element.text = new_paragraph
        parent.insert(index + 1, new_paragraph_element)


#Fonction pour modifier la section C
def update_section_c(doc, 
                     chosen_option_index=2, 
                     text_a_inserer="lot n°7 SERRURERIE",
                     text_a_remplacer="………"):
    """
    Modifie la section C :
      - chosen_option_index : 0, 1 ou 2 (selon la 1ère, 2ème ou 3ème option)
      - text_a_inserer : texte à insérer pour l'option 3 (ex: "lot n°7 SERRURERIE")
    """

    #doc = Document(doc_path)
    
    # Pour simplifier, on va mettre en liste le "début" attendu dans paragraph.text
    # correspondant à chaque option. Adaptez selon votre doc
    options_texts = [
        "pour le marché public (en cas de non allotissement)",
        "pour tous les lots de la procédure de passation du marché public",
        "pour le lot n°"  # On fera un .startswith() ou un in
    ]
    
    # Parcours de tous les paragraphes
    for paragraph in doc.paragraphs:
        par_text = paragraph.text.strip().lower()

        # On check si le paragraphe correspond à l'option 1, 2 ou 3
        matched_option = None
        for idx, ref_text in enumerate(options_texts):
            # Petit test (à affiner selon votre doc)
            if ref_text in par_text:  
                matched_option = idx
                break
        
        if matched_option is not None:
            # On a trouvé un paragraphe correspondant à l'une des 3 options
            # => Appliquer ou non le strike selon si c'est choisi
            is_chosen = (matched_option == chosen_option_index)
            
            #Gérer l'effet Barré
            for run in paragraph.runs:
                run.font.strike = (not is_chosen)  # strike si NON choisi

            #Gérer la (dé)cochage du FORMCHECKBOX en manipulant le XML sous-jacent
            #On cherche la run qui contient <w:fldChar> + <w:checkBox> ... 
            for run in paragraph.runs:
                # On récupère l'élément XML de la run
                run_element = run._element
                # Cherchons s'il y a un <w:checkBox> dans cette run
                nsmap = {'w': 'http://schemas.openxmlformats.org/wordprocessingml/2006/main'}
                checkBox_elem = run_element.find('.//w:checkBox', namespaces=nsmap)
                if checkBox_elem is not None:
                    # On a trouvé un checkBox => on va soit le cocher, soit le décocher
                    checked_elem = checkBox_elem.find('.//w:checked', namespaces=nsmap)
                    if (is_chosen):
                        # Cocher => si w:checked n'existe pas, on le crée, sinon on le modifie
                        if checked_elem is None:
                            checked_elem = etree.SubElement(
                                checkBox_elem,
                                '{http://schemas.openxmlformats.org/wordprocessingml/2006/main}checked'
                            )
                        checked_elem.set('{http://schemas.openxmlformats.org/wordprocessingml/2006/main}val', '1')
                    else:
                        # Décocher => on supprime l'élément <w:checked> s’il existe
                        if checked_elem is None:
                            checked_elem = etree.SubElement(
                                checkBox_elem,
                                '{http://schemas.openxmlformats.org/wordprocessingml/2006/main}checked'
                            )
                        checked_elem.set('{http://schemas.openxmlformats.org/wordprocessingml/2006/main}val', '0')
                            
            #Gérer le texte de la 3ème option si c'est celle qu'on choisit
            if matched_option == 2 and is_chosen:
                done = False
                for idx, run in enumerate(paragraph.runs):
                    run.font.strike = False
                    
                    #si c'est l'option choisie et qu'il y a un text_a_remplacer dedans, on remplace
                    if not done and text_a_inserer and text_a_remplacer in run.text:
                        run.text = run.text.replace(text_a_remplacer, text_a_inserer)
                        done = True
            

#Fonction pour remplir le formulaire DC1
def fill_DC1(doc_path,response_clean,Lots,output_path=""):
    
    """
    #Reponse de test
    response_clean = {
        "identification_acheteur": "Communauté d'Agglomération Coulommiers Pays de Brie en groupement de commandes avec la Commune de Coulommiers, 13 rue du Général de Gaulle, 77120 COULOMMIERS",
        "objet_consultation": "CONTRUCTION D’UN COMPLEXE MULTISPORTS Quartier des Templiers à COULOMMIERS (77)",
        "objet_candidature": {
            "option_choisie": 3,
            "lots": [" lot 08 Serrurerie"," lot 09 Fermetures"]
        }
    }
    """
    if(response_clean is None):
        print("Erreur lors de l'extraction des données")
        return
    
    if doc_path.lower().endswith(".doc"):
        print(f"Le fichier {doc_path} est au format .doc. Conversion en .docx...")
        doc_path = convertir_doc_en_docx(doc_path)
        if(doc_path == None):
            return

    doc = Document(doc_path)

    # Modifier les paragraphes de la section A et B avec les réponses extraites

    section_A = ["\n"]
    section_A+=response_clean["identification_acheteur"].split(',') 
    section_A += ["\n"]

    sectionA_title = "A - Identification de l’acheteur"
    modify_section_paragraphs(doc, sectionA_title, section_A)

    section_B = ["\n"]
    section_B+=response_clean["objet_consultation"].split(',') 
    section_B += ["\n"]

    sectionB_title = "B - Objet de la consultation"

    modify_section_paragraphs(doc, sectionB_title, section_B)

    #Modifier la section C avec les réponses extraites
    if(response_clean["objet_candidature"]["option_choisie"]!=3):
        update_section_c(
            doc, 
            chosen_option_index=response_clean["objet_candidature"]["option_choisie"], 
        )
    else:
        if(isinstance(Lots, list)):
            if(len(Lots)==1):
                text_a_inserer = re.sub(r"^\s*lot\s+", "", Lots[0].strip(), flags=re.IGNORECASE)
                text_a_inserer = re.sub(r"^\s*n°\s*", "", text_a_inserer.strip(), flags=re.IGNORECASE)
                update_section_c(
                    doc, 
                    chosen_option_index=2, 
                    text_a_inserer=text_a_inserer,
                    text_a_remplacer="………"
                )
            else:
                text_a_inserer = ", ".join(lot.strip() for lot in Lots)
                update_section_c(
                    doc, 
                    chosen_option_index=2, 
                    text_a_inserer=text_a_inserer,
                    text_a_remplacer="lots n°……………"
                )
        else:
            text_a_inserer = re.sub(r"^\s*lot\s+", "", str(Lots.strip()), flags=re.IGNORECASE)
            text_a_inserer = re.sub(r"^\s*n°\s*", "", text_a_inserer.strip(), flags=re.IGNORECASE)
            update_section_c(
                doc, 
                chosen_option_index=2, 
                text_a_inserer=text_a_inserer,
                text_a_remplacer="………"
            )

    # Sauvegarder le document modifié
    if(output_path==""):
        new_doc_path = doc_path.replace(".docx", "_modified.docx")
    else:
        new_doc_path = output_path

    os.makedirs(os.path.dirname(new_doc_path), exist_ok=True)   
    doc.save(new_doc_path)
    print(f"DC1 modifié et sauvegardé dans : {new_doc_path}") 

    return response_clean       

def lire_3_dernier_CA(file_path="./chiffres_d_affaires.txt"):
    """
    Lit les données d'un fichier texte et les retourne sous forme de liste.
    """
    with open(file_path, "r", encoding="utf-8") as f:
        lines = f.readlines()
    # Retourne une liste sous forme [(exercice, chiffre_d_affaire), ...]
    return sorted([tuple(line.strip().split(", ")) for line in lines])[-3:]

def fill_CA(doc, CAs):
    """
    Remplit les chiffres d'affaires dans le document DC2.
    """
    table_found = None
    for table in doc.tables:
        for row in table.rows:
            for cell in row.cells:
                if(len(cell.paragraphs)>0 and "chiffre d’affaires global" in cell.paragraphs[0].text.lower()):
                    table_found = table

    if table_found is not None:
        for idx, CA in enumerate(CAs):
            table_found.rows[0].cells[idx+1].paragraphs[0].text = CA[0]
            table_found.rows[1].cells[idx+1].paragraphs[0].text = CA[1]         
    

def fill_DC2(doc_path,response_clean,Lots,output_path=""):

    """
    #Reponse de test
    response_clean = {
        "identification_acheteur": "Communauté d'Agglomération Coulommiers Pays de Brie en groupement de commandes avec la Commune de Coulommiers, 13 rue du Général de Gaulle, 77120 COULOMMIERS",
        "objet_consultation": "CONTRUCTION D’UN COMPLEXE MULTISPORTS Quartier des Templiers à COULOMMIERS (77)",
        "objet_candidature": {
            "option_choisie": 3,
            "lots": [" lot 08 Serrurerie"," lot 09 Fermetures"]
        }
    }
    """
    if(response_clean is None):
        print("Erreur lors de l'extraction des données")
        return
    
    if doc_path.lower().endswith(".doc"):
        print(f"Le fichier {doc_path} est au format .doc. Conversion en .docx...")
        doc_path = convertir_doc_en_docx(doc_path)
        if(doc_path == None):
            return

    doc = Document(doc_path)

    # Modifier les paragraphes de la section A et B avec les réponses extraites

    section_A = ["\n"]
    section_A+=response_clean["identification_acheteur"].split(',') 
    section_A += ["\n"]

    sectionA_title = "A - Identification de l’acheteur"
    modify_section_paragraphs(doc, sectionA_title, section_A)

    section_B = ["\n"]
    section_B+=response_clean["objet_consultation"].split(',') 
    section_B += ["\n"]

    sectionB_title = "B - Objet de la consultation"

    modify_section_paragraphs(doc, sectionB_title, section_B)

    CAs = lire_3_dernier_CA()
    # Remplir les chiffres d'affaires
    fill_CA(doc, CAs)
                

    # Sauvegarder le document modifié
    if(output_path==""):
        new_doc_path = doc_path.replace(".docx", "_modified.docx")
    else:
        new_doc_path = output_path

    os.makedirs(os.path.dirname(new_doc_path), exist_ok=True)
    doc.save(new_doc_path)
    print(f"DC2 modifié et sauvegardé dans : {new_doc_path}")

