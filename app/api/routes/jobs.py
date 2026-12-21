"""Tek iş merkezi ucu (Faz 12 E; `app/services/jobs.py`). Yalnız araştırmacı: hata metni ve kullanıcı adresi taşır."""
from __future__ import annotations

from fastapi import APIRouter

from app.auth.deps import RequireAdmin
from app.services import jobs

router = APIRouter(prefix="/jobs", tags=["jobs"])


@router.get("")
def list_jobs(user: RequireAdmin) -> dict:
    """Günlük ileri test işinin ve veri güncellemelerinin durumu ve geçmişi."""
    return jobs.overview()
