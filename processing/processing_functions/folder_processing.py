import os
import zipfile
import shutil
import tempfile


# <h4>Traitement du dossier zip</h4>

def decode_filename(filename):
    """Try decoding filenames with multiple encodings."""
    try:
        return filename.encode('cp437').decode('utf-8')  # Try CP437 to UTF-8
    except (UnicodeEncodeError, UnicodeDecodeError):
        return filename  # Fallback to original if decoding fails

def extract_zip_with_proper_encoding(zip_path, extract_to):
    """Extract ZIP file while decoding filenames properly."""
    try:
        with zipfile.ZipFile(zip_path, 'r') as zip_ref:
            for file_info in zip_ref.infolist():
                # Decode filenames to handle special characters
                decoded_name = decode_filename(file_info.filename)
                target_path = os.path.join(extract_to, decoded_name)

                # Check if it's a directory or file
                if file_info.is_dir():
                    os.makedirs(target_path, exist_ok=True)
                else:
                    # Extract the file
                    if('~$' in target_path):
                        continue
                    os.makedirs(os.path.dirname(target_path), exist_ok=True)
                    with open(target_path, 'wb') as f:
                        f.write(zip_ref.read(file_info))
    except zipfile.BadZipFile:
        print(f"Skipping invalid or non-ZIP file: {zip_path}")


def is_valid_zip(file_path):
    """Check if a file is a valid ZIP archive but not a DOCX or other unwanted formats."""
    if file_path.lower().endswith(('doc','.docx', '.xlsx', '.pptx')):  # Exclude specific formats
        return False
    return zipfile.is_zipfile(file_path)

def extract_and_replicate(source_folder, destination_folder):
    # Ensure destination folder exists
    os.makedirs(destination_folder, exist_ok=True)
    # Walk through the source folder
    for root, dirs, files in os.walk(source_folder):
        # Compute the relative path
        relative_path = os.path.relpath(root, source_folder)
        target_dir = os.path.join(destination_folder, relative_path)
        
        # Ensure the corresponding directory exists in the destination
        os.makedirs(target_dir, exist_ok=True)

        for file in files:
            source_file_path = os.path.join(root, file)
            target_file_path = os.path.join(target_dir, file)
            
            # Check if the file is a valid ZIP archive
            if is_valid_zip(source_file_path):
                # Create a folder with the same name as the ZIP file (without extension)
                extracted_folder = os.path.splitext(target_file_path)[0]
                os.makedirs(extracted_folder, exist_ok=True)
                
                # Extract the contents of the ZIP file into the folder
                extract_zip_with_proper_encoding(source_file_path, extracted_folder)
            else:
                # Copy non-ZIP files directly to the destination
                shutil.copy2(source_file_path, target_file_path)

def process_root_zip(source_zip, destination_folder):
    # Create a temporary directory to extract the root ZIP file
    with tempfile.TemporaryDirectory() as temp_dir:
        # Extract the root ZIP file
        extract_zip_with_proper_encoding(source_zip, temp_dir)
        
        # Process the extracted contents
        extract_and_replicate(temp_dir, destination_folder)
