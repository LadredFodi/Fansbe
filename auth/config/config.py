from authlib.integrations.starlette_client import OAuth
from .settings import settings


oauth = OAuth()

oauth.register(
    name='google',
    client_id=settings.GOOGLE_CLIENT_ID,
    client_secret=settings.GOOGLE_CLIENT_SECRET,
    server_metadata_url='https://accounts.google.com/.well-known/openid-configuration',
    client_kwargs={'scope': 'openid email profile'}
)

oauth.register(
    name='x',
    client_id=settings.X_CLIENT_ID,
    client_secret=settings.X_CLIENT_SECRET,
    access_token_url='https://api.twitter.com/2/oauth2/token',
    authorize_url='https://twitter.com/i/oauth2/authorize',
    api_base_url='https://api.twitter.com/2/',
    client_kwargs={
        'scope': 'tweet.read users.read offline.access',
        'token_endpoint_auth_method': 'client_secret_post',
        'code_challenge_method': 'S256',
    },
)