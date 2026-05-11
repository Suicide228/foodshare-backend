import random
import string
from fastapi_mail import ConnectionConfig, FastMail, MessageSchema, MessageType

# НАСТРОЙКИ GMAIL
conf = ConnectionConfig(
    MAIL_USERNAME = "prikiprik228@gmail.com",  # Твоя почта
    MAIL_PASSWORD = "fihz ddxr uuwl bgla", # ТОТ САМЫЙ КОД ИЗ 16 БУКВ
    MAIL_FROM = "prikiprik228@gmail.com",
    MAIL_PORT = 587,
    MAIL_SERVER = "smtp.gmail.com",
    MAIL_STARTTLS = True,
    MAIL_SSL_TLS = False,
    USE_CREDENTIALS = True,
    VALIDATE_CERTS = True
)

# Функция для генерации 4-значного кода
def generate_otp():
    return "".join(random.choices(string.digits, k=4))

# Функция отправки письма
async def send_verification_email(email_to: str, code: str):
    html = f"""
    <div style="font-family: sans-serif; background-color: #121212; color: white; padding: 20px; text-align: center;">
        <h2 style="color: #4CAF50;">FoodShare</h2>
        <p>Ваш код подтверждения для регистрации:</p>
        <h1 style="color: #9C27B0; letter-spacing: 5px;">{code}</h1>
        <p>Никому не сообщайте этот код.</p>
    </div>
    """

    message = MessageSchema(
        subject="Код подтверждения FoodShare",
        recipients=[email_to],
        body=html,
        subtype=MessageType.html
    )

    fm = FastMail(conf)
    await fm.send_message(message)
