import chromadb
from openai import OpenAI

# --- CONFIGURATION ---
TARGET_EPISODES = ["91", "92"]
TARGET_CHAPTERS = ["159", "160", "161", "162", "163"] 

# --- SETUP ---
db_client = chromadb.PersistentClient(path="./naruto_db")
collection = db_client.get_or_create_collection(name="naruto_knowledge")
llm_client = OpenAI(base_url="http://localhost:1234/v1", api_key="lm-studio")

print(f"--- Mining Database for Video Ideas ---")

# --- THE BOUNCER: LIST OF BANNED PHRASES ---
# If a line contains these, we throw it in the trash immediately.
BANNED_PHRASES = [
    "fighting dreamers", "right here right now", "flow", "go!!!", # Song lyrics
    "opening song", "ending song", "subtitles by", # Meta text
    "vi", "jinx", "arcane", "silco", "piltover", "zaun" # Rubric hallucinations
]

def is_clean(text):
    """Returns False if text contains banned lyrics/Arcane stuff."""
    text_lower = text.lower()
    for phrase in BANNED_PHRASES:
        if phrase in text_lower:
            return False
    return True

# --- 1. FETCH ANIME DATA ---
anime_context = ""
anime_results = collection.query(
    query_texts=["themes analysis symbolism"], 
    n_results=12, 
    where={"$and": [{"source": "anime"}, {"episode": {"$in": TARGET_EPISODES}}]}
)

if anime_results['documents']:
    for i, text in enumerate(anime_results['documents'][0]):
        # APPLY THE BOUNCER FILTER HERE
        if not is_clean(text): continue
        
        meta = anime_results['metadatas'][0][i]
        chef_notes = meta.get('chef_notes', 'N/A')
        
        # Double check the notes aren't poisoned too
        if not is_clean(chef_notes): 
            chef_notes = "[Analysis Redacted: Contained Arcane References]"
            
        anime_context += f"[Ep {meta['episode']}]: \"{text[:100]}...\"\n   AI Analysis: {chef_notes}\n\n"

# --- 2. FETCH MANGA DATA ---
manga_context = ""
manga_results = collection.query(
    query_texts=["themes analysis symbolism"],
    n_results=12, 
    where={"$and": [{"source": "manga"}, {"chapter": {"$in": TARGET_CHAPTERS}}]}
)

if manga_results['documents']:
    for i, text in enumerate(manga_results['documents'][0]):
        if not is_clean(text): continue
        
        meta = manga_results['metadatas'][0][i]
        manga_context += f"[Ch {meta.get('chapter')}]: \"{text[:150]}...\"\n"

# --- 3. THE BRAINSTORM ---
full_context = f"""
=== ANIME EVIDENCE ===
{anime_context}

=== MANGA EVIDENCE ===
{manga_context}
"""

print("Consulting the Strategist...")

# Instructions go LAST to ensure the model obeys them
final_prompt = f"""
I have the following data from Naruto.

=== RAW DATA ===
{full_context}
================

Based *strictly* on the data above, pitch 5 YouTube Video Ideas.

CRITICAL RULES:
1. **NO ARCANE:** Do not mention Vi, Jinx, Silco, or Arcane. If the data mentions them, ignore it. This is a NARUTO analysis only.
2. **NO SONGS:** Ignore any lyrics that might have slipped through.
3. **STAY GROUNDED:** Only use quotes that actually appear in the text above.

Format:
1. [Clickbaity Title]
   - Core Thesis: (Deep analysis)
   - Key Evidence: (Specific quote from the provided text)
"""

try:
    response = llm_client.chat.completions.create(
        model="local-model",
        messages=[
            {"role": "system", "content": "You are a Naruto Analysis Strategist."},
            {"role": "user", "content": final_prompt}
        ],
        temperature=0.7 
    )

    print("\n" + "="*40)
    print("GENERATED VIDEO IDEAS:")
    print("="*40)
    print(response.choices[0].message.content)
    print("="*40)

except Exception as e:
    print(f"\nError: {e}")