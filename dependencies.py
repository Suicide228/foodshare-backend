from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from sqlalchemy.orm import Session
from typing import Optional
from jose import jwt

from database import get_db
from models import User, Product, Reservation, UserRole
from config import SECRET_KEY, ALGORITHM


# ---------------------- НАСТРОЙКА JWT ----------------------
security = HTTPBearer(auto_error=False)


# ---------------------- ПОЛУЧЕНИЕ ТЕКУЩЕГО ПОЛЬЗОВАТЕЛЯ (ОБЯЗАТЕЛЬНО) ----------------------
def get_current_user(
    credentials: Optional[HTTPAuthorizationCredentials] = Depends(security),
    db: Session = Depends(get_db)
) -> User:
    """
    Обязательная авторизация. Возвращает объект User или выбрасывает 401.
    Использовать для эндпоинтов, которые требуют логина.
    """
    if credentials is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Необходима авторизация",
            headers={"WWW-Authenticate": "Bearer"},
        )
    
    token = credentials.credentials
    try:
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
        user_id: int = int(payload.get("sub"))
        role: str = payload.get("role")
        if user_id is None:
            raise HTTPException(status_code=401, detail="Невалидный токен")
    except jwt.PyJWTError:
        raise HTTPException(status_code=401, detail="Невалидный токен")
    
    # Получаем пользователя из БД
    user = db.query(User).filter(User.id == user_id).first()
    
    if not user:
        raise HTTPException(status_code=401, detail="Пользователь не найден")
    
    # Проверяем, что роль в токене совпадает с ролью в БД
    if user.role.value != role:
        raise HTTPException(status_code=401, detail="Невалидный токен")
    
    return user


# ---------------------- ПОЛУЧЕНИЕ ОПЦИОНАЛЬНОГО ПОЛЬЗОВАТЕЛЯ (ДЛЯ ГОСТЕЙ) ----------------------
def get_optional_user(
    credentials: Optional[HTTPAuthorizationCredentials] = Depends(security),
    db: Session = Depends(get_db)
) -> Optional[User]:
    """
    Необязательная авторизация. Возвращает User или None.
    Использовать для эндпоинтов, которые доступны и гостям, но для авторизованных дают больше данных.
    """
    if credentials is None:
        return None
    
    token = credentials.credentials
    try:
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
        user_id: int = int(payload.get("sub"))
        if user_id is None:
            return None
    except jwt.PyJWTError:
        return None
    
    user = db.query(User).filter(User.id == user_id).first()
    return user


# ---------------------- ПРОВЕРКА НА АДМИНИСТРАТОРА ----------------------
def get_current_admin(
    current_user: User = Depends(get_current_user)
) -> User:
    """
    Проверяет, что текущий пользователь - администратор.
    Использовать для админских эндпоинтов.
    """
    if current_user.role != UserRole.admin:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Доступ запрещён. Требуются права администратора."
        )
    return current_user


# ---------------------- ПРОВЕРКА ВЛАДЕЛЬЦА ПРОДУКТА ИЛИ АДМИНА ----------------------
def check_product_owner_or_admin(
    product_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
) -> Product:
    """
    Проверяет, что текущий пользователь - владелец продукта или администратор.
    Возвращает объект Product.
    Использовать для эндпоинтов редактирования/удаления продукта.
    """
    product = db.query(Product).filter(Product.id == product_id).first()
    
    if not product:
        raise HTTPException(status_code=404, detail="Продукт не найден")
    
    if product.owner_id != current_user.id and current_user.role != UserRole.admin:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Нет прав на это действие. Только владелец продукта или администратор."
        )
    
    return product


# ---------------------- ПРОВЕРКА ДОСТУПА К БРОНИРОВАНИЮ ----------------------
def check_reservation_access(
    reservation_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    Проверяет, что текущий пользователь имеет доступ к бронированию:
    - либо он получатель (taker)
    - либо он владелец продукта
    - либо он администратор
    Возвращает (reservation, product).
    """
    reservation = db.query(Reservation).filter(Reservation.id == reservation_id).first()
    
    if not reservation:
        raise HTTPException(status_code=404, detail="Бронирование не найдено")
    
    # Получаем продукт
    product = db.query(Product).filter(Product.id == reservation.product_id).first()
    
    if not product:
        raise HTTPException(status_code=404, detail="Продукт не найден")
    
    # Проверяем права
    is_taker = (reservation.taker_id == current_user.id)
    is_owner = (product.owner_id == current_user.id)
    is_admin = (current_user.role == UserRole.admin)
    
    if not (is_taker or is_owner or is_admin):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Нет доступа к этому бронированию"
        )
    
    return reservation, product


# ---------------------- ПРОВЕРКА, ЧТО ПОЛЬЗОВАТЕЛЬ ЗАПОЛНИЛ ПРОФИЛЬ ----------------------
def check_profile_completed(
    current_user: User = Depends(get_current_user)
) -> User:
    """
    Проверяет, что пользователь заполнил профиль (статус active).
    Использовать для эндпоинтов бронирования и создания продуктов.
    """
    if current_user.status != "active":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Сначала заполните профиль (никнейм и хотя бы одну соцсеть)"
        )
    return current_user


# ---------------------- ПРОВЕРКА, ЧТО ПОЛЬЗОВАТЕЛЬ НЕ ВЛАДЕЛЕЦ ПРОДУКТА ----------------------
def check_not_owner(
    product_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
) -> Product:
    """
    Проверяет, что пользователь НЕ является владельцем продукта.
    Использовать для эндпоинта бронирования (нельзя забронировать свой продукт).
    """
    product = db.query(Product).filter(Product.id == product_id).first()
    
    if not product:
        raise HTTPException(status_code=404, detail="Продукт не найден")
    
    if product.owner_id == current_user.id:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Нельзя забронировать свой собственный продукт"
        )
    
    return product

def get_current_user_from_token(token: str, db: Session):
    """Получение пользователя из токена"""
    from jose import jwt
    from config import SECRET_KEY, ALGORITHM
    
    try:
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
        user_id = int(payload.get("sub"))
        user = db.query(User).filter(User.id == user_id).first()
        return user
    except Exception as e:
        print(f"Ошибка декодирования токена: {e}")
        return None

def get_current_user_from_token(token: str, db: Session):
    """Получение пользователя из токена (без выбрасывания исключения)"""
    from jose import jwt
    from config import SECRET_KEY, ALGORITHM
    from models import User
    
    try:
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
        user_id = int(payload.get("sub"))
        user = db.query(User).filter(User.id == user_id).first()
        return user
    except Exception as e:
        print(f"⚠️ Ошибка декодирования токена: {e}")
        return None
