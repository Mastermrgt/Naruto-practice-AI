import chromadb
from openai import OpenAI

# --- CONFIGURATION ---
TARGET_EPISODES = ["91", "92"]
TARGET_CHAPTERS = ["159", "160", "161", "162", "163"]

# --- SETUP ---
db_client = chromadb.PersistentClient(path="./naruto_db")
collection = db_client.get_or_create_collection(name="naruto_knowledge")
llm_client = OpenAI(base_url="http://localhost:1234/v1", api_key="lm-studio", timeout=1200.0)

# --- LOAD RUBRIC (The Brain) ---
try:
    with open("analysis_rubric.txt", "r", encoding="utf-8") as f:
        rubric_text = f.read()
    print("✅ Analysis Rubric loaded.")
except FileNotFoundError:
    print("⚠️ Rubric file not found. Using default instructions.")
    rubric_text = "Analyze the themes and character motivations deeply."

print(f"--- Building Narrative Timeline for Episodes {TARGET_EPISODES} ---")

# --- 1. FETCH ANIME (Raw Text) ---
print("Fetching anime transcripts...")
anime_data = collection.get(
    where={"$and": [{"source": "anime"}, {"episode": {"$in": TARGET_EPISODES}}]}
)

timeline = []
for i in range(len(anime_data['ids'])):
    meta = anime_data['metadatas'][i]
    item = {
        "text": anime_data['documents'][i],
        "episode": int(meta.get('episode', 0)),
        "time": float(meta.get('timestamp', 0))
    }
    timeline.append(item)

# Sort: Episode -> Time
timeline.sort(key=lambda x: (x['episode'], x['time']))

anime_transcript = ""
current_ep = 0
for item in timeline:
    if len(item['text']) < 20: continue 
    
    if item['episode'] != current_ep:
        anime_transcript += f"\n=== EPISODE {item['episode']} ===\n"
        current_ep = item['episode']

    timestamp = f"{int(item['time'] // 60)}:{int(item['time'] % 60):02d}"
    anime_transcript += f"[{timestamp}] {item['text']}\n"

# --- 2. FETCH MANGA ---
print(f"Fetching Manga Chapters...")
manga_data = collection.get(
    where={"$and": [{"source": "manga"}, {"chapter": {"$in": TARGET_CHAPTERS}}]}
)

manga_items = []
for i in range(len(manga_data['ids'])):
    manga_items.append({
        "text": manga_data['documents'][i],
        "chapter": manga_data['metadatas'][i].get('chapter', '?')
    })

manga_items.sort(key=lambda x: x['chapter'])

manga_transcript = ""
current_ch = ""
for item in manga_items:
    if item['chapter'] != current_ch:
        manga_transcript += f"\n[Ch {item['chapter']}] "
        current_ch = item['chapter']
    manga_transcript += f"{item['text']} "

# --- 3. GENERATE SCRIPT ---
# We calculate tokens just to be safe
total_chars = len(anime_transcript) + len(manga_transcript) + len(rubric_text)
print(f"Total Payload: ~{total_chars // 4} tokens.")

system_prompt = (
    "You are a professional Anime Analyst. "
    "You MUST follow the specific methodology provided below to analyze the text. "
    "--- METHODOLOGY RUBRIC ---\n"
    f"{rubric_text}\n"
    "--------------------------\n"
)

user_prompt = f"""
Analyze the narrative arc of **Naruto Episodes {TARGET_EPISODES}**.

=== ANIME TRANSCRIPT (Chronological) ===
{anime_transcript}

=== MANGA SOURCE ===
{manga_transcript}

Task:
Write a chronological video script that breaks these episodes down into **3 Main Narrative Beats** (The Setup, The Struggle, The Climax).

CRITICAL RULE: You must use **EXACT QUOTES** from the provided transcript to prove your points. Do not summarize from memory.

For EACH Beat (Setup, Struggle, Climax), provide:
1. **The Scene:** Briefly describe what happens in the transcript.
2. **The "Schnee" Analysis:**
   - **Atomic Analysis:** Pick ONE significant line from the each narrative beat. Quote it. Then break it down into atomic parts.
   - **The Contrast:** Find a specific manga panel text from the "Manga Source" section. Quote it. Compare it to the Anime line. (e.g. "In the manga, the text says X, but the anime changed it to Y").

**Goal:** Prove you read the text. If you claim a difference exists, you must quote the text that proves it.
"""

print("Generating Narrative Analysis...")

try:
    response = llm_client.chat.completions.create(
        model="local-model",
        messages=[
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_prompt}
        ],
        temperature=0.7
    )

    print("\n" + "="*40)
    print(response.choices[0].message.content)
    print("="*40)

except Exception as e:
    print(f"Error: {e}")