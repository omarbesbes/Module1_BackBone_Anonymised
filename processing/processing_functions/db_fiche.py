import pymysql
import os
import json

def serialize_fiche(fiche):
    """
    Recursively traverse the fiche dictionary and serialize any list or dict to JSON strings.
    
    :param fiche: The fiche dictionary to serialize.
    :return: A new dictionary with all lists and dicts serialized as JSON strings.
    """
    if isinstance(fiche, dict):
        return {k: serialize_fiche(v) for k, v in fiche.items()}
    elif isinstance(fiche, list):
        return json.dumps(fiche, ensure_ascii=False)
    elif isinstance(fiche, dict):
        return json.dumps(fiche, ensure_ascii=False)
    else:
        return fiche

def create_table_if_not_exists():
    query = """
    CREATE TABLE IF NOT EXISTS appel_offre_fiche (
        id INT AUTO_INCREMENT PRIMARY KEY,

        -- Identification_acheteur
        Nom_avec_details TEXT,
        Adresse_complete TEXT,
        Coordonnees TEXT,
        Statut_juridique TEXT,

        -- Objet_de_la_consultation
        Intitule_precis_du_marche TEXT,
        Description_generale TEXT,
        Contexte TEXT,

        -- Type_de_procedure_et_de_marche
        Procedure_marche TEXT,
        Forme_du_marche TEXT,
        Liste_lots_interet TEXT,

        -- Visite_de_site
        Caractere_visite TEXT,
        Date_heure_visite TEXT,
        Lieu_rdv TEXT,
        Personne_a_contacter TEXT,

        -- Principaux_interlocuteurs
        Maitre_oeuvre_et_coordonnees TEXT,
        Controleur_technique_et_coordonnees TEXT,
        Coordinateur_SPS_et_coordonnees TEXT,
        Autres_intervenants_et_coordonnees TEXT,

        -- Calendrier_previsionnel
        Date_lancement_consultation TEXT,
        Date_limite_remise_offres TEXT,
        Duree_globale_chantier TEXT,
        Jalons_principaux TEXT,

        -- Criteres_attribution_ponderation
        Criteres TEXT,
        Ponderations TEXT,
        Mentions_particulieres TEXT,

        -- Modalites_contenu_offres
        Format_offres TEXT,
        Plateforme_de_depot TEXT,
        Pieces_obligatoires TEXT,
        Variante_sous_traitance TEXT,

        -- Dispositions_particulieres
        Clauses_insertion_sociale TEXT,
        Exigences_environnementales TEXT,
        Assurances_garanties TEXT,
        Obligations_SPS TEXT,
        Autres_dispositions TEXT,

        -- Observations_points_critiques
        Contraintes_specifiques TEXT,
        Vigilances_techniques TEXT,
        Penalites TEXT,
        Autres_risques TEXT,

        -- Conclusion_synthese_finale
        Rappel_date_limite_offres TEXT,
        Resume_budget TEXT,
        Points_cles TEXT
    );
    """

    # Récupérer variables de connexion
    DB_HOST = os.getenv("DB_HOST")
    DB_USER = os.getenv("DB_USER")
    DB_PASSWORD = os.getenv("DB_PASSWORD")
    DB_NAME = os.getenv("DB_NAME")

    connection = pymysql.connect(
        host=DB_HOST,
        user=DB_USER,
        password=DB_PASSWORD,
        database=DB_NAME,
        charset='utf8mb4',
        cursorclass=pymysql.cursors.DictCursor
    )

    try:
        with connection.cursor() as cursor:
            cursor.execute(query)
        connection.commit()
    finally:
        connection.close()

def save_fiche_in_db(fiche: dict):
    """
    Enregistre la fiche dans la table `appel_offre_fiche`.
    Chaque champ du dictionnaire est mappé vers une colonne.
    """
    DB_HOST = os.getenv("DB_HOST")
    DB_USER = os.getenv("DB_USER")
    DB_PASSWORD = os.getenv("DB_PASSWORD")
    DB_NAME = os.getenv("DB_NAME")

    fiche = serialize_fiche(fiche)

    # Extraction des valeurs du dictionnaire (avec des valeurs par défaut si vide)
    # Identif. acheteur
    nom_avec_details = fiche["Identification_acheteur"].get("Nom_avec_details", "")
    adresse_complete = fiche["Identification_acheteur"].get("Adresse_complete", "")
    coordonnees = fiche["Identification_acheteur"].get("Coordonnees", "")
    statut_juridique = fiche["Identification_acheteur"].get("Statut_juridique", "")

    # Objet consultation
    intitule_precis = fiche["Objet_de_la_consultation"].get("Intitule_precis_du_marche", "")
    description_generale = fiche["Objet_de_la_consultation"].get("Description_generale", "")
    contexte = fiche["Objet_de_la_consultation"].get("Contexte", "")

    # Type de procédure
    procedure_marche = fiche["Type_de_procedure_et_de_marche"].get("Procedure", "")
    forme_du_marche = fiche["Type_de_procedure_et_de_marche"].get("Forme_du_marche", "")
    liste_lots_interet = fiche["Type_de_procedure_et_de_marche"].get("Liste_lots_interet", [])
    # On convertit la liste en JSON ou en chaîne
    #liste_lots_interet_str = json.dumps(liste_lots_interet, ensure_ascii=False)

    # Visite de site
    caractere_visite = fiche["Visite_de_site"].get("Caractere", "")
    date_heure_visite = fiche["Visite_de_site"].get("Date_heure", "")
    lieu_rdv = fiche["Visite_de_site"].get("Lieu_rdv", "")
    personne_contact = fiche["Visite_de_site"].get("Personne_a_contacter", "")

    # Interlocuteurs
    moe = fiche["Principaux_interlocuteurs"].get("Maitre_oeuvre_et_coordonnees", "")
    controleur_tech = fiche["Principaux_interlocuteurs"].get("Controleur_technique_et_coordonnees", "")
    coord_sps = fiche["Principaux_interlocuteurs"].get("Coordinateur_SPS_et_coordonnees", "")
    autres_interv = fiche["Principaux_interlocuteurs"].get("Autres_intervenants_et_coordonnees", "")

    # Calendrier
    date_lancement = fiche["Calendrier_previsionnel"].get("Date_lancement_consultation", "")
    date_limite_offres = fiche["Calendrier_previsionnel"].get("Date_limite_remise_offres", "")
    duree_chantier = fiche["Calendrier_previsionnel"].get("Duree_globale_chantier", "")
    jalons_principaux = fiche["Calendrier_previsionnel"].get("Jalons_principaux", "")

    # Critères
    criteres = fiche["Criteres_attribution_ponderation"].get("Criteres", "")
    ponderations = fiche["Criteres_attribution_ponderation"].get("Ponderations", "")
    mentions_particulieres = fiche["Criteres_attribution_ponderation"].get("Mentions_particulieres", "")

    # Modalités
    format_offres = fiche["Modalites_contenu_offres"].get("Format", "")
    plateforme_de_depot = fiche["Modalites_contenu_offres"].get("Plateforme_de_depot", "")
    pieces_obligatoires = fiche["Modalites_contenu_offres"].get("Pieces_obligatoires", "")
    variante_sous_traitance = fiche["Modalites_contenu_offres"].get("Variante_sous_traitance", "")


    # Dispositions particulières
    clauses_insertion = fiche["Dispositions_particulieres"].get("Clauses_insertion_sociale", "")
    exigences_env = fiche["Dispositions_particulieres"].get("Exigences_environnementales", "")
    assurances_garanties = fiche["Dispositions_particulieres"].get("Assurances_garanties", "")
    obligations_sps = fiche["Dispositions_particulieres"].get("Obligations_SPS", "")
    autres_disp = fiche["Dispositions_particulieres"].get("Autres", "")

    # Observations critiques
    contraintes_specifiques = fiche["Observations_points_critiques"].get("Contraintes_specifiques", "")
    vigilances_techniques = fiche["Observations_points_critiques"].get("Vigilances_techniques", "")
    penalites = fiche["Observations_points_critiques"].get("Penalites", "")
    autres_risques = fiche["Observations_points_critiques"].get("Autres_risques", "")

    # Conclusion
    rappel_date_limite_offres = fiche["Conclusion_synthese_finale"].get("Rappel_date_limite_offres", "")
    resume_budget = fiche["Conclusion_synthese_finale"].get("Resume_budget", "")
    points_cles = fiche["Conclusion_synthese_finale"].get("Points_cles", "")

    # Connection à la base MySQL
    connection = pymysql.connect(
        host=DB_HOST,
        user=DB_USER,
        password=DB_PASSWORD,
        db=DB_NAME,
        charset='utf8mb4',
        cursorclass=pymysql.cursors.DictCursor
    )

    try:
        with connection.cursor() as cursor:
            # Requête INSERT : attention à l'ordre des colonnes
            sql = """
            INSERT INTO appel_offre_fiche (
                Nom_avec_details, Adresse_complete, Coordonnees, Statut_juridique,
                Intitule_precis_du_marche, Description_generale, Contexte,
                Procedure_marche, Forme_du_marche, Liste_lots_interet,
                Caractere_visite, Date_heure_visite, Lieu_rdv, Personne_a_contacter,
                Maitre_oeuvre_et_coordonnees, Controleur_technique_et_coordonnees,
                Coordinateur_SPS_et_coordonnees, Autres_intervenants_et_coordonnees,
                Date_lancement_consultation, Date_limite_remise_offres,
                Duree_globale_chantier, Jalons_principaux,
                Criteres, Ponderations, Mentions_particulieres,
                Format_offres, Plateforme_de_depot, Pieces_obligatoires, Variante_sous_traitance,
                Clauses_insertion_sociale, Exigences_environnementales, Assurances_garanties, Obligations_SPS, Autres_dispositions,
                Contraintes_specifiques, Vigilances_techniques, Penalites, Autres_risques,
                Rappel_date_limite_offres, Resume_budget, Points_cles
            ) 
            VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s,
                    %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, 
                    %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
            """

            data_tuple = (
                nom_avec_details,
                adresse_complete,
                coordonnees,
                statut_juridique,

                intitule_precis,
                description_generale,
                contexte,

                procedure_marche,
                forme_du_marche,
                liste_lots_interet,

                caractere_visite,
                date_heure_visite,
                lieu_rdv,
                personne_contact,

                moe,
                controleur_tech,
                coord_sps,
                autres_interv,

                date_lancement,
                date_limite_offres,
                duree_chantier,
                jalons_principaux,

                criteres,
                ponderations,
                mentions_particulieres,

                format_offres,
                plateforme_de_depot,
                pieces_obligatoires,
                variante_sous_traitance,

                clauses_insertion,
                exigences_env,
                assurances_garanties,
                obligations_sps,
                autres_disp,

                contraintes_specifiques,
                vigilances_techniques,
                penalites,
                autres_risques,

                rappel_date_limite_offres,
                resume_budget,
                points_cles
            )

            cursor.execute(sql, data_tuple)
        connection.commit()

    finally:
        connection.close()