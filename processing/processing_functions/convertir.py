import subprocess
import os


def convertir_doc_en_docx(doc_path):
    base, ext = os.path.splitext(doc_path)
    new_doc_path = base + ".docx"
    done = False
    output_dir = os.path.dirname(doc_path)
    try:
        subprocess.run(['lowriter', '--convert-to', 'docx', doc_path, '--outdir',output_dir], check=True)
        print(f"Fichier converti avec succès !")
        done = True
        return new_doc_path
    except subprocess.CalledProcessError as e:
        print(f"Erreur lors de la conversion: {e}")
    except FileNotFoundError:
        print("LibreOffice not found. Make sure it's installed and added to your PATH.")

    if(not done):
        try:
            subprocess.run(['lowriter', '--convert-to', 'docx', doc_path, '--outdir',output_dir], check=True)
            print(f"Fichier converti avec succès !")
            done = True
            return new_doc_path
        except subprocess.CalledProcessError as e:
            print(f"Erreur lors de la conversion: {e}")
        except FileNotFoundError:
            print("LibreOffice not found. Make sure it's installed and added to your PATH.")

    return None


def convertir_pdf_en_docx(pdf_path):
    """
    Convertit un fichier PDF en DOCX en utilisant LibreOffice en mode headless, avec l'option
    infilter="writer_pdf_import". Cette commande fonctionne dans un environnement Linux.
    """
    base, ext = os.path.splitext(pdf_path)
    new_pdf_path = base + ".docx"
    output_dir = os.path.dirname(pdf_path)
    try:
        subprocess.run([
            'soffice', 
            '--headless', 
            '--infilter=writer_pdf_import', 
            '--convert-to', 'docx', 
            pdf_path, 
            '--outdir', output_dir
        ], check=True)
        print("Fichier PDF converti en DOCX avec succès !")
        return new_pdf_path
    except subprocess.CalledProcessError as e:
        print(f"Erreur lors de la conversion du PDF : {e}")
    except FileNotFoundError:
        print("LibreOffice introuvable. Veuillez l'installer et l'ajouter à votre PATH.")

    return None    



def convertir_rtf_en_docx(rtf_path):
    """
    Convertit un fichier RTF en DOCX en utilisant LibreOffice en mode headless.
    
    Args:
        rtf_path (str): Le chemin du fichier RTF à convertir.
        
    Returns:
        str or None: Le chemin du fichier DOCX converti ou None en cas d'échec.
    """
    base, ext = os.path.splitext(rtf_path)
    new_docx_path = base + ".docx"
    output_dir = os.path.dirname(rtf_path)
    done = False

    # Première tentative avec 'soffice'
    try:
        subprocess.run([
            'soffice',
            '--headless',
            '--convert-to', 'docx',
            rtf_path,
            '--outdir', output_dir
        ], check=True)
        print("Fichier RTF converti en DOCX avec succès !")
        done = True
        return new_docx_path
    except subprocess.CalledProcessError as e:
        print(f"Erreur lors de la conversion du RTF avec soffice : {e}")
    except FileNotFoundError:
        print("LibreOffice (soffice) introuvable. Veuillez l'installer et l'ajouter à votre PATH.")

    # Deuxième tentative avec 'lowriter' si la première a échoué
    if not done:
        try:
            subprocess.run([
                'lowriter',
                '--headless',
                '--convert-to', 'docx',
                rtf_path,
                '--outdir', output_dir
            ], check=True)
            print("Fichier RTF converti en DOCX avec succès via lowriter !")
            done = True
            return new_docx_path
        except subprocess.CalledProcessError as e:
            print(f"Erreur lors de la conversion du RTF avec lowriter : {e}")
        except FileNotFoundError:
            print("LibreOffice (lowriter) introuvable. Veuillez l'installer et l'ajouter à votre PATH.")

    return None