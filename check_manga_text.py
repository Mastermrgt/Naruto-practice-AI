import chromadb

client = chromadb.PersistentClient(path="./naruto_db")
collection = client.get_or_create_collection(name="naruto_knowledge")

results = collection.get(where={"chapter": "163"}, limit=5)

print("--- MANGA TEXT CHECK ---")
for doc in results['documents']:
    print(doc)
    print("-" * 20)