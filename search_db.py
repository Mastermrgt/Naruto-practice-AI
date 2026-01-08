import chromadb

# --- SETUP ---
client = chromadb.PersistentClient(path="./naruto_db")
collection = client.get_or_create_collection(name="naruto_knowledge")

def search_loop():
    while True:
        print("\n" + "="*40)
        print(" NARUTO KNOWLEDGE BASE SEARCH")
        print("="*40)
        
        # 1. Ask for your search term
        query = input("\nSearch for (or 'exit'): ")
        if query.lower() in ['exit', 'quit']:
            break
            
        # 2. Ask for optional filters (Hit Enter to skip)
        print("\n--- Optional Filters (Press Enter to skip) ---")
        filter_ep = input("Specific Episode? (e.g. 91): ")
        filter_ch = input("Specific Chapter? (e.g. 159): ")
        filter_source = input("Source? (anime/manga): ")

        # 3. Build the Filter Logic
        where_filters = []
        if filter_ep: where_filters.append({"episode": filter_ep})
        if filter_ch: where_filters.append({"chapter": filter_ch})
        if filter_source: where_filters.append({"source": filter_source})
        
        # Combine filters safely
        final_where = {}
        if len(where_filters) > 1:
            final_where = {"$and": where_filters}
        elif len(where_filters) == 1:
            final_where = where_filters[0]

        # 4. Run the Search
        print(f"\nSearching for: '{query}'...")
        results = collection.query(
            query_texts=[query],
            n_results=10, # Shows top 10 matches
            where=final_where if final_where else None # Only use filters if you typed them
        )

        # 5. Display Results
        print("\n" + "-"*40)
        documents = results['documents'][0]
        metadatas = results['metadatas'][0]
        
        if not documents:
            print("No results found.")
            continue

        for i, text in enumerate(documents):
            meta = metadatas[i]
            
            # Create a nice label (e.g., "Anime Ep 91" or "Manga Vol 18 Ch 159")
            if meta.get('source') == 'anime':
                label = f"Anime Ep {meta.get('episode')} @ {meta.get('timestamp')}s"
            else:
                label = f"Manga Vol {meta.get('volume')} Ch {meta.get('chapter')}"
            
            print(f"\n[{i+1}] {label}")
            print(f"TEXT: {text[:150]}...") # Show first 150 characters
            if 'chef_notes' in meta:
                print(f"NOTE: {meta['chef_notes'][:100]}...")
        
        print("-"*40)

if __name__ == "__main__":
    search_loop()