import os
import glob
import pdfplumber
import openpyxl

from langchain_community.document_loaders import TextLoader
from langchain.document_loaders import  TextLoader
from .convertir import convertir_doc_en_docx,convertir_rtf_en_docx
from typing import List
from pyexcel_ods import get_data as get_ods_data
from .xml_functions import extract_text_from_docx

def load_all_files(folder: str) -> List[str]:
    return glob.glob(os.path.join(folder, "**/*"), recursive=True)

def load_full_pdf_with_pdfplumber(file_path):
    content = ""
    try:
        with pdfplumber.open(file_path) as pdf:
            for page in pdf.pages:
                content += page.extract_text() + "\n"
        return content.strip()
    except Exception as e:
        print(f"Erreur lors de la lecture du PDF : {e}")
        return ""


def load_pdf_excerpt_with_pdfplumber(file_path, max_pages=3):
    content = ""
    try:
        with pdfplumber.open(file_path) as pdf:
            for i, page in enumerate(pdf.pages[:max_pages]):
                content += page.extract_text() + "\n"
        return content.strip()
    except Exception as e:
        print(f"Erreur lors de la lecture du PDF : {e}")
        return ""


def load_xlsx_excerpt(file_path, max_rows=20):
    """
    Lit la première feuille du fichier .xlsx et renvoie
    un extrait correspondant aux `max_rows` premières lignes.
    """
    try:
        wb = openpyxl.load_workbook(file_path, read_only=True, data_only=True)
        sheet = wb[wb.sheetnames[0]]  # première feuille
        content = ""
        row_count = 0
        for row in sheet.iter_rows(values_only=True):
            row_count += 1
            if row_count > max_rows:
                break
            # Concaténer les cellules de la ligne
            row_text = " | ".join(str(cell) for cell in row if cell is not None)
            content += row_text + "\n"
        wb.close()
        return content.strip()
    except Exception as e:
        print(f"Erreur lors de la lecture du .xlsx : {e}")
        return ""

def load_ods_excerpt(file_path, max_rows=20):
    """
    Lit la première feuille d'un .ods et renvoie 
    un extrait de `max_rows` lignes.
    """
    try:
        data = get_ods_data(file_path)
        # On prend la première feuille
        first_sheet_name = list(data.keys())[0]
        rows = data[first_sheet_name]
        content = ""
        for i, row in enumerate(rows, start=1):
            if i > max_rows:
                break
            row_text = " | ".join(str(cell) for cell in row if cell is not None)
            content += row_text + "\n"
        return content.strip()
    except Exception as e:
        print(f"Erreur lors de la lecture du .ods : {e}")
        return ""

def load_doc_excerpt(file_path, max_chars=9000):
    """Lit un extrait du document (PDF, txt, docx, xlsx, ods).
    Sur PDF -> 3 premières pages
    Sur xlsx/ods -> 20 premières lignes
    Sur docx -> 9000 premiers caractères
    Sur txt -> 9000 premiers caractères
    """
    if "~$" in os.path.basename(file_path):
        # Fichier Word/Office temporaire
        return ""
    file_path_lower = file_path.lower()
    if file_path_lower.endswith(".pdf"):
        return load_pdf_excerpt_with_pdfplumber(file_path, max_pages=3)
    elif file_path_lower.endswith(".txt"):
        loader = TextLoader(file_path)
        text = loader.load()[0].page_content
        return text[:max_chars]
    elif file_path_lower.endswith(".docx") or file_path_lower.endswith(".doc"):
        if file_path_lower.endswith(".doc"):
            print(f"Le fichier {file_path} est au format .doc. Conversion en .docx...")
            file_path = convertir_doc_en_docx(file_path)
            if file_path == None:
                return ""
        try:
            content = extract_text_from_docx(file_path, with_id=False)
            return content[:max_chars]
        except Exception as e:
            print(f"Erreur lors de l'extraction du texte du fichier {file_path} : {e}")
            return ""  # Ignorer ce fichier et continuer
    elif file_path_lower.endswith(".rtf"):
        file_path = convertir_rtf_en_docx(file_path)
        if(file_path == None):
            return ""
        try:
            content = extract_text_from_docx(file_path, with_id=False)
            return content[:max_chars]
        except Exception as e:
            print(f"Erreur lors de l'extraction du texte du fichier {file_path} : {e}")
            return ""  # Ignorer ce fichier et continuer
    elif file_path_lower.endswith(".xlsx"):
        return load_xlsx_excerpt(file_path, max_rows=20)
    elif file_path_lower.endswith(".ods"):
        return load_ods_excerpt(file_path, max_rows=20)
    else:
        print(f"Format non supporté pour le fichier : {file_path}")
        return ""


def load_full_xlsx(file_path):
    try:
        wb = openpyxl.load_workbook(file_path, read_only=True, data_only=True)
        sheet = wb[wb.sheetnames[0]]
        content = ""
        for row in sheet.iter_rows(values_only=True):
            row_text = " | ".join(str(cell) for cell in row if cell is not None)
            content += row_text + "\n"
        wb.close()
        return content.strip()
    except Exception as e:
        print(f"Erreur lors de la lecture du .xlsx complet : {e}")
        return ""

def load_full_ods(file_path):
    try:
        data = get_ods_data(file_path)
        first_sheet_name = list(data.keys())[0]
        rows = data[first_sheet_name]
        content = ""
        for row in rows:
            row_text = " | ".join(str(cell) for cell in row if cell is not None)
            content += row_text + "\n"
        return content.strip()
    except Exception as e:
        print(f"Erreur lors de la lecture du .ods complet : {e}")
        return ""

def load_full_text(file_path):
    if "~$" in os.path.basename(file_path):
        return ""
    file_path_lower = file_path.lower()
    if file_path_lower.endswith(".pdf"):
        return load_full_pdf_with_pdfplumber(file_path)
    elif file_path_lower.endswith(".txt"):
        loader = TextLoader(file_path)
        return loader.load()[0].page_content
    elif file_path_lower.endswith(".docx") or file_path_lower.endswith(".doc"):
        if file_path_lower.endswith(".doc"):
            print(f"Le fichier {file_path} est au format .doc. Conversion en .docx...")
            file_path = convertir_doc_en_docx(file_path)
            if file_path == None:
                return ""
        try:
            content = extract_text_from_docx(file_path, with_id=False)
            return content
        except Exception as e:
            print(f"Erreur lors de l'extraction du texte du fichier {file_path} : {e}")
            return ""  # Ignorer ce fichier et continuer
    elif file_path_lower.endswith(".rtf"):
        file_path = convertir_rtf_en_docx(file_path)
        if(file_path == None):
            return ""
        try:
            content = extract_text_from_docx(file_path, with_id=False)
            return content
        except Exception as e:
            print(f"Erreur lors de l'extraction du texte du fichier {file_path} : {e}")
            return ""  # Ignorer ce fichier et continuer
    elif file_path_lower.endswith(".xlsx"):
        return load_full_xlsx(file_path)
    elif file_path_lower.endswith(".ods"):
        return load_full_ods(file_path)
    else:
        print(f"Format non supporté : {file_path}")
        return ""
