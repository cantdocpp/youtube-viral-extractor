from fastapi import FastAPI
from pydantic import BaseModel
from faster_whisper import WhisperModel
import os
import subprocess

app = FastAPI()

# Load the model into memory on startup (using base model, optimized for CPU)
model = WhisperModel("base", device="cpu", compute_type="int8")

def format_time(seconds):
    hours = int(seconds // 3600)
    minutes = int((seconds % 3600) // 60)
    secs = seconds % 60
    return f"{hours:02}:{minutes:02}:{secs:06.3f}"

# --- PHASE 2: AUDIO TRANSCRIPTION ---
@app.get("/process")
def process_audio(video_id: str, language: str = None):
    audio_path = f"/workspace/{video_id}.mp3"
    vtt_path = f"/workspace/{video_id}.vtt"
    
    if not os.path.exists(audio_path):
        return {"error": f"File not found: {audio_path}"}

    # Transcribe the audio using faster-whisper
    segments, info = model.transcribe(audio_path, beam_size=5, language=language)
    
    # Write the standard WebVTT format
    with open(vtt_path, "w", encoding="utf-8") as f:
        f.write("WEBVTT\n\n")
        for segment in segments:
            start = format_time(segment.start)
            end = format_time(segment.end)
            f.write(f"{start} --> {end}\n{segment.text.strip()}\n\n")
            
    return {"status": "success", "file": vtt_path, "language": info.language}

# --- PHASE 5: AUTO-EDITOR ENDPOINT ---

# Define what data we expect n8n to send us
class AutoEditRequest(BaseModel):
    videoId: str
    clip_number: int

@app.post("/auto-edit")
def run_auto_editor(data: AutoEditRequest):
    input_file = f"/workspace/{data.videoId}_viral_{data.clip_number}.mp4"
    output_file = f"/workspace/{data.videoId}_final_{data.clip_number}.mp4"
    
    # Safety check
    if not os.path.exists(input_file):
        return {"status": "error", "message": f"Input video not found: {input_file}"}
    
    # The exact command we tried to run in n8n
    command = [
        "auto-editor", input_file, 
        "--margin", "0.1sec", 
        "--export", "default", 
        "-o", output_file
    ]
    
    try:
        # Run the command and capture any errors it spits out
        process = subprocess.run(command, check=True, capture_output=True, text=True)
        return {"status": "success", "file": output_file}
        
    except subprocess.CalledProcessError as e:
        # If auto-editor fails, this grabs the exact error message so you can see it in n8n
        return {"status": "error", "message": e.stderr or str(e)}