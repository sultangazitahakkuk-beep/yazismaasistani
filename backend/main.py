"""Resmi Yazışma Asistanı — FastAPI Backend (Render Web Service uyumlu)."""

import os
from io import BytesIO
from typing import Any

from dotenv import load_dotenv
from fastapi import FastAPI, File, Form, HTTPException, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import StreamingResponse
from pydantic import BaseModel, Field

from agents import run_reader_agent, run_revise_agent, run_writer_agent
from docx_builder import build_official_docx
from parsers import extract_text_from_bytes

load_dotenv()

app = FastAPI(title="Resmi Yazışma Asistanı API", version="1.0.0")

origins_raw = os.getenv("ALLOWED_ORIGINS", "*").strip()
allowed_origins = ["*"] if origins_raw == "*" else [o.strip() for o in origins_raw.split(",") if o.strip()]

app.add_middleware(
    CORSMiddleware,
    allow_origins=allowed_origins,
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"],
)


class DraftRequest(BaseModel):
    analysis: dict[str, Any]
    settings: dict[str, Any] = Field(default_factory=dict)
    extra_instructions: str = ""


class ReviseRequest(BaseModel):
    analysis: dict[str, Any]
    current_draft: dict[str, Any]
    revision_note: str
    settings: dict[str, Any] = Field(default_factory=dict)


class ExportDocxRequest(BaseModel):
    draft: dict[str, Any]
    filename: str = "resmi_yazi_taslagi.docx"


@app.get("/health")
async def health():
    return {
        "status": "ok",
        "gemini_configured": bool(os.getenv("GEMINI_API_KEY", "").strip()),
        "model": os.getenv("GEMINI_MODEL", "gemini-2.5-flash"),
    }


@app.post("/api/analyze")
async def analyze_document(
    file: UploadFile | None = File(default=None),
    text: str = Form(default=""),
):
    """Okuyucu Ajan: Yüklenen dosya (PDF/DOCX/XLSX/TXT) veya metni analiz eder."""
    try:
        if file is not None and file.filename:
            raw_bytes = await file.read()
            if len(raw_bytes) > 15 * 1024 * 1024:
                raise HTTPException(status_code=400, detail="Dosya boyutu 15 MB sınırını aşıyor.")
            extracted_text = extract_text_from_bytes(file.filename, raw_bytes)
        elif text.strip():
            extracted_text = text.strip()
        else:
            raise HTTPException(status_code=400, detail="Lütfen bir dosya yükleyin veya metin girin.")

        analysis = await run_reader_agent(extracted_text)
        return {"ok": True, "analysis": analysis}
    except HTTPException:
        raise
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except Exception as exc:
        raise HTTPException(status_code=500, detail=str(exc)) from exc


@app.post("/api/draft")
async def generate_draft(payload: DraftRequest):
    """Yazıcı Ajan: Okuyucu analizine göre resmi cevap taslağı üretir."""
    try:
        draft = await run_writer_agent(
            analysis=payload.analysis,
            settings=payload.settings,
            extra_instructions=payload.extra_instructions,
        )
        return {"ok": True, "draft": draft}
    except Exception as exc:
        raise HTTPException(status_code=500, detail=str(exc)) from exc


@app.post("/api/revise")
async def revise_draft(payload: ReviseRequest):
    """Yazıcı Ajan: Kullanıcının düzeltme notuna göre mevcut taslağı revize eder."""
    if not payload.revision_note.strip():
        raise HTTPException(status_code=400, detail="Lütfen bir düzeltme notu yazın.")
    try:
        draft = await run_revise_agent(
            analysis=payload.analysis,
            current_draft=payload.current_draft,
            revision_note=payload.revision_note,
            settings=payload.settings,
        )
        return {"ok": True, "draft": draft}
    except Exception as exc:
        raise HTTPException(status_code=500, detail=str(exc)) from exc


@app.post("/api/export/docx")
async def export_docx(payload: ExportDocxRequest):
    """Onaylanan taslağı A4 Word (.docx) dosyası olarak döndürür."""
    try:
        docx_bytes = build_official_docx(payload.draft)
        safe_name = payload.filename.strip() or "resmi_yazi_taslagi.docx"
        if not safe_name.lower().endswith(".docx"):
            safe_name += ".docx"
        return StreamingResponse(
            BytesIO(docx_bytes),
            media_type="application/vnd.openxmlformats-officedocument.wordprocessingml.document",
            headers={"Content-Disposition": f'attachment; filename="{safe_name}"'},
        )
    except Exception as exc:
        raise HTTPException(status_code=500, detail=str(exc)) from exc
