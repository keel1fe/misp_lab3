from sqlalchemy import Column, Integer, String, Date, ForeignKey
from sqlalchemy.orm import relationship
from database import Base


class User(Base):
    __tablename__ = "users"
    user_id = Column(Integer, primary_key=True, index=True)
    fio = Column(String, nullable=False)
    role = Column(String, default="Преподаватель")

    # Связь: один пользователь -> много уроков
    lessons = relationship("Lesson", back_populates="author")


class Lesson(Base):
    __tablename__ = "lessons"
    video_id = Column(Integer, primary_key=True, index=True)
    title = Column(String, nullable=False)
    description = Column(String, default="")
    course = Column(String, default="Без курса")
    video_url = Column(String, default="")
    views = Column(Integer, default=0)
    status = Column(String, default="Ожидает")
    date = Column(Date)

    # Внешний ключ
    user_id = Column(Integer, ForeignKey("users.user_id", ondelete="CASCADE"))

    # Связь: урок принадлежит пользователю
    author = relationship("User", back_populates="lessons")