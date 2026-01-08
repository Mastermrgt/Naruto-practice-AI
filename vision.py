import torch
from transformers import AutoModelForCausalLM, AutoTokenizer
from PIL import Image
import cv2

# Global variables to hold the model in memory so we don't reload it constantly
_model = None
_tokenizer = None

def load_vision_model():
    """Loads Moondream2 into VRAM (only ~3GB)."""
    global _model, _tokenizer
    if _model is None:
        print("Loading Vision Model (Moondream)...")
        model_id = "vikhyatk/moondream2"
        revision = "2024-08-26" # Pinning a stable version
        
        _model = AutoModelForCausalLM.from_pretrained(
            model_id, 
            trust_remote_code=True, 
            revision=revision
        ).to("cpu") # Send to your RTX 5070
        
        _tokenizer = AutoTokenizer.from_pretrained(model_id, revision=revision)
    return _model, _tokenizer

def analyze_frame(video_path, timestamp_seconds):
    """
    Grabs a single frame from the video at the specific time 
    and asks the AI to describe it.
    """
    model, tokenizer = load_vision_model()
    
    # 1. Use OpenCV to grab the exact frame
    cap = cv2.VideoCapture(video_path)
    # Convert seconds to millisecond position
    cap.set(cv2.CAP_PROP_POS_MSEC, timestamp_seconds * 1000)
    success, frame = cap.read()
    cap.release()
    
    if not success:
        return "Error: Could not read frame."

    # 2. Convert to format AI can read (BGR -> RGB -> PIL)
    image = Image.fromarray(cv2.cvtColor(frame, cv2.COLOR_BGR2RGB))

    # 3. Ask the AI
    enc_image = model.encode_image(image)
    description = model.answer_question(enc_image, "Describe this anime scene briefly.", tokenizer)
    
    return description