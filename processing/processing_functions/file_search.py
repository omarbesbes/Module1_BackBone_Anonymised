import os
import numpy as np

from openai import OpenAI


# <h4>Files search</h4>

def get_batch_embeddings(client, texts, EMBEDDINGS_CACHE={}, model="text-embedding-3-small", max_batch_size=2048):
    """
    Given a list of texts, check which texts already have cached embeddings.
    For texts missing embeddings, call the API once with a batch request,
    then update the cache. Returns the embeddings in the same order as `texts`.
    """
    # Dict to collect embeddings by text
    embeddings = {}
    # Lists to hold texts that need an API call and their keys
    missing_texts = []
    missing_keys = []
    
    # Check each text in the batch against the cache
    for text in texts:
        key = (text, model)
        if key in EMBEDDINGS_CACHE:
            embeddings[text] = EMBEDDINGS_CACHE[key]
        else:
            missing_texts.append(text)
            missing_keys.append(key)
    
    # Make a batch API call for texts not in the cache
    # Function to process chunks
    def process_chunk(chunk_texts, chunk_keys):
        response = client.embeddings.create(
            input=chunk_texts,
            model=model
        )
        # Assume that response.data order matches chunk_texts
        for text, key, data in zip(chunk_texts, chunk_keys, response.data):
            emb = np.array(data.embedding)
            EMBEDDINGS_CACHE[key] = emb  # Update cache
            embeddings[text] = emb

    # Process missing texts in chunks if needed
    for i in range(0, len(missing_texts), max_batch_size):
        chunk_texts = missing_texts[i:i+max_batch_size]
        chunk_keys = missing_keys[i:i+max_batch_size]
        process_chunk(chunk_texts, chunk_keys)
    
    # Return embeddings in the same order as the input texts
    return [embeddings[text] for text in texts]

def cosine_similarity(vec1, vec2):
    """Compute the cosine similarity between two vectors."""
    return np.dot(vec1, vec2) / (np.linalg.norm(vec1) * np.linalg.norm(vec2))

def find_closest_matches_with_full_paths(client, folder_path, search_string, EMBEDDINGS_CACHE={}, top_n=5, model="text-embedding-3-small"):
    # Get all filenames (with full paths) in the folder
    all_files = []
    for root, _, files in os.walk(folder_path):
        for file in files:
            full_path = os.path.join(root, file)
            all_files.append(full_path)

    # Get embeddings for all file paths using batch processing
    # The order of embeddings_list will match all_files.
    embeddings_list = get_batch_embeddings(client, all_files, EMBEDDINGS_CACHE, model)
    # Optionally, if you want a mapping of file -> embedding:
    title_embeddings = dict(zip(all_files, embeddings_list))
    
    # Generate embedding for the search string (batch approach works too)
    search_embedding = get_batch_embeddings(client, [search_string], EMBEDDINGS_CACHE, model)[0]

    # Compute similarities between the search embedding and each file embedding
    similarities = [
        (file, cosine_similarity(search_embedding, embedding))
        for file, embedding in title_embeddings.items()
    ]
    
    # Sort by similarity score in descending order and print matches
    sorted_matches = sorted(similarities, key=lambda x: x[1], reverse=True)
    return sorted_matches


def fetch_RC_paths(Dossier_appel_offre, EMBEDDINGS_CACHE={},top_n=5):
    # Initialize the OpenAI client
    client = OpenAI()
    search_string_RC = Dossier_appel_offre+"/RC RC Règlement de consultation RC"
    closest_matches = find_closest_matches_with_full_paths(client,Dossier_appel_offre, search_string_RC, EMBEDDINGS_CACHE, top_n=5)
    RC_paths = []
    """
    for root, _, files in os.walk(Dossier_appel_offre):
        for file in files:
            full_path = os.path.join(root, file)
            if("rc" in full_path.lower()):
                RC_paths.append(full_path)

    RC_paths = RC_paths[:5]
    #print(RC_paths)
    #print(closest_matches)
    if closest_matches:
        for i,(full_path, score) in enumerate(closest_matches):
            if(len(RC_paths)>7):
                break
            #print(full_path,score)
            if(i==0):
                if(not(full_path in RC_paths)):
                    RC_paths.append(full_path)
            elif (closest_matches[i-1][1]-score) < 0.1:
                if(not(full_path in RC_paths)):
                    RC_paths.append(full_path)
            else:
                break
                
    """

    if closest_matches:
        for i,(full_path, score) in enumerate(closest_matches):
            file_extension = os.path.splitext(full_path)[1].lower()
            if(not("rc" in full_path.lower()) and not("consult" in full_path.lower()) and not("règle" in full_path.lower()) and not("regle" in full_path.lower())):
                continue
            if(len(RC_paths)>7):
                break
            if(len(RC_paths)==0):
                RC_paths.append(full_path)
                last_score = score
            elif (last_score-score) < 0.1:
                RC_paths.append(full_path)
            else:
                break
    else:
        print("No matching RC files found.")

    if(len(RC_paths)==0):
        if closest_matches:
            for i,(full_path, score) in enumerate(closest_matches):
                file_extension = os.path.splitext(full_path)[1].lower()
                if(len(RC_paths)>7):
                    break
                if(len(RC_paths)==0):
                    RC_paths.append(full_path)
                    last_score = score
                elif (last_score-score) < 0.1:
                    RC_paths.append(full_path)
                    last_score = score
                else:
                    break

        else:
            print("No matching RC files found part 2")

    return RC_paths

def fetch_AE_paths(Dossier_appel_offre,lot, EMBEDDINGS_CACHE={}):
    # Initialize the OpenAI client
    client = OpenAI()
    search_string_AE = Dossier_appel_offre+"/AE AE Acte Engagement AE AE AE AE AE AE Acte Engagement AE "+lot+" .docx"
    closest_matches = find_closest_matches_with_full_paths(client,Dossier_appel_offre, search_string_AE, EMBEDDINGS_CACHE, top_n=5)
    AE_paths = []
    last_score = 1

    if closest_matches:
        for i,(full_path, score) in enumerate(closest_matches):
            file_extension = os.path.splitext(full_path)[1].lower()
            if(not("ae" in full_path.lower()) and not("acte" in full_path.lower()) and not("engagement" in full_path.lower()) and not(("doc" in file_extension) or ("docx" in file_extension) or ("rtf" in file_extension))):
                continue
            if(len(AE_paths)>7):
                break
            if(len(AE_paths)==0):
                AE_paths.append(full_path)
                last_score = score
            elif (last_score-score) < 0.1:
                AE_paths.append(full_path)
                last_score = score
            else:
                break

        for i,(full_path, score) in enumerate(closest_matches):
            file_extension = os.path.splitext(full_path)[1].lower()
            if(not("ae" in full_path.lower()) and not("acte" in full_path.lower()) and not("engagement" in full_path.lower()) and not(("doc" in file_extension) or ("docx" in file_extension) or ("rtf" in file_extension) or ("pdf" in file_extension))):
                continue
            if(len(AE_paths)>7):
                break
            if(len(AE_paths)==0):
                AE_paths.append(full_path)
                last_score = score
            elif (last_score-score) < 0.1:
                AE_paths.append(full_path)
                last_score = score
            else:
                break
    else:
        print("No matching AE files found.")

    return AE_paths
