import numpy as np
import io
import torch
import scipy.io.wavfile
from fastapi import FastAPI
from fastapi.responses import StreamingResponse
from pydantic import BaseModel
from transformers import VitsModel, AutoTokenizer

app = FastAPI()

print("Loading Meta MMS Armenian model...")
model = VitsModel.from_pretrained('facebook/mms-tts-hyw')
tokenizer = AutoTokenizer.from_pretrained('facebook/mms-tts-hyw')
model.eval()
print("Model loaded!")

class TTSRequest(BaseModel):
    model: str = "mms-armenian"
    input: str
    voice: str = "default"
    response_format: str = "wav"

@app.post("/v1/audio/speech")
async def text_to_speech(request: TTSRequest):
    inputs = tokenizer(request.input, return_tensors="pt")
    
    with torch.no_grad():
        output = model(**inputs).waveform
    
    audio = output.squeeze().numpy()
    audio_int16 = (np.clip(audio, -1.0, 1.0) * 32767).astype(np.int16)
    
    buf = io.BytesIO()
    scipy.io.wavfile.write(buf, rate=model.config.sampling_rate, data=audio_int16)
    buf.seek(0)
    
    return StreamingResponse(buf, media_type="audio/wav")

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8880)