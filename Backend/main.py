import sqlite3

from fastapi import FastAPI, HTTPException, Request, status
from fastapi.middleware.cors import CORSMiddleware

from slowapi import Limiter
from slowapi.util import get_remote_address
from slowapi.errors import RateLimitExceeded
from slowapi import _rate_limit_exceeded_handler

from pydantic import BaseModel, Field, field_validator, EmailStr

from ai import ask_gemini

from security import hash_password

from database.operations import create_user, get_user_by_email

Conversations = {}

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

class ChatRequest(BaseModel):
    conversation_id: str = Field(min_length = 1)
    message: str = Field(min_length=2, max_length = 2000)
    username: str = Field(min_length = 1, max_length = 50)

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

@app.post("/chat", response_model=ChatResponse)
def chat(request: ChatRequest):

    # Create conversation if it doesn't exist
    if request.conversation_id not in Conversations:
        Conversations[request.conversation_id] = []

    # Add the NEW user message
    Conversations[request.conversation_id].append({
        "role": "user",
        "content": request.message
    })

    # Get the updated conversation
    history = Conversations[request.conversation_id]

    print("CURRENT HISTORY:", history)

    # Send updated history to Gemini
    try:
     answer = ask_gemini(history)

    except Exception as e:
        print("Gemini Server Error:", e)

    # Remove the unanswered user message
        history.pop()

        raise HTTPException(
            status_code = 502,
            detail = "AI service is temporarily unavailable. Please try again."
        )


    # Store Gemini's response
    Conversations[request.conversation_id].append({
        "role": "assistant",
        "content": answer
    })

    # Limit the conversation history to the last 20 messages

    if len(Conversations[request.conversation_id]) > 20:
        Conversations[request.conversation_id] = Conversations[request.conversation_id][-20:]

    # Return response to frontend
    return {
        "response": answer,
        "status": "success"
    }