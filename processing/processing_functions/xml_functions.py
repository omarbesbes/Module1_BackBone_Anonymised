from docx import Document
from lxml import etree
import re
import zipfile
import xml.etree.ElementTree as ET
import io

from lxml import etree
from docx.oxml.ns import qn

def largest_valid_suffix_index(s):
    i = len(s) - 1
    found_point = False
    while i >= 0 and s[i] in {'.', ' ','…'}:
        if (s[i]=='.') or (s[i]=='…'):
            found_point = True
        i -= 1
    if(not found_point):
        return len(s)
    else:
        return i + 1

def modify_string_at_suffix(s, replacement):
    suffix_start = largest_valid_suffix_index(s)
    return s[:suffix_start] + replacement


def register_all_namespaces_from_string(xml_string_or_bytes):
    """Register all namespaces from the given XML data."""
    if isinstance(xml_string_or_bytes, str):
        stream = io.BytesIO(xml_string_or_bytes.encode('utf-8'))
    else:
        stream = io.BytesIO(xml_string_or_bytes)

    namespaces = dict(
        (node[0], node[1])
        for _, node in ET.iterparse(stream, events=['start-ns'])
    )
    for prefix, uri in namespaces.items():
        ET.register_namespace(prefix, uri)

    return namespaces

def process_alternate_content(root):
    """
    Find all <mc:AlternateContent> elements (which contain both a Choice and a Fallback)
    and replace them with the content of the first <mc:Choice> child.
    This eliminates duplicate text when iterating later.
    """
    # Use a XPath that ignores the prefix and matches local-name
    alternate_nodes = root.xpath("//*[local-name()='AlternateContent']")
    for alt in alternate_nodes:
        # Look for a child named "Choice" within this mc:AlternateContent element
        choice = None
        for child in alt:
            if etree.QName(child).localname == "Choice":
                choice = child
                break
        if choice is not None:
            parent = alt.getparent()
            if parent is None:
                continue
            index = parent.index(alt)
            # Insert all children from the mc:Choice branch into the parent
            for sub in list(choice):
                parent.insert(index, sub)
                index += 1
        # Remove the alternate element altogether
        if alt.getparent() is not None:
            alt.getparent().remove(alt)


def parse_xml(xml_bytes):
    """
    Parse XML using lxml and preserve the original namespaces.
    """
    # Using recover=True lets lxml repair minor issues on parsing.
    parser = etree.XMLParser(ns_clean=True, recover=True)
    return etree.fromstring(xml_bytes, parser)

def xml2text(xml,with_id):
    """
    A string representing the textual content of this run, with content
    child elements like ``<w:tab/>`` translated to their Python
    equivalent.
    Adapted from: https://github.com/python-openxml/python-docx/
    """
    
    #print(xml)
    root = parse_xml(xml)
    process_alternate_content(root)
    current_font = None
    previous_text_empty = False

    for paragraph in root.findall(".//" + qn("w:p")):  # Find all <w:p> elements
        has_run = any(child.tag == qn("w:r") for child in paragraph)  # Check for <w:r> elements
        if not has_run:
            run = etree.Element(qn("w:r"), nsmap=root.nsmap)
            text_elem = etree.SubElement(run, qn("w:t"))
            text_elem.text = ""
            paragraph.append(run)
    
    text = u''

    for i,child in enumerate(root.iter()):
        #print(child.tag)
        if child.tag == qn('w:rPr'):
            rFonts = child.find(qn('w:rFonts'))
            if rFonts is not None:
                # You can prioritize fonts or choose a specific one
                # Here, we'll check 'w:ascii' font
                current_font = rFonts.get(qn('w:ascii')) or rFonts.get(qn('w:hAnsi'))
                current_font = current_font.lower() if current_font else None
            else:
                current_font = None  # Reset if no font is specified 
        if child.tag == qn('w:t'):
            t_text = child.text
            if current_font and 'wingdings' in current_font:
                # Map Wingdings characters to checkbox symbols
                if t_text == 'p':
                    # Unchecked box
                    if(with_id):text += " {id"+str(i)+"} ☐"
                    else:text += "☐"
                    previous_text_empty = False
                elif t_text == 'x':
                    # Checked box
                    if(with_id):text += " {id"+str(i)+"} ☒"
                    else:text += "☒"
                    previous_text_empty = False
                else:
                    if((t_text is None or t_text.strip()=="") and previous_text_empty):
                        continue
                    if(with_id):text += " {id"+str(i)+"} "+t_text if t_text is not None else ''
                    else:text += t_text if t_text is not None else ''
                    if(t_text is None or t_text.strip()==""):
                        previous_text_empty = True
                    else:
                        previous_text_empty = False

            else:
                if((t_text is None or t_text.strip()=="") and previous_text_empty):
                    continue
                if(with_id):text += " {id"+str(i)+"} "+t_text if t_text is not None else ''
                else:text += t_text if t_text is not None else ''
                if(t_text is None or t_text.strip()==""):
                    previous_text_empty = True
                else:
                    previous_text_empty = False
        elif child.tag == qn('w:tab'):
            text += '\t'
        elif child.tag in (qn('w:br'), qn('w:cr')):
            text += '\n'
        elif child.tag == qn("w:p"):
            text += '\n\n'
        elif child.tag == qn("w:checkBox"):
            default_child = child.find(qn("w:default"))
            if default_child is not None and default_child.get(qn("w:val")) == "1":
                if(with_id):text += " {id"+str(i)+"} ☒"  # Checked checkbox
                else:text+="☒"
                previous_text_empty = False
            else:
                if(with_id):text += " {id"+str(i)+"} ☐"  # Unchecked checkbox
                else:text+="☐"
                previous_text_empty = False
    return text

def extract_text_from_docx(file_path,with_id):
    """Extrait tout le texte et les tableaux d'un fichier .docx en incluant les cases à cocher,
    en respectant l'ordre des éléments dans le document."""
    text = ""

    with zipfile.ZipFile(file_path, 'r') as zip_read:
        document_xml = zip_read.read('word/document.xml')
        text = xml2text(document_xml,with_id)

    return text


def modify_xml(xml,json_data):
    """
    A string representing the textual content of this run, with content
    child elements like ``<w:tab/>`` translated to their Python
    equivalent.
    Adapted from: https://github.com/python-openxml/python-docx/
    """
    text = u''
    root = parse_xml(xml)
    process_alternate_content(root)

    current_font = None
    previous_run = None
    previous_child = None
    pattern = r'(?:[.…  ]{3,}|…)'
    
    for paragraph in root.findall(".//" + qn("w:p")):  # Find all <w:p> elements
        has_run = any(child.tag == qn("w:r") for child in paragraph)  # Check for <w:r> elements
        if not has_run:
            run = etree.Element(qn("w:r"), nsmap=root.nsmap)
            text_elem = etree.SubElement(run, qn("w:t"))
            text_elem.text = ""
            paragraph.append(run)

    #print(root)

    list_of_elements = []
    map_id_to_idx = {}
    for i,child in enumerate(root.iter()):
        key = "id"+str(i)
        if child.tag == qn('w:rPr'):
            rFonts = child.find(qn('w:rFonts'))
            if rFonts is not None:
                # You can prioritize fonts or choose a specific one
                # Here, we'll check 'w:ascii' font
                current_font = rFonts.get(qn('w:ascii')) or rFonts.get(qn('w:hAnsi'))
                current_font = current_font.lower() if current_font else None
            else:
                current_font = None  # Reset if no font is specified 
        if child.tag == qn('w:t'):
            map_id_to_idx[i] = len(list_of_elements)
            if current_font and 'wingdings' in current_font:
                # Map Wingdings characters to checkbox symbols
                if child.text == 'p':
                    # Unchecked box
                    list_of_elements.append(("☐",child))
                elif child.text == 'x':
                    # Checked box
                    list_of_elements.append(("☒",child))
                else:
                    if(child.text == None):
                        continue
                    list_of_elements.append((child.text,child))
            else:
                if(child.text == None):
                    continue
                list_of_elements.append((child.text,child))
            

        elif child.tag == qn("w:checkBox"):
            default_child = child.find(qn("w:default"))
            if (default_child is not None):
                map_id_to_idx[i] = len(list_of_elements)
                if(default_child.get(qn("w:val"))=="1"):
                    list_of_elements.append(("☒",child))
                else:
                    list_of_elements.append(("☐",child))
                        
    
    for i,child in enumerate(root.iter()):
        key = "id"+str(i)
        if child.tag == qn('w:rPr'):
            rFonts = child.find(qn('w:rFonts'))
            if rFonts is not None:
                # You can prioritize fonts or choose a specific one
                # Here, we'll check 'w:ascii' font
                current_font = rFonts.get(qn('w:ascii')) or rFonts.get(qn('w:hAnsi'))
                current_font = current_font.lower() if current_font else None
            else:
                current_font = None  # Reset if no font is specified 
        if child.tag == qn('w:t'):
            if current_font and 'wingdings' in current_font:
                # Map Wingdings characters to checkbox symbols
                if child.text == 'p':
                    # Unchecked box
                    if((key in json_data) and json_data[key].strip()=="☒") :
                        child.text = 'x'
                        previous_run = "☒"
                    else:
                        previous_run = "☐"
                elif child.text == 'x':
                    # Checked box
                    if((key in json_data) and json_data[key].strip()=="☐") :
                        child.text = 'p'
                        previous_run = "☐"
                    else:
                        previous_run = "☒"
                else:
                    if(child.text == None):
                        continue
                    if key in json_data:
                        if bool(re.fullmatch(r"[ …. ]*", child.text)):
                            if((previous_run!=None) and (previous_run.strip()=="")):
                                child.text = json_data[key]
                            elif((previous_run!=None) and ((previous_run.strip().split()[-1][:5].lower() == json_data[key].strip().split()[-1][:5].lower()) or (previous_run.strip().split()[0][:5].lower() == json_data[key].strip().split()[0][:5].lower()))):
                                previous_child.text = json_data[key]
                            elif previous_child!=None and largest_valid_suffix_index(previous_run)!=len(previous_run):
                                previous_child.text = modify_string_at_suffix(previous_child.text, json_data[key])
                            else:
                                child.text = json_data[key]
                        elif re.search(pattern, child.text):
                            child.text = re.sub(pattern, json_data[key], child.text)
                        elif (map_id_to_idx[i]!=(len(list_of_elements)-1)) and (list_of_elements[map_id_to_idx[i]+1][0].strip()=="") and (":" not in json_data[key]) and (".." not in child.text) and ((child.text.strip()=="") or (child.text.strip().split()[0][:5].lower() != json_data[key].strip().split()[0][:5].lower())):
                            list_of_elements[map_id_to_idx[i]+1][1].text = json_data[key]
                        else:
                            if(child.text.strip()==""):
                                child.text = json_data[key]
                            elif((child.text.strip().split()[0][:5].lower() == json_data[key].strip().split()[0][:5].lower()) or (child.text.strip().split()[-1][:5].lower() == json_data[key].strip().split()[-1][:5].lower())):
                                child.text = json_data[key]
                            elif ":" in child.text or child.text.strip()[0].isalnum():
                                child.text = modify_string_at_suffix(child.text, json_data[key])
                            else:
                                child.text = json_data[key]
                    previous_run = child.text
            else:
                if(child.text == None):
                    continue
                if key in json_data:
                    if bool(re.fullmatch(r"[ …. ]*", child.text)):
                        if((previous_run!=None) and (previous_run.strip()=="")):
                            child.text = json_data[key]
                        elif((previous_run!=None) and ((previous_run.strip().split()[-1][:5].lower() == json_data[key].strip().split()[-1][:5].lower()) or (previous_run.strip().split()[0][:5].lower() == json_data[key].strip().split()[0][:5].lower()))):
                            previous_child.text = json_data[key]
                        elif previous_child!=None and largest_valid_suffix_index(previous_run)!=len(previous_run):
                            previous_child.text = modify_string_at_suffix(previous_child.text, json_data[key])
                        else:
                            child.text = json_data[key]
                    elif re.search(pattern, child.text):
                        child.text = re.sub(pattern, json_data[key], child.text)
                    elif (map_id_to_idx[i]!=(len(list_of_elements)-1)) and (list_of_elements[map_id_to_idx[i]+1][0].strip()=="") and (":" not in json_data[key]) and (".." not in child.text) and ((child.text.strip()=="") or (child.text.strip().split()[0][:5].lower() != json_data[key].strip().split()[0][:5].lower())):
                        list_of_elements[map_id_to_idx[i]+1][1].text = json_data[key]
                    else:
                        if(child.text.strip()==""):
                            child.text = json_data[key]
                        elif((child.text.strip().split()[0][:5].lower() == json_data[key].strip().split()[0][:5].lower()) or (child.text.strip().split()[-1][:5].lower() == json_data[key].strip().split()[-1][:5].lower())):
                            child.text = json_data[key]
                        elif ":" in child.text or child.text.strip()[0].isalnum():
                            child.text = modify_string_at_suffix(child.text, json_data[key])
                        else:
                            child.text = json_data[key]
                previous_run = child.text
            
            previous_child = child

        elif child.tag == qn("w:checkBox"):
            default_child = child.find(qn("w:default"))
            if (default_child is not None):
                if(key in json_data):
                    splitted_value = json_data[key].strip().split()
                    if(splitted_value[0] == "☒"):
                        if((len(splitted_value)>1) and (map_id_to_idx[i]!=(len(list_of_elements)-1))):
                            new_value = " ".join(splitted_value[1:])
                            node = list_of_elements[map_id_to_idx[i]+1][1]
                            #print(new_value,node.text)
                            if(node.text.strip()==""):
                                node.text = new_value
                            elif((node.text.strip().split()[0][:5].lower() == new_value.strip().split()[0][:5].lower()) or (node.text.strip().split()[-1][:5].lower() == new_value.strip().split()[-1][:5].lower())):
                                node.text = new_value
                            elif ":" in node.text or node.text.strip()[0].isalnum():
                                node.text = modify_string_at_suffix(node.text, new_value)
                            else:
                                node.text = new_value
                        default_child.set(qn("w:val"), "1")
                        previous_run = "☒"
                    elif(splitted_value[0] == "☐"):
                        if((len(splitted_value)>1) and (map_id_to_idx[i]!=(len(list_of_elements)-1))):
                            new_value = " ".join(splitted_value[1:])
                            node = list_of_elements[map_id_to_idx[i]+1][1]
                            if(node.text.strip()==""):
                                node.text = new_value
                            elif((node.text.strip().split()[0][:5].lower() == new_value.strip().split()[0][:5].lower()) or (node.text.strip().split()[-1][:5].lower() == new_value.strip().split()[-1][:5].lower())):
                                node.text = new_value
                            elif ":" in node.text or node.text.strip()[0].isalnum():
                                node.text = modify_string_at_suffix(node.text, new_value)
                            else:
                                node.text = new_value
                        default_child.set(qn("w:val"), "0")
                        previous_run = "☐"
                else:
                    if(default_child.get(qn("w:val"))=="1"):
                        previous_run = "☒"
                    else:
                        previous_run = "☐"
                        
                previous_child = child


    return root

