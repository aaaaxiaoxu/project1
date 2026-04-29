import jwt
import datetime
from django.conf import settings
from rest_framework import authentication, exceptions
from apps.users.models import User

def generate_jwt_token(user):
    access_payload = {
        'user_id': user.id,
        'username': user.username,
        'exp': datetime.datetime.utcnow() + settings.JWT['ACCESS_TOKEN_LIFETIME'],
        'type': 'access'
    }
    
    refresh_payload = {
        'user_id': user.id,
        'username': user.username,
        'exp': datetime.datetime.utcnow() + settings.JWT['REFRESH_TOKEN_LIFETIME'],
        'type': 'refresh'
    }
    
    access_token = jwt.encode(access_payload, settings.JWT['SECRET_KEY'], algorithm=settings.JWT['ALGORITHM'])
    refresh_token = jwt.encode(refresh_payload, settings.JWT['SECRET_KEY'], algorithm=settings.JWT['ALGORITHM'])
    
    return {
        'access_token': access_token,
        'refresh_token': refresh_token
    }

def decode_jwt_token(token):
    try:
        payload = jwt.decode(token, settings.JWT['SECRET_KEY'], algorithms=[settings.JWT['ALGORITHM']])
        return payload
    except jwt.ExpiredSignatureError:
        raise exceptions.AuthenticationFailed('Token已过期')
    except jwt.InvalidTokenError:
        raise exceptions.AuthenticationFailed('无效的Token')

class JWTAuthentication(authentication.BaseAuthentication):
    def authenticate(self, request):
        auth_header = request.META.get('HTTP_AUTHORIZATION')
        
        if not auth_header:
            return None
        
        try:
            auth_type, token = auth_header.split(' ')
            if auth_type.lower() != 'bearer':
                return None
        except ValueError:
            return None
        
        payload = decode_jwt_token(token)
        
        if payload.get('type') != 'access':
            raise exceptions.AuthenticationFailed('请使用access token')
        
        try:
            user = User.objects.get(id=payload['user_id'])
        except User.DoesNotExist:
            raise exceptions.AuthenticationFailed('用户不存在')
        
        if not user.is_active:
            raise exceptions.AuthenticationFailed('用户已被禁用')
        
        return (user, token)
