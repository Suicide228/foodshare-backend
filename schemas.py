from pydantic import BaseModel
from typing import Optional, List
from datetime import datetime

class UserRegisterRequest(BaseModel):
    username: str
    email: str
    password: str

class UserLoginRequest(BaseModel):
    email: str
    password: str

class TokenResponse(BaseModel):
    access_token: str
    token_type: str
    user_id: int
    role: str

class MessageResponse(BaseModel):
    message: str
    details: Optional[str] = None

class VerifyCodeRequest(BaseModel):
    email: str
    code: str

class SocialLinkCreate(BaseModel):
    platform: str
    url: str
    is_primary: bool = False

class UserProfileCreate(BaseModel):
    nickname: str
    full_name: Optional[str] = None
    phone: Optional[str] = None
    city: Optional[str] = None
    avatar_url: Optional[str] = None
    social_links: Optional[List[SocialLinkCreate]] = []

class SocialLinkResponse(BaseModel):
    id: int
    user_id: int
    platform: str
    url: str
    is_primary: bool

class UserProfileResponse(BaseModel):
    id: int
    user_id: int
    nickname: str
    full_name: Optional[str] = None
    phone: Optional[str] = None
    city: Optional[str] = None
    avatar_url: Optional[str] = None
    social_links: List[SocialLinkResponse] = []

class UserResponse(BaseModel):
    id: int
    email: str
    role: str
    status: str
    created_at: datetime
    profile: Optional[UserProfileResponse] = None

class ProductCategory(BaseModel):
    id: int
    name: str

class CategoryCreate(BaseModel):
    name: str
    description: Optional[str] = None
    parent_id: Optional[int] = None

class CategoryResponse(BaseModel):
    id: int
    name: str
    description: Optional[str] = None
    parent_id: Optional[int] = None
    created_at: datetime

class ProductResponse(BaseModel):
    id: int
    name: str
    description: Optional[str] = None
    quantity: int
    category_id: int
    latitude: Optional[float] = None
    longitude: Optional[float] = None
    manufacture_date: Optional[datetime] = None
    expiry_date: Optional[datetime] = None
    image_url: Optional[str] = None
    contact_info: Optional[str] = None
    owner_id: int
    status: str
    created_at: datetime
    updated_at: datetime
    category: Optional[ProductCategory] = None
    owner_nickname: Optional[str] = None
    owner_city: Optional[str] = None
    owner_contact: Optional[str] = None

class ProductPublic(BaseModel):
    id: int
    name: str
    quantity: int
    image_url: Optional[str] = None
    expiry_date: Optional[datetime] = None
    status: str
    owner_nickname: Optional[str] = None
    owner_city: Optional[str] = None
    contact_info: Optional[str] = None

class ProductDetail(BaseModel):
    id: int
    name: str
    description: Optional[str] = None
    quantity: int
    category_id: int
    latitude: Optional[float] = None
    longitude: Optional[float] = None
    manufacture_date: Optional[datetime] = None
    expiry_date: Optional[datetime] = None
    image_url: Optional[str] = None
    contact_info: Optional[str] = None
    owner_id: int
    status: str
    created_at: datetime
    updated_at: datetime
    category: Optional[ProductCategory] = None
    owner_nickname: Optional[str] = None
    owner_full_name: Optional[str] = None
    owner_phone: Optional[str] = None
    owner_city: Optional[str] = None
    owner_avatar: Optional[str] = None
    social_links: Optional[List[SocialLinkResponse]] = []

class ProductCreate(BaseModel):
    name: str
    description: Optional[str] = None
    quantity: int = 1
    category_id: int
    latitude: Optional[float] = None
    longitude: Optional[float] = None
    manufacture_date: Optional[datetime] = None
    expiry_date: Optional[datetime] = None
    image_url: Optional[str] = None
    contact_info: Optional[str] = None

class ProductUpdate(BaseModel):
    name: Optional[str] = None
    description: Optional[str] = None
    quantity: Optional[int] = None
    category_id: Optional[int] = None
    latitude: Optional[float] = None
    longitude: Optional[float] = None
    manufacture_date: Optional[datetime] = None
    expiry_date: Optional[datetime] = None
    image_url: Optional[str] = None
    contact_info: Optional[str] = None
    status: Optional[str] = None

class ReservationCreate(BaseModel):
    product_id: int

class ReservationResponse(BaseModel):
    id: int
    product_id: int
    product_name: str
    taker_id: int
    taker_nickname: Optional[str] = None
    status: str
    taker_confirmed: bool
    owner_confirmed: bool
    taken_at: Optional[datetime] = None
    confirmed_by_owner_at: Optional[datetime] = None
    created_at: datetime

class GenericResponse(BaseModel):
    message: str
    details: Optional[str] = None
