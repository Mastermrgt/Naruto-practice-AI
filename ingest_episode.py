import whisper
import chromadb
from openai import OpenAI
from vision import analyze_frame 
import os

# --- CONFIGURATION ---
VIDEO_PATH = r"C:\Overanalyzing_Naruto\Naruto Upscaled\Animekai\E91 Inheritance! The Necklace of Death!.mp4"
EPISODE_NUM = "91"
DB_PATH = "./naruto_db"

# --- TRIMMING (The "Anti-Poison" Filter) ---
# Open your video player and check the timestamps.
# 1. Skip the Intro? (Usually 1:30, so 90 seconds)
TRIM_START = 90  
# 2. Skip the Outro? (Check where the episode ends. E.g., 20 mins = 1200 seconds)
# Set to None if you want to go to the very end.
TRIM_END = 1260

# --- CLIENT SETUP ---
llm_client = OpenAI(base_url="http://localhost:1234/v1", api_key="lm-studio")
db_client = chromadb.PersistentClient(path=DB_PATH)
collection = db_client.get_or_create_collection(name="naruto_knowledge")

print("Loading Whisper...")
audio_model = whisper.load_model("medium", device="cpu")

def get_chef_analysis(text_chunk):
    try:
        with open("analysis_rubric.txt", "r", encoding="utf-8") as f:
            custom_methodology = f.read()
    except FileNotFoundError:
        custom_methodology = "Analyze the themes and character motivations."

    system_prompt = (
        "You are an elite Naruto Analyst using a specific methodology.\n"
        "--- YOUR INSTRUCTIONS ---\n"
        f"{custom_methodology}\n"
        "-------------------------\n"
        "Apply these rules to the following dialogue.\n"
        "Output Format: Tags: [Tag1, Tag2] | Analysis: [Deep Analysis]"
    )

    try:
        response = llm_client.chat.completions.create(
            model="local-model", 
            messages=[
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": text_chunk}
            ],
            temperature=0.3
        )
        return response.choices[0].message.content
    except Exception as e:
        return f"Error analyzing: {e}"

# --- MAIN LOOP ---
print(f"Transcribing {VIDEO_PATH}...")
# Force English to avoid 'Anime Language Confusion'
result = audio_model.transcribe(VIDEO_PATH, language="en")

print(f"Starting Deep Analysis (Skipping 0-{TRIM_START}s and everything after {TRIM_END}s)...")

for segment in result['segments']:
    text = segment['text']
    start_time = segment['start']
    
    # --- TRIMMING LOGIC ---
    # 1. If we are before the Intro ends, SKIP
    if start_time < TRIM_START:
        continue
        
    # 2. If we are past the Episode end, STOP COMPLETELY
    if TRIM_END and start_time > TRIM_END:
        print(f"Reached cutoff time ({TRIM_END}s). Stopping ingestion.")
        break
    # ----------------------

    if len(text) < 15: continue
    
    # The Chef works here
    rich_metadata = get_chef_analysis(text)
    
    should_check_vision = int(start_time) % 10 == 0 
    
    visual_description = "N/A"
    if should_check_vision:
        print(f"Looking at frame at {start_time}s...")
        visual_description = analyze_frame(VIDEO_PATH, start_time)
    
    collection.add(
        documents=[text],
        metadatas=[{
            "source": "anime",
            "episode": EPISODE_NUM,
            "timestamp": str(start_time),
            "chef_notes": rich_metadata,
            "visuals": visual_description
        }],
        ids=[f"ep{EPISODE_NUM}_{start_time}"]
    )
    print(f"Saved {start_time:.2f}s: {text[:30]}...")

print("Ingestion Complete!")