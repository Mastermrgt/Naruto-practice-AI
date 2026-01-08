import os
# This "Invisibility Cloak" hides your RTX 5070 so the script is forced to use CPU
os.environ["CUDA_VISIBLE_DEVICES"] = "-1"
from manga_ocr import MangaOcr
import chromadb

# --- CONFIGURATION ---
# Point this to your "Arcs" folder
ROOT_MANGA_FOLDER = r"C:\Overanalyzing_Naruto\Manga_Scans\Colored_Manga\Unzipped_CM\Arcs" 

# --- SETUP ---
mocr = MangaOcr()
client = chromadb.PersistentClient(path="./naruto_db")
collection = client.get_or_create_collection(name="naruto_knowledge")

print(f"Scanning library at: {ROOT_MANGA_FOLDER}")

for current_folder, subfolders, files in os.walk(ROOT_MANGA_FOLDER):
    
    # Filter for images
    image_files = [f for f in files if f.lower().endswith(('.png', '.jpg', '.jpeg', '.webp'))]
    
    if not image_files:
        continue 

    # --- THE SMART LOGIC ---
    # Split the path into parts
    path_parts = os.path.normpath(current_folder).split(os.sep)
    
    folder_name = path_parts[-1] # e.g., "159" or "Naruto (CM) v18"
    parent_name = path_parts[-2] # e.g., "Naruto (CM) v18" or "Search for Tsunade Arc"
    
    # Logic: Is the bottom folder just a number? (e.g., "159")
    if folder_name.isdigit():
        # Structure is: Arc/Volume/Chapter_Number
        chapter = folder_name
        volume = parent_name
        arc = path_parts[-3]
    else:
        # Structure is: Arc/Volume (Images are loose in the volume folder)
        chapter = "Unknown" 
        volume = folder_name
        arc = parent_name

    print(f"Processing Vol {volume} - Ch {chapter} ({len(image_files)} pages)")

    for filename in image_files:
        full_path = os.path.join(current_folder, filename)
        try:
            text = mocr(full_path)
            
            if len(text.strip()) == 0: continue

            collection.add(
                documents=[text],
                metadatas=[{
                    "source": "manga",
                    "arc": arc,
                    "volume": volume,
                    "chapter": chapter, # Now saving the Chapter number!
                    "filename": filename
                }],
                ids=[full_path]
            )
        except Exception as e:
            print(f"Error: {e}")

print("Manga Ingestion Complete!")