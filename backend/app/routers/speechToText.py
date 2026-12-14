import os
import tempfile
from pathlib import Path

from fastapi import APIRouter, File, HTTPException, UploadFile

from app import config
from app.services import asrspeech

router = APIRouter(prefix="/api/speech", tags=["speech-to-text"])


@router.post("/transcribe")
def transcribe(file: UploadFile = File(...)):
    asr = asrspeech.get_asr()
    if asr is None:
        raise HTTPException(503, f"Modèle ASR non chargé : {asrspeech.last_error()}")

    suffix = Path(file.filename or "").suffix.lower() or ".wav"
    if suffix not in config.ALLOWED_EXT:
        raise HTTPException(400, f"Format non supporté : {suffix}")

    data = file.file.read()
    if not data:
        raise HTTPException(400, "Fichier vide")
    if len(data) > config.MAX_UPLOAD_MB * 1024 * 1024:
        raise HTTPException(413, f"Fichier trop gros (max {config.MAX_UPLOAD_MB} Mo)")

    with tempfile.NamedTemporaryFile(delete=False, suffix=suffix) as tmp:
        tmp.write(data)
        tmp_path = tmp.name
    try:
        return {"text": asr.predict(tmp_path)}
    except Exception as e:
        raise HTTPException(500, f"Échec de la transcription : {e}")
    finally:
        os.remove(tmp_path)