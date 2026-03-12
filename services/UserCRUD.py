import os
from dotenv import load_dotenv
from fastapi import FastAPI, HTTPException
from phi.tools import Toolkit
from config.Database import SessionLocal, engine
from model.Models import Base, User
from typing import Dict, Any, Optional
import json
import requests
from datetime import date
from uuid import uuid4

load_dotenv()

class UserCRUDFunctions(Toolkit):
    def __init__(self):
        super().__init__(name="user_crud_functions")
        self.db_session = SessionLocal
        self.register(self.create_user)
        self.register(self.get_user)
        self.register(self.update_user)
        self.register(self.delete_user)

    def create_user(self, name: str, email: str, age: int, role: str) -> str:
        from sqlalchemy.exc import IntegrityError
        try:
            print("Create User Called")
            db = self.db_session()
            if db.query(User).filter(User.email == email).first():
                db.close()
                return json.dumps({"message": f"User {name} already exists"})

            # Create new user in local DB
            new_user = User(id=str(uuid4()), name=name, email=email, age=age, role=role, status=1)
            db.add(new_user)
            try:
                db.commit()
            except IntegrityError:
                db.rollback()
                db.close()
                return json.dumps({"message": f"User {name} already exists"})
            db.close()
            return json.dumps({"message": f"User {name} created successfully."})

        except Exception as e:
            db.close()
            print("Exception:", e)
            return json.dumps({"error": f"Failed to create user: {str(e)}"})

    def get_user(self, email: str) -> str:
        try:
            print("Get User Called")
            db = self.db_session()
            user = db.query(User).filter(User.email == email).first()
            db.close()
            if not user:
                return json.dumps({"error": f"User with email {email} not found"})
            return json.dumps({
                "user": {
                    "id": user.id,
                    "name": user.name,
                    "email": user.email,
                    "age": user.age,
                    "role": user.role
                }
            })
        except Exception as e:
            db.close()
            return json.dumps({"error": f"Failed to fetch user: {str(e)}"})

    def update_user(self, email: str, name: Optional[str] = None, new_email: Optional[str] = None,
                    age: Optional[int] = None, role: Optional[str] = None) -> str:
        try:
            print("Update User Called")
            db = self.db_session()
            user = db.query(User).filter(User.email == email).first()
            if not user:
                db.close()
                return json.dumps({"error": f"User with email {email} not found"})
            if name:
                user.name = name
            if new_email:
                if db.query(User).filter(User.email == new_email).first():
                    db.close()
                    return json.dumps({"error": f"User with email {new_email} already exists"})
                user.email = new_email
            if age is not None:
                user.age = age
            if role:
                user.role = role
            db.commit()
            db.close()
            return json.dumps({
                "message": f"User with email {email} updated successfully",
            })
        except Exception as e:
            db.close()
            return json.dumps({"error": f"Failed to update user: {str(e)}"})

    def delete_user(self, email: str) -> str:
        db = SessionLocal()
        try:
            print("Delete User Called")
            user = db.query(User).filter(User.email == email).first()
            if not user:
                return json.dumps({"error": f"User with email {email} not found"})
            user.status = 0
            db.commit()
            return json.dumps({"message": f"User with email {email} deleted successfully"})
        except Exception as e:
            return json.dumps({"error": f"Failed to delete user: {str(e)}"})
        finally:
            db.close()

    @staticmethod
    def getAll_User() -> list:
        """Fetch all users"""
        db = SessionLocal()
        try:
            users = db.query(User).filter(User.status == 1).all()
            user_list = [
                {
                    "id": user.id,
                    "name": user.name,
                    "email": user.email,
                    "age": user.age,
                    "role": user.role
                }
                for user in users
            ]
            return user_list
        except Exception as e:
            return [{"error": f"Failed to fetch users: {str(e)}"}]
        finally:
            db.close()
