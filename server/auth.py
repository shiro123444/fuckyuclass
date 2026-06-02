"""User identity middleware.

Priority: Cookie > X-User-Id header > 400 error.
The frontend writes a UUID to both localStorage and a Cookie.
Backend reads from Cookie for REST API, header fallback for WebSocket.
"""

from fastapi import Cookie, Header, HTTPException, Request


async def get_user_id(
    request: Request,
    x_user_id: str | None = Header(None, alias="X-User-Id"),
    ykt_uid: str | None = Cookie(None),
) -> str:
    """Extract user identity: Cookie first, header fallback."""
    uid = (ykt_uid or x_user_id or "").strip()
    if not uid:
        raise HTTPException(status_code=400, detail="User identity required (set Cookie or X-User-Id header)")
    return uid
