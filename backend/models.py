import enum
from datetime import datetime
from typing import Optional

from sqlalchemy import (
    Column,
    Integer,
    String,
    DateTime,
    Boolean,
    ForeignKey,
    Float,
    Enum,
    Text,
    UniqueConstraint,
    Index,
)
from sqlalchemy.orm import relationship, backref
from sqlalchemy.ext.declarative import declarative_base

Base = declarative_base()


class UserRole(enum.Enum):
    DRIVER = "driver"
    PASSENGER = "passenger"
    ADMIN = "admin"


class PaymentStatus(enum.Enum):
    PENDING = "pending"
    COMPLETED = "completed"
    FAILED = "failed"
    REFUNDED = "refunded"


class NotificationType(enum.Enum):
    RIDE_CONFIRMATION = "ride_confirmation"
    RIDE_CANCELLATION = "ride_cancellation"
    REMINDER = "reminder"
    GENERAL = "general"


class User(Base):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True)
    email = Column(String(255), unique=True, nullable=False, index=True)
    hashed_password = Column(String(255), nullable=False)
    full_name = Column(String(255), nullable=False)
    phone_number = Column(String(20), unique=True, nullable=True)
    role = Column(Enum(UserRole), nullable=False, default=UserRole.PASSENGER)
    profile_picture_url = Column(String(512), nullable=True)
    preferences_smoking = Column(Boolean, default=False, nullable=False)
    preferences_music = Column(Boolean, default=True, nullable=False)
    preferences_pets = Column(Boolean, default=False, nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False)

    rides_driven = relationship("Ride", back_populates="driver", lazy="dynamic", cascade="all, delete-orphan")
    bookings = relationship("Booking", back_populates="passenger", lazy="dynamic", cascade="all, delete-orphan")
    ratings_given = relationship("Rating", back_populates="rater", foreign_keys="Rating.rater_id", lazy="dynamic", cascade="all, delete-orphan")
    ratings_received = relationship("Rating", back_populates="ratee", foreign_keys="Rating.ratee_id", lazy="dynamic", cascade="all, delete-orphan")
    payments = relationship("Payment", back_populates="user", lazy="dynamic", cascade="all, delete-orphan")
    notifications = relationship("Notification", back_populates="user", lazy="dynamic", cascade="all, delete-orphan")
    chats_sent = relationship("ChatMessage", back_populates="sender", lazy="dynamic", cascade="all, delete-orphan")

    def __repr__(self):
        return f"<User(id={self.id}, email={self.email}, role={self.role})>"


class Ride(Base):
    __tablename__ = "rides"
    __table_args__ = (
        Index("ix_rides_origin_destination_date", "origin", "destination", "date"),
    )

    id = Column(Integer, primary_key=True)
    driver_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    origin = Column(String(255), nullable=False, index=True)
    destination = Column(String(255), nullable=False, index=True)
    date = Column(DateTime, nullable=False, index=True)
    time = Column(DateTime, nullable=False)
    available_seats = Column(Integer, nullable=False)
    price_per_seat = Column(Float, nullable=False)
    smoking_allowed = Column(Boolean, default=False, nullable=False)
    music_allowed = Column(Boolean, default=True, nullable=False)
    pets_allowed = Column(Boolean, default=False, nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False)
    is_active = Column(Boolean, default=True, nullable=False)

    driver = relationship("User", back_populates="rides_driven")
    bookings = relationship("Booking", back_populates="ride", lazy="dynamic", cascade="all, delete-orphan")
    chats = relationship("ChatMessage", back_populates="ride", lazy="dynamic", cascade="all, delete-orphan")
    ratings = relationship("Rating", back_populates="ride", lazy="dynamic", cascade="all, delete-orphan")

    def __repr__(self):
        return f"<Ride(id={self.id}, origin={self.origin}, destination={self.destination}, date={self.date.date()}, driver_id={self.driver_id})>"


class BookingStatus(enum.Enum):
    PENDING = "pending"
    CONFIRMED = "confirmed"
    CANCELLED = "cancelled"
    COMPLETED = "completed"


class Booking(Base):
    __tablename__ = "bookings"
    __table_args__ = (
        UniqueConstraint("ride_id", "passenger_id", name="uq_ride_passenger"),
        Index("ix_bookings_ride_id_status", "ride_id", "status"),
    )

    id = Column(Integer, primary_key=True)
    ride_id = Column(Integer, ForeignKey("rides.id", ondelete="CASCADE"), nullable=False, index=True)
    passenger_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    seats_booked = Column(Integer, nullable=False)
    status = Column(Enum(BookingStatus), nullable=False, default=BookingStatus.PENDING)
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False)

    ride = relationship("Ride", back_populates="bookings")
    passenger = relationship("User", back_populates="bookings")

    def __repr__(self):
        return f"<Booking(id={self.id}, ride_id={self.ride_id}, passenger_id={self.passenger_id}, status={self.status})>"


class ChatMessage(Base):
    __tablename__ = "chat_messages"
    __table_args__ = (
        Index("ix_chat_messages_ride_id_created_at", "ride_id", "created_at"),
    )

    id = Column(Integer, primary_key=True)
    ride_id = Column(Integer, ForeignKey("rides.id", ondelete="CASCADE"), nullable=False, index=True)
    sender_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    message = Column(Text, nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)

    ride = relationship("Ride", back_populates="chats")
    sender = relationship("User", back_populates="chats_sent")

    def __repr__(self):
        return f"<ChatMessage(id={self.id}, ride_id={self.ride_id}, sender_id={self.sender_id}, created_at={self.created_at.isoformat()})>"


class RatingType(enum.Enum):
    DRIVER = "driver"
    PASSENGER = "passenger"


class Rating(Base):
    __tablename__ = "ratings"
    __table_args__ = (
        UniqueConstraint("rater_id", "ratee_id", "ride_id", name="uq_rater_ratee_ride"),
        Index("ix_ratings_ratee_id", "ratee_id"),
    )

    id = Column(Integer, primary_key=True)
    rater_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    ratee_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    ride_id = Column(Integer, ForeignKey("rides.id", ondelete="CASCADE"), nullable=False, index=True)
    rating = Column(Integer, nullable=False)  # 1 to 5 scale
    review = Column(Text, nullable=True)
    rating_type = Column(Enum(RatingType), nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)

    rater = relationship("User", back_populates="ratings_given", foreign_keys=[rater_id])
    ratee = relationship("User", back_populates="ratings_received", foreign_keys=[ratee_id])
    ride = relationship("Ride", back_populates="ratings")

    def __repr__(self):
        return f"<Rating(id={self.id}, rater_id={self.rater_id}, ratee_id={self.ratee_id}, rating={self.rating})>"


class Payment(Base):
    __tablename__ = "payments"
    __table_args__ = (
        Index("ix_payments_user_id_status", "user_id", "status"),
    )

    id = Column(Integer, primary_key=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="SET NULL"), nullable=True, index=True)
    booking_id = Column(Integer, ForeignKey("bookings.id", ondelete="SET NULL"), nullable=True, index=True)
    amount = Column(Float, nullable=False)
    currency = Column(String(10), nullable=False, default="USD")
    status = Column(Enum(PaymentStatus), nullable=False, default=PaymentStatus.PENDING)
    payment_method = Column(String(50), nullable=True)
    transaction_id = Column(String(255), unique=True, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False)

    user = relationship("User", back_populates="payments")
    booking = relationship("Booking")

    def __repr__(self):
        return f"<Payment(id={self.id}, user_id={self.user_id}, amount={self.amount}, status={self.status})>"


class Notification(Base):
    __tablename__ = "notifications"
    __table_args__ = (
        Index("ix_notifications_user_id_is_read", "user_id", "is_read"),
    )

    id = Column(Integer, primary_key=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    type = Column(Enum(NotificationType), nullable=False)
    title = Column(String(255), nullable=False)
    message = Column(Text, nullable=False)
    is_read = Column(Boolean, default=False, nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)

    user = relationship("User", back_populates="notifications")

    def __repr__(self):
        return f"<Notification(id={self.id}, user_id={self.user_id}, type={self.type}, is_read={self.is_read})>"