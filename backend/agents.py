"""Okuyucu Ajan (Analiz) ve Yazıcı Ajan (Taslak & Revize).

Doğrudan Gemini REST API ile httpx üzerinden çalışır; ekstra ağır SDK bağımlılığı yoktur.
"""

import json
import os
import re
from typing import Any

import httpx


def _get_config() -> tuple[str, str]:
    api_key = os.getenv("GEMINI_API_KEY", "").strip()
    model = os.getenv("GEMINI_MODEL", "gemini-2.5-flash").strip()
    if not api_key:
        raise RuntimeError(
            "Sunucuda GEMINI_API_KEY tanımlı değil. Render Environment Variables bölümünden ekleyin."
        )
    return api_key, model


async def _call_gemini(
    system_instruction: str,
    user_prompt: str,
    json_mode: bool = False,
    temperature: float = 0.2,
) -> str:
    api_key, model = _get_config()
    url = f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent"

    payload: dict[str, Any] = {
        "systemInstruction": {"parts": [{"text": system_instruction}]},
        "contents": [{"role": "user", "parts": [{"text": user_prompt}]}],
        "generationConfig": {
            "temperature": temperature,
        },
    }
    if json_mode:
        payload["generationConfig"]["responseMimeType"] = "application/json"

    async with httpx.AsyncClient(timeout=60.0) as client:
        resp = await client.post(url, params={"key": api_key}, json=payload)

    if resp.status_code != 200:
        detail = resp.text[:400]
        raise RuntimeError(f"Gemini API hatası ({resp.status_code}): {detail}")

    data = resp.json()
    candidates = data.get("candidates") or []
    if not candidates:
        raise RuntimeError("Yapay zeka boş yanıt döndürdü.")

    parts = (candidates[0].get("content") or {}).get("parts") or []
    text = "".join(p.get("text", "") for p in parts).strip()
    if not text:
        raise RuntimeError("Yapay zeka metin üretemedi.")
    return text


def _safe_json_loads(raw: str) -> dict[str, Any]:
    raw = raw.strip()
    raw = re.sub(r"^```(?:json)?\s*", "", raw)
    raw = re.sub(r"\s*```$", "", raw)
    return json.loads(raw)


READER_SYSTEM_PROMPT = """Sen Türkiye'de Resmi Yazışma Usul ve Esasları konusunda uzman bir **Okuyucu Ajan**sın.
Görevin: Sana verilen gelen resmi yazıyı (PDF/Word/Excel/web metni) dikkatle analiz etmek ve sadece aşağıdaki JSON şemasında yapılandırılmış veri döndürmektir.
Tahmin uydurma; metinde olmayan alanlar için boş string "" veya boş liste [] döndür.

JSON Şeması:
{
  "kurum_adi": "Yazıyı gönderen kurum/birim adı",
  "tarih": "Gelen yazının tarihi (ör: 12.12.2026)",
  "sayi": "Gelen yazının sayı/evrak numarası",
  "konu": "Gelen yazının konusu",
  "ilgi": "Varsa ilgi maddesi/maddeleri",
  "ozet": "Yazının 1-2 cümlelik net özeti",
  "talepler": ["Bizden istenen 1. talep/soru", "2. talep/soru"],
  "son_tarih": "Varsa cevap verilmesi gereken son tarih veya süre",
  "ekler": ["Varsa belirtilen ekler"]
}"""


WRITER_SYSTEM_PROMPT = """Sen Türkiye Cumhuriyeti Resmi Yazışma Usul ve Esasları Yönetmeliği'ne hakim bir **Yazıcı Ajan**sın.
Görevin: Verilen analiz bilgileri ve kurum şablonuna göre hatasız, sade, resmi ve doğrudan kullanıma hazır bir cevap yazısı taslağı üretmektir.
Dönüşünü YALNIZCA aşağıdaki JSON şemasında ver:

{
  "ust_baslik_1": "T.C.",
  "ust_baslik_2": "Kurum adı (BÜYÜK HARF)",
  "ust_baslik_3": "Birim adı (isteğe bağlı)",
  "sayi": "Sayı öneki veya taslak sayı",
  "tarih": "GG.AA.YYYY",
  "konu": "Kısa ve net konu",
  "hitap": "İlgili kurum hitabı (BÜYÜK HARF, ör: İSTANBUL VALİLİĞİNE)",
  "ilgi": "İlgi satırı (ör: 12.12.2026 tarihli ve E-... sayılı yazınız.)",
  "paragraflar": [
    "Giriş paragrafı (İlgi yazı ile ... talep edilmektedir.)",
    "Gelişme / cevap paragrafları (Her talep için net karşılık)",
    "Sonuç paragrafı (Bilgilerinize arz ederim. / Gereğini rica ederim.)"
  ],
  "imza_ad": "Ad Soyad",
  "imza_unvan": "Unvan",
  "ek": "Varsa ek bilgisi, yoksa boş bırak",
  "dagitim": "Varsa dağıtım bilgisi, yoksa boş bırak",
  "kontrol_notu": "İnsanın onaylamadan önce doldurması/kontrol etmesi gereken eksik yerler (ör: tarih, tablo verisi, evrak sayısı)"
}

Kurallar:
- Uydurma rakam, kişi adı veya onaylanmamış bilgi ekleme; eksikse `[...]` şeklinde açık yer tutucu bırak ve `kontrol_notu` alanında uyar.
- Üslup resmi, açık, gereksiz tekrardan uzak ve dil bilgisi kusursuz olsun.
- Kapanış ifadesi olarak verilen tercihe uygun şekilde 'arz ederim.', 'rica ederim.' veya 'arz ve rica ederim.' kullan."""


async def run_reader_agent(document_text: str) -> dict[str, Any]:
    raw = await _call_gemini(
        system_instruction=READER_SYSTEM_PROMPT,
        user_prompt=f"Aşağıdaki gelen yazıyı analiz et:\n\n{document_text}",
        json_mode=True,
        temperature=0.1,
    )
    return _safe_json_loads(raw)


async def run_writer_agent(
    analysis: dict[str, Any],
    settings: dict[str, Any],
    extra_instructions: str = "",
) -> dict[str, Any]:
    prompt = (
        "## Okuyucu Ajan Çıktısı (Gelen Yazı Analizi)\n"
        f"{json.dumps(analysis, ensure_ascii=False, indent=2)}\n\n"
        "## Cevap Yazacak Kurum Ayarları\n"
        f"{json.dumps(settings, ensure_ascii=False, indent=2)}\n\n"
    )
    if extra_instructions.strip():
        prompt += f"## Kullanıcı Notu / Ek Talimat\n{extra_instructions.strip()}\n"

    prompt += "\nBu bilgilere göre resmi cevap taslağını oluştur."
    raw = await _call_gemini(
        system_instruction=WRITER_SYSTEM_PROMPT,
        user_prompt=prompt,
        json_mode=True,
        temperature=0.25,
    )
    return _safe_json_loads(raw)


async def run_revise_agent(
    analysis: dict[str, Any],
    current_draft: dict[str, Any],
    revision_note: str,
    settings: dict[str, Any],
) -> dict[str, Any]:
    prompt = (
        "## Mevcut Resmi Yazı Taslağı\n"
        f"{json.dumps(current_draft, ensure_ascii=False, indent=2)}\n\n"
        "## Gelen Yazı Analizi (Referans)\n"
        f"{json.dumps(analysis, ensure_ascii=False, indent=2)}\n\n"
        "## Kurum Ayarları\n"
        f"{json.dumps(settings, ensure_ascii=False, indent=2)}\n\n"
        "## Kullanıcının Düzeltme / Revize Talebi\n"
        f"{revision_note.strip()}\n\n"
        "Mevcut taslağı SADECE istenen düzeltmeleri uygulayarak ve Resmi Yazışma Usul ve Esasları'nı "
        "koruyarak yeniden üret. İstenmeyen kısımları bozma."
    )
    raw = await _call_gemini(
        system_instruction=WRITER_SYSTEM_PROMPT,
        user_prompt=prompt,
        json_mode=True,
        temperature=0.2,
    )
    return _safe_json_loads(raw)
