


import uuid

from database.operations import (
    create_user,
    create_conversation,
    save_message,
    get_message,
    get_conversations,
    delete_conversation
)

from database.connection import get_connection


# Generate unique emails so repeated tests don't cause UNIQUE errors
test_id = uuid.uuid4().hex[:8]

user_a_id = None
user_b_id = None
conversation_id = None

try:
    # 1. Test user creation
    user_a_id = create_user(
        "TestUserA",
        f"usera_{test_id}@example.com",
        "temporary_test_hash"
    )

    user_b_id = create_user(
        "TestUserB",
        f"userb_{test_id}@example.com",
        "temporary_test_hash"
    )

    print("1. User creation: PASSED")

    # 2. Test conversation creation
    conversation_id = create_conversation(
        user_a_id,
        "Testing Logia Database"
    )

    print("2. Conversation creation: PASSED")

    # 3. Test saving messages
    save_message(
        conversation_id,
        "user",
        "Hello Logia!"
    )

    save_message(
        conversation_id,
        "assistant",
        "Hello! How can I help?"
    )

    print("3. Message saving: PASSED")

    # 4. Test retrieving messages
    messages = get_message(conversation_id)

    assert len(messages) == 2
    assert messages[0]["role"] == "user"
    assert messages[1]["role"] == "assistant"

    print("4. Message retrieval and ordering: PASSED")

    # 5. Test retrieving conversations
    conversations = get_conversations(user_a_id)

    assert any(
        conversation["id"] == conversation_id
        for conversation in conversations
    )

    print("5. Conversation retrieval: PASSED")

    # 6. Test conversation ownership
    unauthorized_delete = delete_conversation(
        conversation_id,
        user_b_id
    )

    assert unauthorized_delete is False

    print("6. Ownership protection: PASSED")

    # 7. Test legitimate deletion
    successful_delete = delete_conversation(
        conversation_id,
        user_a_id
    )

    assert successful_delete is True

    print("7. Conversation deletion: PASSED")

    # 8. Test ON DELETE CASCADE
    remaining_messages = get_message(conversation_id)

    assert len(remaining_messages) == 0

    print("8. Automatic message deletion: PASSED")

    print("\nALL DATABASE TESTS PASSED!")

finally:
    # Remove only the temporary test users and their related records
    connection = get_connection()

    try:
        if user_a_id is not None:
            connection.execute(
                "DELETE FROM users WHERE id = ?",
                (user_a_id,)
            )

        if user_b_id is not None:
            connection.execute(
                "DELETE FROM users WHERE id = ?",
                (user_b_id,)
            )

        connection.commit()

    finally:
        connection.close()

    print("Temporary test data cleaned up.")
