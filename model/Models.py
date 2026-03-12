from sqlalchemy import Column, String, Integer
from uuid import uuid4
from config.Database import Base

class User(Base):
    __tablename__ = "users"

    id = Column(String, primary_key=True, default=lambda: str(uuid4()))
    name = Column(String, index=True)
    email = Column(String, unique=True, index=True)
    age = Column(Integer)
    role = Column(String)
    status = Column(Integer)
    email_sent = Column(Integer)
    pass_email = Column(Integer)    