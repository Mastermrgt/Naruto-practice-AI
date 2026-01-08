import pypdf
from openai import OpenAI

# CONFIGURATION
PDF_PATH = r"D:\My Methodology of Analysis.pdf" # UPDATE THIS - Replace with your actual PDF path
OUTPUT_FILE = "analysis_rubric.txt"

# Connect to LM Studio
client = OpenAI(base_url="http://localhost:1234/v1", api_key="lm-studio")

def extract_text_from_pdf(pdf_path):
    print("Reading PDF...")
    reader = pypdf.PdfReader(pdf_path)
    text = ""
    for page in reader.pages:
        text += page.extract_text() + "\n"
    return text

full_transcript = extract_text_from_pdf(PDF_PATH)

print("Extracting methodology (this may take a minute)...")

# We ask the AI to convert the transcript into a SYSTEM PROMPT
extraction_prompt = """
You are an expert Prompt Engineer. 
Read the following transcript from a video essayist. 
Extract their specific methodology, analytical framework, and unique terminology.
Convert this into a set of 5-7 concise INSTRUCTIONS for an AI to follow.
Do not summarize the video. Write the RULES for how to analyze like this person.

Format the output like this:
1. [Rule Name]: [Instruction]
2. [Rule Name]: [Instruction]
"""

response = client.chat.completions.create(
    model="local-model",
    messages=[
        {"role": "system", "content": extraction_prompt},
        {"role": "user", "content": f"Transcript:\n{full_transcript[:30000]}"} # Limit text to avoid overflow
    ],
    temperature=0.1 # Low temp = precise extraction
)

rubric = response.choices[0].message.content

with open(OUTPUT_FILE, "w", encoding="utf-8") as f:
    f.write(rubric)

print(f"Success! Rubric saved to {OUTPUT_FILE}")
print("Check the file and tweak it if necessary.")