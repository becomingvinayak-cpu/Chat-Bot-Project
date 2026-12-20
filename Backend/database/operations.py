
# // Handles database operations //

from database.connection import get_connection


# User creation
def create_user(username, email, password_hash, profile_picture_path = None):

    connection = get_connection()

    try:
        cursor = connection.cursor()

        cursor.execute(
            """
            INSERT INTO users (
                username,
                email,
                password_hash,
                profile_picture_path
                )
                VALUES (?, ?, ?, ?)
            """,
            (username, email, password_hash, profile_picture_path)
        )

        connection.commit()

        # Get the ID of the newly created user
        user_id = cursor.lastrowid


        return user_id
    finally:
        connection.close()



# Conversation creation
def create_conversation(user_id, title = "New conversation"):

    connection = get_connection()


    try:
        cursor = connection.cursor()

        cursor.execute(
            """
            INSERT INTO conversations (user_id, title)
            VALUES (?, ?)
            """,
            (user_id, title)
        )

        connection.commit()

        conversation_id = cursor.lastrowid

        return conversation_id

    finally:
        connection.close()


# Find a conversation belonging to a specific user
def get_conversation_by_id(conversation_id, user_id):

    connection = get_connection()

    try:
        cursor = connection.cursor()

        cursor.execute(
            """
            SELECT id, user_id, title, created_at
            FROM conversations
            WHERE id = ? AND user_id = ?
            """,
            (conversation_id, user_id)
        )

        return cursor.fetchone()

    finally:
        connection.close()


def save_message(conversation_id, role, content):

    connection = get_connection()


    try:
        cursor = connection.cursor()

        cursor.execute(
            """
            INSERT INTO messages (
               conversation_id,
               role,
               content)
            VALUES (?, ?, ?)
            """,
            (conversation_id, role, content)
        )

        connection.commit()

        message_id = cursor.lastrowid

        return message_id

    finally:
        connection.close()



def get_message(conversation_id):

    connection = get_connection()


    try:
        cursor = connection.cursor()

        cursor.execute(
            """
            SELECT id, conversation_id, role, content, created_at
            FROM messages
            WHERE conversation_id = ?
            ORDER BY id ASC
            """,
            (conversation_id,)
        )

        message = cursor.fetchall()

        return message

    finally:
        connection.close()



def get_conversations(user_id):

    connection = get_connection()


    try:
        cursor = connection.cursor()

        cursor.execute(
            """
            SELECT id, user_id, title, created_at
            FROM conversations
            WHERE user_id = ?
            ORDER BY id DESC
            """,
            (user_id,)
        )

        conversations = cursor.fetchall()

        return conversations

    finally:
        connection.close()



def delete_conversation(conversation_id, user_id):

    connection = get_connection()

    try:
        cursor = connection.cursor()

        cursor.execute(
            """
            DELETE FROM conversations
            WHERE id = ? AND user_id = ?
            """,
            (conversation_id, user_id)
        )

        connection.commit()

        return cursor.rowcount > 0

    finally:
        connection.close()


# Find user by email
def get_user_by_email(email):

    connection = get_connection()

    try:
        cursor = connection.cursor()

        cursor.execute(
            """
            SELECT id, username, email, password_hash, profile_picture_path, created_at
            FROM users 
            WHERE email = ?
            """,
            (email,)
        )

        user = cursor.fetchone()

        return user

    finally:
        connection.close()


# Create authentication session
def create_session(user_id, token_hash, expires_at):
    connection = get_connection()

    try:
        cursor = connection.cursor()

        cursor.execute(
            """
            INSERT INTO sessions (user_id, token_hash, expires_at)
            VALUES (?, ?, ?)
            """,
            (user_id, token_hash, expires_at)
        )

        connection.commit()

        return cursor.lastrowid

    finally:
        connection.close()

# Find session using token hash
def get_session_by_token_hash(token_hash):

    connection = get_connection()

    try:
        cursor = connection.cursor()

        cursor.execute(
            """
            SELECT id, user_id, token_hash, expires_at, created_at
            FROM sessions
            WHERE token_hash = ?
            """,
            (token_hash,)
        )

        session = cursor.fetchone()
        return session

    finally:
        connection.close()


# Delete Authentication Session
def delete_session(token_hash: str) -> bool:
    connection = get_connection()

    try:
        cursor = connection.cursor()

        cursor.execute(
            """
            DELETE FROM sessions
            WHERE token_hash = ?
            """,
            (token_hash,)
        )

        connection.commit()

        return cursor.rowcount > 0

    finally:
        connection.close()


# Find user by id
def get_user_by_id(user_id: int):
    connection = get_connection()

    try:
        cursor = connection.cursor()

        cursor.execute(
            """
            SELECT id, username, email, profile_picture_path, created_at
            FROM users
            WHERE id = ?
            """,
            (user_id,)
        )

        return cursor.fetchone()

    finally:
        connection.close()