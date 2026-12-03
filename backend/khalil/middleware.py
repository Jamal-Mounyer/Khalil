from django.contrib.auth import get_user_model
from django.contrib.auth.models import AnonymousUser
from django.conf import settings
from channels.db import database_sync_to_async
from rest_framework_simplejwt.tokens import UntypedToken
from rest_framework_simplejwt.exceptions import InvalidToken, TokenError
from jwt import decode as jwt_decode
from urllib.parse import parse_qs


User_model = get_user_model()

@database_sync_to_async
def get_user(user_id):
    try: 
        return User_model.objects.get(id = user_id)
    
    except User_model.DoesNotExist:
        return AnonymousUser()
    

class JwtAuthMiddleware:
    def __init__(self, app):
        self.app = app

    async def __call__(self, scope, receive, send):
        query_string = scope["query_string"].decode()
        query_params = parse_qs(query_string)

        token = query_params.get("token", [None])[0]

        if token is None:
            scope["auth_error"] = "Authentication token is required."
            return await self.app(scope, receive, send)

        try:
            # validate token
            UntypedToken(token)

            # decode payload
            decoded_data = jwt_decode(
                token,
                settings.SECRET_KEY,
                algorithms=["HS256"]
            )

            user_id = decoded_data["user_id"]
            scope["user"] = await get_user(user_id)

        except (InvalidToken, TokenError, KeyError):
            scope["auth_error"] = "Invalid or expired token."

        return await self.app(scope, receive, send)
    