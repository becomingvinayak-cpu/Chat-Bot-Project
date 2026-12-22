import sqlite3

from fastapi import (FastAPI, HTTPException, Request, Response, Depends, status)
from fastapi.middleware.cors import CORSMiddleware

from slowapi import Limiter
from slowapi.util import get_remote_address
from slowapi.errors import RateLimitExceeded
from slowapi import _rate_limit_exceeded_handler

from pydantic import BaseModel, Field, field_validator, EmailStr

from ai import ask_gemini

from security import (hash_password, verify_password, generate_session_token, hash_session_token)

from database.operations import (
    create_user, get_user_by_email, create_session, get_session_by_token_hash, delete_session, get_user_by_id,
    create_conversation, save_message, get_message, get_conversations, delete_conversation, get_conversation_by_id
    )

from datetime import datetime, timedelta, timezone


app = FastAPI()


app.add_middleware(
     CORSMiddleware,
     allow_origins=[
          "http://127.0.0.1:5500",
          "http://localhost:5500"
     ],
     allow_credentials=True,
     allow_methods=["*"],
     allow_headers=["*"],
)


# // Registration Request Model

class RegisterRequest(BaseModel):

    username: str = Field(min_length = 1, max_length = 50)
    email: EmailStr
    password: str = Field(min_length = 8, max_length = 128)

    @field_validator("username")
    @classmethod

    def validate_username(cls, value):

        value = value.strip()

        if not value:
            raise ValueError("Username cannot be empty.")

        return value


    @field_validator("email")
    @classmethod

    def normalize_email(cls, value):

        return str(value).lower()


    @field_validator("password")
    @classmethod

    def validate_password(cls, value):

        if not value.strip():
            raise ValueError("Password cannot be empty.")

        return value


# Registration Response Model

class RegisterResponse(BaseModel):

    user_id: int
    username: str
    email: str
    status: str


@app.post(
    "/register",
    response_model= RegisterResponse,
     status_code = status.HTTP_201_CREATED
    )

def register(request: RegisterRequest):

    # Check whether the email already exists
    
    existing_user =  get_user_by_email(request.email)

    if existing_user:
        raise HTTPException(
            status_code = 409,
            detail = "An account with this email already exists."
        )


    # Hash the Password

    password_hash = hash_password(request.password)


    # Save the new user

    try:
        user_id = create_user(
            username = request.username,
            email = request.email,
            password_hash = password_hash
        )

    except sqlite3.IntegrityError:
        raise HTTPException(
            status_code = 409,
            detail = "An account with this email already exists."
        )


    # Return the response

    return{
        "user_id": user_id,
        "username": request.username,
        "email": request.email,
        "status": "Registration successful"
    }


# Login Request Model

class LoginRequest(BaseModel):

    email: EmailStr
    password: str = Field(min_length = 8, max_length = 128)

    @field_validator("email")
    @classmethod
    def normalize_email(cls,value):
        return str(value).lower()


# Login Response Model

class LoginResponse(BaseModel):

    user_id: int
    username: str
    email: str
    status: str
    
# Ping Flooding Prevention

limiter = Limiter(key_func = get_remote_address)

app.state.limiter = limiter

app.add_exception_handler(
    RateLimitExceeded,
    _rate_limit_exceeded_handler
)

@app.get("/ping")
@limiter.limit("10/minute")
async def ping(request: Request):
    return  {"status": "alive"}


# Login Endpoint

@app.post(
    "/login",
    response_model = LoginResponse
)

@limiter.limit("5/minutes")
def login(
    request: Request,
    credentials: LoginRequest,
    response: Response
):

    # 1. Find the registered user by email

    user = get_user_by_email(credentials.email)

    if user is None:
        raise HTTPException(
            status_code = 401,
            detail = "Invalid email or password."
        )

    # 2. Verify the password

    if not verify_password(
        credentials.password,
        user["password_hash"]
    ):
        raise HTTPException(
            status_code = 401,
            detail = "Invalid email or password."
        )

    # 3. Generate a session token
     
    token = generate_session_token()

    # 4. Hash the token before database storage

    token_hash = hash_session_token(token)

    # 5. Set session expiry to 7 days

    expires_at = (
        datetime.now(timezone.utc) + timedelta(days = 7)
    ).isoformat(timespec = "seconds")

    # 6. Save the session

    create_session(
        user["id"],
        token_hash,
        expires_at
    )
    print("LOGIN SESSION HASH:", token_hash[:12])
    # 7. Send the original token through an HttpOnly cookie

    response.set_cookie(
        key = "session_token",
        value = token,
        httponly = True,
        secure = False,
        samesite = "lax",
        max_age = 7 * 24 * 60 * 60,
        path = "/"
    )

    # 8. Return account information

    return {
        "user_id": user["id"],
        "username": user["username"],
        "email": user["email"],
        "status": "Login Successful"
    }


# Authentication Dependency 

def get_current_user(request: Request):

    # 1. Retrieve session token from browser cookie

    token = request.cookies.get("session_token")

    if not token:
        raise HTTPException(
            status_code = 401,
            detail = "Authentication required."
        )

    # 2. Hash the received token

    token_hash = hash_session_token(token)

    # 3. Find the session in the database

    session = get_session_by_token_hash(token_hash)

    if session is None:
        raise HTTPException(
            status_code = 401,
            detail = "Invalid or expired session."
        )

    # 4. Check session expiry

    expires_at = datetime.fromisoformat(session["expires_at"])

    if expires_at.tzinfo is None:
        expires_at = expires_at.replace(tzinfo = timezone.utc)

    if expires_at <= datetime.now(timezone.utc):

        delete_session(token_hash)

        raise HTTPException(
            status_code = 401,
            detail = "Session has expired. Please log in again."
        )

    # 5. Retrieve the associated user

    user = get_user_by_id(session["user_id"])

    if user is None:
        raise HTTPException(
            status_code = 401,
            detail = "User account not found."
        )

    return user

@app.get("/me")
def get_my_profile(
    current_user = Depends(get_current_user)
):

    return{
        "user_id": current_user["id"],
        "username": current_user["username"],
        "email": current_user["email"],
        "status": "Authenticated Successfully"
    }

class ChatRequest(BaseModel):

    conversation_id: int = Field(gt = 0)
    message: str = Field(min_length=2, max_length = 2000)

    @field_validator("message")
    @classmethod
    def validate_message(cls, value):

        value = value.strip()

        if not value:
            raise ValueError("Message can't be empty or whitespace only.")

        return value

class ChatResponse(BaseModel):
    response: str
    status: str

@app.post("/chat", response_model = ChatResponse)
def chat(request: ChatRequest, current_user = Depends(get_current_user)):

    # 1. Verify conversation ownership

    conversation = get_conversation_by_id(
        request.conversation_id,
        current_user["id"]
    )   

    if conversation is None:
        raise HTTPException(
            status_code = 404,
            detail = "Conversation not found."
        )

    # 2. Retrieve previous conversation messages

    previous_messages = get_message(request.conversation_id)

    history = [
        {
            "role": message["role"],
            "content": message["content"],
        }
        for message in previous_messages
    ]

    # 3. Add the new user message to the AI context

    history.append({
        "role": "user",
        "content": request.message
    })

    # 4. Generate the AI response

    try:

        answer = ask_gemini(history)

    except Exception as e:

        print("Gemini Server Error:", e)

        raise HTTPException(
            status_code = 502,
            detail = "AI service is temporarily available. Please try again."
        )

    # 5. Save the user message

    save_message(
        request.conversation_id,
        "assistant",
        answer
    )

    # 6. Save the assistant response

    save_message(
        request.conversation_id,
        "assistant",
        answer
    )

    # 7. Return the response

    return{
        "response": answer,
        "status": "success"
    }


class ConversationCreateRequest(BaseModel):

    title: str = Field(
        default = "New conversation",
        min_length = 1,
        max_length = 100
    )

    @field_validator("title")
    @classmethod
    def validate_title(cls,value):

        value = value.strip()

        if not value:
            raise ValueError("Conversation title cannot be empty.")

        return value


class ConversationResponse(BaseModel):

    conversation_id: int
    title: str
    status: str


@app.post(
    "/conversations",
    response_model = ConversationResponse,
    status_code = status.HTTP_201_CREATED
)

def create_new_conversation(
    request: ConversationCreateRequest,
    current_user = Depends(get_current_user)
):

    conversation_id = create_conversation(
            user_id = current_user["id"],
            title = request.title
    )

    return {
        "conversation_id": conversation_id,
        "title": request.title,
        "status": "Conversation created successfully"
    }