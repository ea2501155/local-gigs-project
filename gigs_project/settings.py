import os
import sys
from pathlib import Path

from django.core.exceptions import ImproperlyConfigured


BASE_DIR = Path(__file__).resolve().parent.parent
env_file = BASE_DIR / '.env.gigs'
if env_file.is_file():
    from dotenv import load_dotenv

    load_dotenv(env_file)

DEBUG = os.environ.get('GIGS_DEBUG', 'true').lower() == 'true'
SECRET_KEY = os.environ.get('GIGS_SECRET_KEY')
if not SECRET_KEY:
    if not DEBUG:
        raise ImproperlyConfigured('Set GIGS_SECRET_KEY when GIGS_DEBUG is false.')
    SECRET_KEY = 'django-insecure-gigs-local-development'

ALLOWED_HOSTS = [
    host.strip()
    for host in os.environ.get('GIGS_ALLOWED_HOSTS', 'localhost,127.0.0.1,[::1]').split(',')
    if host.strip()
]

INSTALLED_APPS = [
    'directory_app',
    'django.contrib.admin',
    'django.contrib.auth',
    'django.contrib.contenttypes',
    'django.contrib.sessions',
    'django.contrib.messages',
    'django.contrib.staticfiles',
]

MIDDLEWARE = [
    'django.middleware.security.SecurityMiddleware',
    'django.contrib.sessions.middleware.SessionMiddleware',
    'django.middleware.common.CommonMiddleware',
    'django.middleware.csrf.CsrfViewMiddleware',
    'django.contrib.auth.middleware.AuthenticationMiddleware',
    'django.contrib.messages.middleware.MessageMiddleware',
    'django.middleware.clickjacking.XFrameOptionsMiddleware',
]

ROOT_URLCONF = 'gigs_project.urls'
TEMPLATES = [
    {
        'BACKEND': 'django.template.backends.django.DjangoTemplates',
        'DIRS': [BASE_DIR / 'templates'],
        'APP_DIRS': True,
        'OPTIONS': {
            'context_processors': [
                'django.template.context_processors.request',
                'django.contrib.auth.context_processors.auth',
                'django.contrib.messages.context_processors.messages',
            ],
        },
    },
]
WSGI_APPLICATION = 'gigs_project.wsgi.application'
ASGI_APPLICATION = 'gigs_project.asgi.application'


def postgres_database(url):
    from psycopg import ProgrammingError
    from psycopg.conninfo import conninfo_to_dict

    if not url.startswith(('postgresql://', 'postgres://')):
        raise ImproperlyConfigured('The Gigs database URL must be a PostgreSQL URL.')
    try:
        options = conninfo_to_dict(url)
    except ProgrammingError:
        raise ImproperlyConfigured('The Gigs PostgreSQL URL is invalid.') from None
    if not options.get('dbname'):
        raise ImproperlyConfigured('Include a database name in the Gigs PostgreSQL URL.')
    return {
        'ENGINE': 'django.db.backends.postgresql',
        'NAME': options.pop('dbname'),
        'USER': options.pop('user', ''),
        'PASSWORD': options.pop('password', ''),
        'HOST': options.pop('host', ''),
        'PORT': options.pop('port', ''),
        'OPTIONS': options,
    }


database_url = os.environ.get('GIGS_DATABASE_URL') or os.environ.get('GIGS_LOCAL_DATABASE_URL')
if 'test' in sys.argv[1:]:
    DATABASES = {'default': {'ENGINE': 'django.db.backends.sqlite3', 'NAME': ':memory:'}}
elif database_url:
    DATABASES = {'default': postgres_database(database_url)}
else:
    DATABASES = {'default': {'ENGINE': 'django.db.backends.sqlite3', 'NAME': BASE_DIR / 'gigs.sqlite3'}}

AUTH_PASSWORD_VALIDATORS = [
    {'NAME': 'django.contrib.auth.password_validation.UserAttributeSimilarityValidator'},
    {'NAME': 'django.contrib.auth.password_validation.MinimumLengthValidator'},
    {'NAME': 'django.contrib.auth.password_validation.CommonPasswordValidator'},
    {'NAME': 'django.contrib.auth.password_validation.NumericPasswordValidator'},
]

LANGUAGE_CODE = 'en-us'
TIME_ZONE = 'UTC'
USE_I18N = True
USE_TZ = True
DEFAULT_AUTO_FIELD = 'django.db.models.BigAutoField'
STATIC_URL = '/static/'
STATICFILES_DIRS = [BASE_DIR / 'static']
