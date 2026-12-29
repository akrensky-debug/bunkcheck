"""GET /api/v1/admin/overview: what has come in. Read-only, for accounts marked admin in Supabase.

Anyone else, signed in or not, gets the same 404 a missing page would give. Not on the MCP
server or the Activity API. Kept out of the public route list (/docs, /openapi.json).
"""

from __future__ import annotations

from typing import Any

from fastapi import APIRouter, Depends, HTTPException

from campfinder.auth import optional_user
from campfinder.services import admin as service

router = APIRouter()


async def required_admin(user_id: str | None = Depends(optional_user)) -> str:
    if not service.is_admin(user_id):
        raise HTTPException(status_code=404, detail="Not Found")
    return str(user_id)


@router.get("/admin/overview", include_in_schema=False)
async def overview(_admin: str = Depends(required_admin)) -> dict[str, Any]:
    return service.overview()
