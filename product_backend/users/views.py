import base64
import hashlib
import logging
import secrets
import time
from functools import partial
from urllib.parse import urlencode

import requests
from django.conf import settings
from django.contrib.auth import get_user_model
from django.contrib.auth import login
from django.contrib.auth import logout
from django.db import IntegrityError
from django.db import transaction
from django.http import HttpRequest
from django.http import HttpResponse
from django.http import JsonResponse
from django.middleware.csrf import get_token
from django.shortcuts import redirect
from django.views.decorators.cache import never_cache
from django.views.decorators.csrf import ensure_csrf_cookie
from django.views.decorators.http import require_GET
from django.views.decorators.http import require_POST
from google.auth.exceptions import GoogleAuthError
from google.auth.exceptions import InvalidValue
from google.auth.transport.requests import Request
from google.oauth2 import id_token

from .models import ExternalIdentity
from .models import LoginAttempt
from .rate_limit import RateLimitUnavailableError
from .rate_limit import check_limit


ISSUER = 'https://accounts.google.com'
logger = logging.getLogger('auth')


@require_GET
def start(request: HttpRequest) -> HttpResponse:
    if not settings.GOOGLE_CLIENT_ID or not settings.GOOGLE_CLIENT_SECRET or not settings.GOOGLE_REDIRECT_URI:
        return HttpResponse(status=503)
    try:
        retry = check_limit('start-ip', request.META.get('REMOTE_ADDR', ''), 120)
        if retry:
            return HttpResponse(status=429, headers={'Retry-After': str(retry)})
        if not request.session.session_key:
            request.session.create()
        retry = check_limit('start-session', request.session.session_key or '', 10)
        if retry:
            return HttpResponse(status=429, headers={'Retry-After': str(retry)})
    except RateLimitUnavailableError:
        return HttpResponse(status=503)
    request.session['google_login_binding'] = secrets.token_urlsafe(32)
    request.session.save()
    session_key = request.session.session_key
    if session_key is None:
        return HttpResponse(status=503)
    state = secrets.token_urlsafe(32)
    nonce = secrets.token_urlsafe(32)
    verifier = secrets.token_urlsafe(64)
    challenge = base64.urlsafe_b64encode(hashlib.sha256(verifier.encode()).digest()).rstrip(b'=').decode()
    LoginAttempt.objects.filter(created_at__lt=time.time() - 600).delete()
    LoginAttempt.objects.create(state=state, session_key=session_key, nonce=nonce, verifier=verifier, created_at=time.time())
    params = {
        'client_id': settings.GOOGLE_CLIENT_ID,
        'redirect_uri': settings.GOOGLE_REDIRECT_URI,
        'response_type': 'code',
        'scope': 'openid',
        'state': state,
        'nonce': nonce,
        'code_challenge': challenge,
        'code_challenge_method': 'S256',
    }
    return redirect('https://accounts.google.com/o/oauth2/v2/auth?' + urlencode(params))


@require_GET
def callback(request: HttpRequest) -> HttpResponse:
    failure = settings.LOGIN_FAILURE_URL
    try:
        if check_limit('callback-ip', request.META.get('REMOTE_ADDR', ''), 120):
            return redirect(failure)
    except RateLimitUnavailableError:
        return HttpResponse(status=503)
    state = request.GET.get('state', '')
    if not request.session.get('google_login_binding'):
        logger.warning('Google sign-in rejected: initiating session unavailable')
        return redirect(failure)
    with transaction.atomic():
        attempt = LoginAttempt.objects.select_for_update().filter(state=state, session_key=request.session.session_key).first()
        if not attempt:
            logger.warning('Google sign-in rejected: invalid or consumed attempt')
            return redirect(failure)
        attempt.delete()
    if time.time() - attempt.created_at > 600 or not request.GET.get('code') or request.GET.get('error'):
        logger.warning('Google sign-in rejected: expired attempt or provider denial')
        return redirect(failure)
    try:
        response = requests.post(
            'https://oauth2.googleapis.com/token',
            data={
                'code': request.GET['code'],
                'client_id': settings.GOOGLE_CLIENT_ID,
                'client_secret': settings.GOOGLE_CLIENT_SECRET,
                'redirect_uri': settings.GOOGLE_REDIRECT_URI,
                'grant_type': 'authorization_code',
                'code_verifier': attempt.verifier,
            },
            timeout=10,
        )
        response.raise_for_status()
        claims = id_token.verify_oauth2_token(
            response.json()['id_token'], partial(Request(), timeout=10), settings.GOOGLE_CLIENT_ID, clock_skew_in_seconds=30
        )
        if claims.get('iss') not in (ISSUER, 'accounts.google.com') or claims.get('nonce') != attempt.nonce:
            logger.warning('Google sign-in rejected: issuer or nonce mismatch')
            return redirect(failure)
        subject = claims.get('sub')
        if not isinstance(subject, str) or not subject or len(subject) > 255:
            logger.warning('Google sign-in rejected: invalid subject')
            return redirect(failure)
        if check_limit('identity', f'{ISSUER}:{subject}', 20):
            return redirect(failure)
        identity = ExternalIdentity.objects.filter(issuer=ISSUER, subject=subject).select_related('user').first()
        if identity is None:
            try:
                with transaction.atomic():
                    user = get_user_model().objects.create_user(username=secrets.token_hex(24), password=None)
                    identity = ExternalIdentity.objects.create(user=user, issuer=ISSUER, subject=subject)
            except IntegrityError:
                identity = ExternalIdentity.objects.select_related('user').get(issuer=ISSUER, subject=subject)
        if not identity.user.is_active:
            logger.warning('Google sign-in rejected: inactive account')
            return redirect(failure)
        login(request, identity.user)
        return redirect(settings.LOGIN_SUCCESS_URL)
    except RateLimitUnavailableError:
        return HttpResponse(status=503)
    except requests.RequestException:
        logger.warning('Google sign-in failed: token exchange unavailable or rejected')
        return redirect(failure)
    except InvalidValue as exc:
        message = str(exc)
        if message.startswith('Token used too early'):
            reason = 'token issued in the future'
        elif message.startswith('Token expired'):
            reason = 'token expired'
        elif message.startswith('Token has wrong audience'):
            reason = 'audience mismatch'
        else:
            reason = 'invalid token value'
        logger.warning('Google sign-in failed: %s', reason)
        return redirect(failure)
    except GoogleAuthError as exc:
        logger.warning('Google sign-in failed: token verification unavailable or rejected (%s)', type(exc).__name__)
        return redirect(failure)
    except (ValueError, KeyError, TypeError):  # fmt: skip
        logger.warning('Google sign-in failed: invalid provider response or token')
        return redirect(failure)


@require_GET
def sign_in_page(request: HttpRequest) -> HttpResponse:
    return HttpResponse('Sign-in failed. <a href="/api/v1/auth/google/start/">Try again</a>.', content_type='text/html')


@ensure_csrf_cookie
@require_GET
def csrf(request: HttpRequest) -> HttpResponse:
    return HttpResponse(status=204, headers={'X-CSRFToken': get_token(request), 'Cache-Control': 'no-store'})


@require_POST
def sign_out(request: HttpRequest) -> HttpResponse:
    logout(request)
    return HttpResponse(status=204)


@never_cache
@require_GET
def me(request: HttpRequest) -> HttpResponse:
    if not request.user.is_authenticated or not request.user.is_active:
        return JsonResponse({'detail': 'Authentication required.'}, status=401)
    return JsonResponse({'id': str(request.user.pk), 'username': request.user.username})
