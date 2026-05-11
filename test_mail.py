import asyncio
from mailer import send_verification_email

async def main():
    print("Пробую отправить письмо...")
    try:
        # Впиши свою почту, чтобы проверить получение
        await send_verification_email("redfox6756@gmail.com", "7777")
        print("Письмо улетело! Проверяй почту.")
    except Exception as e:
        print(f"Ошибка при отправке: {e}")

if __name__ == "__main__":
    asyncio.run(main())
