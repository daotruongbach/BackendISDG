# File: config/settings.py

import os
from pathlib import Path

# Build paths inside the project like this: BASE_DIR / 'subdir'.
BASE_DIR = Path(__file__).resolve().parent.parent

SECRET_KEY = 'django-insecure-change-me-please'
DEBUG = True
ALLOWED_HOSTS = ['*'] # Cho phép mọi máy truy cập (để test React Native)

INSTALLED_APPS = [
    'django.contrib.admin',
    'django.contrib.auth',
    'django.contrib.contenttypes',
    'django.contrib.sessions',
    'django.contrib.messages',
    'django.contrib.staticfiles',
    
    # Thư viện cài thêm
    'rest_framework',
    'corsheaders', 
    
    # App của bạn
    'store',

]

MIDDLEWARE = [
    'corsheaders.middleware.CorsMiddleware', # PHẢI ĐỂ DÒNG NÀY ĐẦU TIÊN
    'django.middleware.security.SecurityMiddleware',
    'django.contrib.sessions.middleware.SessionMiddleware',
    'django.middleware.common.CommonMiddleware',
    'django.middleware.csrf.CsrfViewMiddleware',
    'django.contrib.auth.middleware.AuthenticationMiddleware',
    'django.contrib.messages.middleware.MessageMiddleware',
    'django.middleware.clickjacking.XFrameOptionsMiddleware',
]

ROOT_URLCONF = 'config.urls'

TEMPLATES = [
    {
        'BACKEND': 'django.template.backends.django.DjangoTemplates',
        'DIRS': [],
        'APP_DIRS': True,  # ← Dòng này PHẢI có và = True
        'OPTIONS': {
            'context_processors': [
                'django.template.context_processors.debug',
                'django.template.context_processors.request',
                'django.contrib.auth.context_processors.auth',
                'django.contrib.messages.context_processors.messages',
            ],
        },
    },
]

WSGI_APPLICATION = 'config.wsgi.application'

# CẤU HÌNH DATABASE (Đã chỉnh Port 5433)
DATABASES = {
    'default': {
        'ENGINE': 'django.db.backends.postgresql',
        'NAME': 'isdg_db',      
        'USER': 'postgres',
        'PASSWORD': 'Admin@123',   # <--- NHẬP MẬT KHẨU CỦA BẠN VÀO ĐÂY
        'HOST': 'localhost',
        'PORT': '5433',         # Port của PostgreSQL 18
    }
}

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

STATIC_URL = 'static/'

# CẤU HÌNH MEDIA (Để lưu ảnh upload)
MEDIA_URL = '/media/'
MEDIA_ROOT = os.path.join(BASE_DIR, 'media')

DEFAULT_AUTO_FIELD = 'django.db.models.BigAutoField'

# CẤU HÌNH CORS (Cho phép React Native gọi API)
CORS_ALLOW_ALL_ORIGINS = True
# VNPay Configuration (Sandbox)
VNPAY_VERSION = "2.1.0"
VNPAY_TMN_CODE = "F73OB93A"
VNPAY_HASH_SECRET = "7Y1CE4O2JSU7NVUSLJEVXJUS5I5T0JPW"
VNPAY_URL = "https://sandbox.vnpayment.vn/paymentv2/vpcpay.html"
VNPAY_RETURN_URL = 'https://blackberry-involve-bathrooms-camps.trycloudflare.com/api/store/payments/return/'