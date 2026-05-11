from fastapi import APIRouter, Depends, HTTPException, status, Request
from sqlalchemy.orm import Session
from sqlalchemy import and_, or_
from datetime import datetime, timezone, timedelta
from typing import List, Optional
from jose import jwt

from database import get_db
from models import Product, User, Category, Reservation, ProductStatus, ReservationStatus, SocialLink, UserProfile
from schemas import (
    ProductCreate, ProductUpdate, ProductPublic, ProductDetail,
    ReservationResponse, ReservationCreate, MessageResponse
)
from config import SECRET_KEY, ALGORITHM

router = APIRouter(prefix="/products", tags=["Продукты"])

# ==================== ВСПОМОГАТЕЛЬНАЯ ФУНКЦИЯ ====================
def get_current_user_from_token(token: str, db: Session):
    """Получение пользователя из токена (без выбрасывания исключения)"""
    try:
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
        user_id = int(payload.get("sub"))
        user = db.query(User).filter(User.id == user_id).first()
        return user
    except Exception as e:
        print(f"⚠️ Ошибка декодирования токена: {e}")
        return None

# ==================== ПОЛУЧЕНИЕ СПИСКА ПРОДУКТОВ ====================

@router.get("/", response_model=List[ProductPublic])
def get_all_products(
    request: Request,
    category: Optional[int] = None,
    search: Optional[str] = None,
    db: Session = Depends(get_db)
):
    """Получение всех доступных продуктов (для ленты сообщества)"""
    token = request.headers.get("Authorization", "").replace("Bearer ", "")
    
    query = db.query(Product).filter(Product.status == ProductStatus.available)
    
    if category:
        query = query.filter(Product.category_id == category)
    
    if search:
        query = query.filter(
            or_(
                Product.name.ilike(f"%{search}%"),
                Product.description.ilike(f"%{search}%")
            )
        )
    
    products = query.order_by(Product.created_at.desc()).all()
    
    result = []
    for product in products:
        owner_profile = db.query(UserProfile).filter(UserProfile.user_id == product.owner_id).first()
        social_links = db.query(SocialLink).filter(SocialLink.user_id == product.owner_id).all()
        
        contact_info = None
        if social_links:
            primary = next((s for s in social_links if s.is_primary), social_links[0])
            contact_info = f"{primary.platform}: {primary.url}"
        
        result.append({
            "id": product.id,
            "name": product.name,
            "quantity": product.quantity,
            "image_url": product.image_url,
            "expiry_date": product.expiry_date,
            "status": product.status.value,
            "owner_nickname": owner_profile.nickname if owner_profile else None,
            "owner_city": owner_profile.city if owner_profile else None,
            "contact_info": contact_info
        })
    
    return result

@router.get("/my", response_model=List[ProductDetail])
def get_my_products(
    request: Request,
    db: Session = Depends(get_db)
):
    """Получение продуктов текущего пользователя"""
    token = request.headers.get("Authorization", "").replace("Bearer ", "")
    if not token:
        raise HTTPException(status_code=401, detail="Токен не предоставлен")
    
    user = get_current_user_from_token(token, db)
    if not user:
        raise HTTPException(status_code=401, detail="Невалидный токен")
    
    products = db.query(Product).filter(Product.owner_id == user.id).order_by(Product.created_at.desc()).all()
    
    result = []
    for product in products:
        category = db.query(Category).filter(Category.id == product.category_id).first()
        owner_profile = db.query(UserProfile).filter(UserProfile.user_id == product.owner_id).first()
        social_links = db.query(SocialLink).filter(SocialLink.user_id == product.owner_id).all()
        
        result.append({
            "id": product.id,
            "name": product.name,
            "description": product.description,
            "quantity": product.quantity,
            "category_id": product.category_id,
            "latitude": product.latitude,
            "longitude": product.longitude,
            "manufacture_date": product.manufacture_date,
            "expiry_date": product.expiry_date,
            "image_url": product.image_url,
            "contact_info": product.contact_info,
            "owner_id": product.owner_id,
            "status": product.status.value,
            "created_at": product.created_at,
            "updated_at": product.updated_at,
            "category": {"id": category.id, "name": category.name} if category else None,
            "owner_nickname": owner_profile.nickname if owner_profile else None,
            "owner_full_name": owner_profile.full_name if owner_profile else None,
            "owner_phone": owner_profile.phone if owner_profile else None,
            "owner_city": owner_profile.city if owner_profile else None,
            "owner_avatar": owner_profile.avatar_url,
            "social_links": [
                {"id": s.id, "user_id": s.user_id, "platform": s.platform, "url": s.url, "is_primary": s.is_primary}
                for s in social_links
            ]
        })
    
    return result

# ==================== CRUD ПРОДУКТОВ ====================

@router.get("/{product_id}", response_model=ProductDetail)
def get_product_by_id(
    product_id: int,
    request: Request,
    db: Session = Depends(get_db)
):
    """Получение продукта по ID"""
    product = db.query(Product).filter(Product.id == product_id).first()
    if not product:
        raise HTTPException(status_code=404, detail="Продукт не найден")
    
    category = db.query(Category).filter(Category.id == product.category_id).first()
    owner_profile = db.query(UserProfile).filter(UserProfile.user_id == product.owner_id).first()
    social_links = db.query(SocialLink).filter(SocialLink.user_id == product.owner_id).all()
    
    return {
        "id": product.id,
        "name": product.name,
        "description": product.description,
        "quantity": product.quantity,
        "category_id": product.category_id,
        "latitude": product.latitude,
        "longitude": product.longitude,
        "manufacture_date": product.manufacture_date,
        "expiry_date": product.expiry_date,
        "image_url": product.image_url,
        "contact_info": product.contact_info,
        "owner_id": product.owner_id,
        "status": product.status.value,
        "created_at": product.created_at,
        "updated_at": product.updated_at,
        "category": {"id": category.id, "name": category.name} if category else None,
        "owner_nickname": owner_profile.nickname if owner_profile else None,
        "owner_full_name": owner_profile.full_name if owner_profile else None,
        "owner_phone": owner_profile.phone if owner_profile else None,
        "owner_city": owner_profile.city if owner_profile else None,
        "owner_avatar": owner_profile.avatar_url,
        "social_links": [
            {"id": s.id, "user_id": s.user_id, "platform": s.platform, "url": s.url, "is_primary": s.is_primary}
            for s in social_links
        ]
    }

@router.post("/", response_model=ProductDetail)
def create_product(
    product_data: ProductCreate,
    request: Request,
    db: Session = Depends(get_db)
):
    """Создание нового продукта"""
    token = request.headers.get("Authorization", "").replace("Bearer ", "")
    if not token:
        raise HTTPException(status_code=401, detail="Токен не предоставлен")
    
    user = get_current_user_from_token(token, db)
    if not user:
        raise HTTPException(status_code=401, detail="Невалидный токен")
    
    category = db.query(Category).filter(Category.id == product_data.category_id).first()
    if not category:
        raise HTTPException(status_code=400, detail="Категория не найдена")
    
    new_product = Product(
        name=product_data.name,
        description=product_data.description,
        quantity=product_data.quantity,
        category_id=product_data.category_id,
        latitude=product_data.latitude,
        longitude=product_data.longitude,
        manufacture_date=product_data.manufacture_date,
        expiry_date=product_data.expiry_date,
        image_url=product_data.image_url,
        contact_info=product_data.contact_info,
        owner_id=user.id,
        status=ProductStatus.available
    )
    
    db.add(new_product)
    db.commit()
    db.refresh(new_product)
    
    owner_profile = db.query(UserProfile).filter(UserProfile.user_id == user.id).first()
    social_links = db.query(SocialLink).filter(SocialLink.user_id == user.id).all()
    
    return {
        "id": new_product.id,
        "name": new_product.name,
        "description": new_product.description,
        "quantity": new_product.quantity,
        "category_id": new_product.category_id,
        "latitude": new_product.latitude,
        "longitude": new_product.longitude,
        "manufacture_date": new_product.manufacture_date,
        "expiry_date": new_product.expiry_date,
        "image_url": new_product.image_url,
        "contact_info": new_product.contact_info,
        "owner_id": new_product.owner_id,
        "status": new_product.status.value,
        "created_at": new_product.created_at,
        "updated_at": new_product.updated_at,
        "category": {"id": category.id, "name": category.name},
        "owner_nickname": owner_profile.nickname if owner_profile else None,
        "owner_full_name": owner_profile.full_name if owner_profile else None,
        "owner_phone": owner_profile.phone if owner_profile else None,
        "owner_city": owner_profile.city if owner_profile else None,
        "owner_avatar": owner_profile.avatar_url,
        "social_links": [
            {"id": s.id, "user_id": s.user_id, "platform": s.platform, "url": s.url, "is_primary": s.is_primary}
            for s in social_links
        ]
    }

@router.put("/{product_id}", response_model=ProductDetail)
def update_product(
    product_id: int,
    product_data: ProductUpdate,
    request: Request,
    db: Session = Depends(get_db)
):
    """Обновление продукта (только если не забронирован)"""
    token = request.headers.get("Authorization", "").replace("Bearer ", "")
    if not token:
        raise HTTPException(status_code=401, detail="Токен не предоставлен")
    
    user = get_current_user_from_token(token, db)
    if not user:
        raise HTTPException(status_code=401, detail="Невалидный токен")
    
    product = db.query(Product).filter(Product.id == product_id).first()
    if not product:
        raise HTTPException(status_code=404, detail="Продукт не найден")
    
    if product.owner_id != user.id:
        raise HTTPException(status_code=403, detail="Нет прав на редактирование")
    
    # Проверка: нельзя редактировать забронированный продукт
    if product.status != ProductStatus.available:
        raise HTTPException(
            status_code=400, 
            detail="Нельзя редактировать забронированный продукт"
        )
    
    if product_data.name is not None:
        product.name = product_data.name
    if product_data.description is not None:
        product.description = product_data.description
    if product_data.quantity is not None:
        product.quantity = product_data.quantity
    if product_data.category_id is not None:
        category = db.query(Category).filter(Category.id == product_data.category_id).first()
        if not category:
            raise HTTPException(status_code=400, detail="Категория не найдена")
        product.category_id = product_data.category_id
    if product_data.latitude is not None:
        product.latitude = product_data.latitude
    if product_data.longitude is not None:
        product.longitude = product_data.longitude
    if product_data.manufacture_date is not None:
        product.manufacture_date = product_data.manufacture_date
    if product_data.expiry_date is not None:
        product.expiry_date = product_data.expiry_date
    if product_data.image_url is not None:
        product.image_url = product_data.image_url
    if product_data.contact_info is not None:
        product.contact_info = product_data.contact_info
    
    db.commit()
    db.refresh(product)
    
    category = db.query(Category).filter(Category.id == product.category_id).first()
    owner_profile = db.query(UserProfile).filter(UserProfile.user_id == product.owner_id).first()
    social_links = db.query(SocialLink).filter(SocialLink.user_id == product.owner_id).all()
    
    return {
        "id": product.id,
        "name": product.name,
        "description": product.description,
        "quantity": product.quantity,
        "category_id": product.category_id,
        "latitude": product.latitude,
        "longitude": product.longitude,
        "manufacture_date": product.manufacture_date,
        "expiry_date": product.expiry_date,
        "image_url": product.image_url,
        "contact_info": product.contact_info,
        "owner_id": product.owner_id,
        "status": product.status.value,
        "created_at": product.created_at,
        "updated_at": product.updated_at,
        "category": {"id": category.id, "name": category.name} if category else None,
        "owner_nickname": owner_profile.nickname if owner_profile else None,
        "owner_full_name": owner_profile.full_name if owner_profile else None,
        "owner_phone": owner_profile.phone if owner_profile else None,
        "owner_city": owner_profile.city if owner_profile else None,
        "owner_avatar": owner_profile.avatar_url,
        "social_links": [
            {"id": s.id, "user_id": s.user_id, "platform": s.platform, "url": s.url, "is_primary": s.is_primary}
            for s in social_links
        ]
    }

@router.delete("/{product_id}", response_model=MessageResponse)
def delete_product(
    product_id: int,
    request: Request,
    db: Session = Depends(get_db)
):
    """Удаление продукта (только если не забронирован)"""
    token = request.headers.get("Authorization", "").replace("Bearer ", "")
    if not token:
        raise HTTPException(status_code=401, detail="Токен не предоставлен")
    
    user = get_current_user_from_token(token, db)
    if not user:
        raise HTTPException(status_code=401, detail="Невалидный токен")
    
    product = db.query(Product).filter(Product.id == product_id).first()
    if not product:
        raise HTTPException(status_code=404, detail="Продукт не найден")
    
    if product.owner_id != user.id:
        raise HTTPException(status_code=403, detail="Нет прав на удаление")
    
    # Проверка: нельзя удалить забронированный продукт
    if product.status != ProductStatus.available:
        raise HTTPException(
            status_code=400, 
            detail="Нельзя удалить забронированный продукт"
        )
    
    db.delete(product)
    db.commit()
    
    return MessageResponse(message="Продукт удалён")

# ==================== БРОНИРОВАНИЯ ====================

@router.post("/{product_id}/reserve", response_model=ReservationResponse)
def reserve_product(
    product_id: int,
    request: Request,
    db: Session = Depends(get_db)
):
    """Бронирование продукта"""
    token = request.headers.get("Authorization", "").replace("Bearer ", "")
    if not token:
        raise HTTPException(status_code=401, detail="Токен не предоставлен")
    
    user = get_current_user_from_token(token, db)
    if not user:
        raise HTTPException(status_code=401, detail="Невалидный токен")
    
    product = db.query(Product).filter(Product.id == product_id).first()
    if not product:
        raise HTTPException(status_code=404, detail="Продукт не найден")
    
    if product.owner_id == user.id:
        raise HTTPException(status_code=400, detail="Нельзя забронировать свой продукт")
    
    if product.status != ProductStatus.available:
        raise HTTPException(status_code=400, detail="Продукт уже недоступен")
    
    existing_reservation = db.query(Reservation).filter(
        Reservation.product_id == product_id,
        Reservation.status.in_([ReservationStatus.pending, ReservationStatus.taken])
    ).first()
    
    if existing_reservation:
        raise HTTPException(status_code=400, detail="Продукт уже забронирован")
    
    product.status = ProductStatus.reserved
    db.commit()
    
    reservation = Reservation(
        product_id=product_id,
        taker_id=user.id,
        status=ReservationStatus.pending
    )
    db.add(reservation)
    db.commit()
    db.refresh(reservation)
    
    taker_profile = db.query(UserProfile).filter(UserProfile.user_id == user.id).first()
    
    return {
        "id": reservation.id,
        "product_id": product.id,
        "product_name": product.name,
        "taker_id": user.id,
        "taker_nickname": taker_profile.nickname if taker_profile else None,
        "status": reservation.status.value,
        "taker_confirmed": reservation.taker_confirmed,
        "owner_confirmed": reservation.owner_confirmed,
        "taken_at": reservation.taken_at,
        "confirmed_by_owner_at": reservation.confirmed_by_owner_at,
        "created_at": reservation.created_at
    }

@router.get("/reservations/my", response_model=List[ReservationResponse])
def get_my_reservations(
    request: Request,
    db: Session = Depends(get_db)
):
    """Получение моих бронирований (как получателя)"""
    token = request.headers.get("Authorization", "").replace("Bearer ", "")
    if not token:
        raise HTTPException(status_code=401, detail="Токен не предоставлен")
    
    user = get_current_user_from_token(token, db)
    if not user:
        raise HTTPException(status_code=401, detail="Невалидный токен")
    
    reservations = db.query(Reservation).filter(
        Reservation.taker_id == user.id
    ).order_by(Reservation.created_at.desc()).all()
    
    result = []
    for r in reservations:
        product = db.query(Product).filter(Product.id == r.product_id).first()
        result.append({
            "id": r.id,
            "product_id": r.product_id,
            "product_name": product.name if product else "Неизвестно",
            "taker_id": r.taker_id,
            "taker_nickname": None,
            "status": r.status.value,
            "taker_confirmed": r.taker_confirmed,
            "owner_confirmed": r.owner_confirmed,
            "taken_at": r.taken_at,
            "confirmed_by_owner_at": r.confirmed_by_owner_at,
            "created_at": r.created_at
        })
    
    return result

@router.get("/reservations/for-my-products", response_model=List[ReservationResponse])
def get_reservations_for_my_products(
    request: Request,
    db: Session = Depends(get_db)
):
    """Получение бронирований на мои продукты (как владельца)"""
    token = request.headers.get("Authorization", "").replace("Bearer ", "")
    if not token:
        raise HTTPException(status_code=401, detail="Токен не предоставлен")
    
    user = get_current_user_from_token(token, db)
    if not user:
        raise HTTPException(status_code=401, detail="Невалидный токен")
    
    my_product_ids = [p.id for p in db.query(Product.id).filter(Product.owner_id == user.id).all()]
    
    reservations = db.query(Reservation).filter(
        Reservation.product_id.in_(my_product_ids)
    ).order_by(Reservation.created_at.desc()).all()
    
    result = []
    for r in reservations:
        product = db.query(Product).filter(Product.id == r.product_id).first()
        taker_profile = db.query(UserProfile).filter(UserProfile.user_id == r.taker_id).first()
        result.append({
            "id": r.id,
            "product_id": r.product_id,
            "product_name": product.name if product else "Неизвестно",
            "taker_id": r.taker_id,
            "taker_nickname": taker_profile.nickname if taker_profile else None,
            "status": r.status.value,
            "taker_confirmed": r.taker_confirmed,
            "owner_confirmed": r.owner_confirmed,
            "taken_at": r.taken_at,
            "confirmed_by_owner_at": r.confirmed_by_owner_at,
            "created_at": r.created_at
        })
    
    return result

@router.post("/reservations/{reservation_id}/confirm-take", response_model=MessageResponse)
def confirm_take(
    reservation_id: int,
    request: Request,
    db: Session = Depends(get_db)
):
    """Подтверждение получения продукта (получателем)"""
    token = request.headers.get("Authorization", "").replace("Bearer ", "")
    if not token:
        raise HTTPException(status_code=401, detail="Токен не предоставлен")
    
    user = get_current_user_from_token(token, db)
    if not user:
        raise HTTPException(status_code=401, detail="Невалидный токен")
    
    reservation = db.query(Reservation).filter(Reservation.id == reservation_id).first()
    if not reservation:
        raise HTTPException(status_code=404, detail="Бронирование не найдено")
    
    if reservation.taker_id != user.id:
        raise HTTPException(status_code=403, detail="Нет прав")
    
    if reservation.taker_confirmed:
        raise HTTPException(status_code=400, detail="Уже подтверждено")
    
    reservation.taker_confirmed = True
    reservation.taken_at = datetime.utcnow()
    reservation.status = ReservationStatus.taken
    
    db.commit()
    
    return MessageResponse(message="Подтверждение получено. Ожидайте подтверждения владельца.")

@router.post("/reservations/{reservation_id}/confirm-owner", response_model=MessageResponse)
def confirm_owner(
    reservation_id: int,
    request: Request,
    db: Session = Depends(get_db)
):
    """Подтверждение выдачи продукта (владельцем)"""
    token = request.headers.get("Authorization", "").replace("Bearer ", "")
    if not token:
        raise HTTPException(status_code=401, detail="Токен не предоставлен")
    
    user = get_current_user_from_token(token, db)
    if not user:
        raise HTTPException(status_code=401, detail="Невалидный токен")
    
    reservation = db.query(Reservation).filter(Reservation.id == reservation_id).first()
    if not reservation:
        raise HTTPException(status_code=404, detail="Бронирование не найдено")
    
    product = db.query(Product).filter(Product.id == reservation.product_id).first()
    if not product or product.owner_id != user.id:
        raise HTTPException(status_code=403, detail="Нет прав")
    
    if reservation.owner_confirmed:
        raise HTTPException(status_code=400, detail="Уже подтверждено")
    
    reservation.owner_confirmed = True
    reservation.confirmed_by_owner_at = datetime.utcnow()
    reservation.status = ReservationStatus.completed
    
    db.commit()
    
    return MessageResponse(message="Сделка завершена!")

@router.post("/reservations/{reservation_id}/reject", response_model=MessageResponse)
def reject_reservation(
    reservation_id: int,
    request: Request,
    db: Session = Depends(get_db)
):
    """Отклонение бронирования (владельцем)"""
    token = request.headers.get("Authorization", "").replace("Bearer ", "")
    if not token:
        raise HTTPException(status_code=401, detail="Токен не предоставлен")
    
    user = get_current_user_from_token(token, db)
    if not user:
        raise HTTPException(status_code=401, detail="Невалидный токен")
    
    reservation = db.query(Reservation).filter(Reservation.id == reservation_id).first()
    if not reservation:
        raise HTTPException(status_code=404, detail="Бронирование не найдено")
    
    product = db.query(Product).filter(Product.id == reservation.product_id).first()
    if not product or product.owner_id != user.id:
        raise HTTPException(status_code=403, detail="Нет прав")
    
    if reservation.status != ReservationStatus.pending:
        raise HTTPException(status_code=400, detail="Нельзя отклонить на этом этапе")
    
    reservation.status = ReservationStatus.rejected
    product.status = ProductStatus.available
    
    db.commit()
    
    return MessageResponse(message="Бронирование отклонено")

@router.delete("/reservations/{reservation_id}")
def cancel_reservation(
    reservation_id: int,
    request: Request,
    db: Session = Depends(get_db)
):
    """Отмена бронирования (получателем)"""
    token = request.headers.get("Authorization", "").replace("Bearer ", "")
    if not token:
        raise HTTPException(status_code=401, detail="Токен не предоставлен")
    
    user = get_current_user_from_token(token, db)
    if not user:
        raise HTTPException(status_code=401, detail="Невалидный токен")
    
    reservation = db.query(Reservation).filter(Reservation.id == reservation_id).first()
    if not reservation:
        raise HTTPException(status_code=404, detail="Бронирование не найдено")
    
    if reservation.taker_id != user.id:
        raise HTTPException(status_code=403, detail="Нет прав")
    
    if reservation.status != ReservationStatus.pending:
        raise HTTPException(status_code=400, detail="Нельзя отменить на этом этапе")
    
    reservation.status = ReservationStatus.cancelled
    product = db.query(Product).filter(Product.id == reservation.product_id).first()
    if product:
        product.status = ProductStatus.available
    
    db.commit()
    
    return MessageResponse(message="Бронирование отменено")
