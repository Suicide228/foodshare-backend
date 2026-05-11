import os
from dotenv import load_dotenv

load_dotenv()

SECRET_KEY = os.getenv("SECRET_KEY")
ALGORITHM = os.getenv("ALGORITHM", "HS256")

# Проверка, что ключ существует
if not SECRET_KEY:
    raise ValueError("SECRET_KEY не задан в .env файле")
