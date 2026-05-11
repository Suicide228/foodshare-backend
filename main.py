from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from database import engine, SessionLocal, Base, init_db, check_db_connection
from auth import router as auth_router
from products import router as products_router
from admin import router as admin_router
from apscheduler.schedulers.background import BackgroundScheduler
from datetime import datetime
from sqlalchemy.orm import Session
from models import Product, ProductStatus
import atexit

app = FastAPI(title="FoodShare API", description="API для обмена продуктами", version="1.0.0")

# CORS настройки
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Подключение роутеров
app.include_router(auth_router)
app.include_router(products_router)
app.include_router(admin_router)

# Функция для очистки просроченных продуктов
def clean_expired_products():
    print(f"🔄 Запуск очистки просроченных продуктов... {datetime.now()}")
    db = SessionLocal()
    try:
        expired_products = db.query(Product).filter(
            Product.expiry_date < datetime.utcnow(),
            Product.status == ProductStatus.available
        ).all()
        
        for product in expired_products:
            product.status = ProductStatus.expired
            print(f"  ❌ Продукт '{product.name}' (ID: {product.id}) помечен как просроченный")
        
        db.commit()
        print(f"✅ Очистка завершена. Помечено просроченных: {len(expired_products)}")
    except Exception as e:
        print(f"❌ Ошибка при очистке: {e}")
        db.rollback()
    finally:
        db.close()

# Запуск фоновой задачи (каждый час)
scheduler = BackgroundScheduler()
scheduler.add_job(clean_expired_products, 'interval', hours=1)
scheduler.start()
atexit.register(lambda: scheduler.shutdown())

@app.on_event("startup")
async def startup_event():
    print("🚀 Запуск FoodShare API...")
    check_db_connection()
    init_db()
    print("✅ База данных готова")
    
    # Добавляем категории по умолчанию
    db = SessionLocal()
    try:
        from models import Category
        default_categories = [
            {"name": "Овощи", "description": "Свежие овощи"},
            {"name": "Фрукты", "description": "Сезонные фрукты"},
            {"name": "Мясо", "description": "Мясные продукты"},
            {"name": "Молочные", "description": "Молочные продукты"},
            {"name": "Хлеб", "description": "Хлебобулочные изделия"},
            {"name": "Напитки", "description": "Напитки и соки"},
            {"name": "Сладости", "description": "Кондитерские изделия"},
            {"name": "Консервы", "description": "Консервированные продукты"},
            {"name": "Другое", "description": "Прочие продукты"}
        ]
        
        for cat_data in default_categories:
            existing = db.query(Category).filter(Category.name == cat_data["name"]).first()
            if not existing:
                category = Category(name=cat_data["name"], description=cat_data["description"])
                db.add(category)
        db.commit()
        print("✅ Добавлены категории по умолчанию")
    except Exception as e:
        print(f"⚠️ Ошибка при инициализации категорий: {e}")
    finally:
        db.close()
    
    print("✅ Фоновая задача очистки запущена (каждый час)")
    print("🎉 FoodShare API готов к работе!")

@app.on_event("shutdown")
async def shutdown_event():
    print("👋 Остановка FoodShare API...")

@app.get("/")
def root():
    return {"message": "FoodShare API", "status": "running"}

@app.get("/health")
def health_check():
    return {"status": "healthy"}
