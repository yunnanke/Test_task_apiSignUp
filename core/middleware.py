from __future__ import annotations

from django.utils import timezone

from .models import UserSession


class CustomAuthMiddleware:
    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        request.user = None
        request.session_record = None

        token = self._extract_token(request)
        if token:
            session = (
                UserSession.objects.select_related("user", "user__role")
                .filter(token=token, is_active=True, expires_at__gt=timezone.now())
                .first()
            )
            if session and session.user.is_active:
                request.user = session.user
                request.session_record = session

        return self.get_response(request)

    @staticmethod
    def _extract_token(request) -> str | None:
        auth_header = request.headers.get("Authorization", "")
        if auth_header.startswith("Bearer "):
            return auth_header.removeprefix("Bearer ").strip()
        return request.COOKIES.get("sessionid")
