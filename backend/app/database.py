
# Import sqlite3 to connect Python with the SQLite database.
import sqlite3

# Import json to convert Python objects into JSON strings and JSON strings back into Python objects.
import json

# Import Path to create and manage file and directory paths.
from pathlib import Path

# Import datetime to get the current date and time.
# Import timezone to generate timezone-aware timestamps in UTC.
from datetime import datetime, timezone

# Import project configuration to access settings such as the database file path.
from app import config


# This function creates a connection to the SQLite database.
def connect():

    # Get the parent directory of the database file and create it if it does not exist.
    # parents=True creates missing parent directories.
    # exist_ok=True avoids an error if the directory already exists.
    Path(config.DATABASE_PATH).parent.mkdir(parents=True, exist_ok=True)

    # Establish a connection to the SQLite database using the configured file path.
    # SQLite creates the database file if it does not already exist.
    db = sqlite3.connect(config.DATABASE_PATH)

    # Configure SQLite rows so that column values can be accessed using column names.
    # Example: row["filename"] instead of row[1].
    db.row_factory = sqlite3.Row

    # Return the database connection so other functions can execute SQL queries.
    return db


# This function initializes the database and creates the required tables.
def init_db():

    # Open a database connection and use it as a context manager.
    # Successful transactions are committed when the block finishes.
    with connect() as db:

        # Create the documents table if it does not already exist.
        # This table stores information about uploaded documents.
        db.execute(
            "CREATE TABLE IF NOT EXISTS documents("
            "document_id TEXT PRIMARY KEY,"       # Unique ID for each document.
            "filename TEXT NOT NULL,"             # Original uploaded file name.
            "chunks INTEGER NOT NULL,"             # Total number of document chunks.
            "status TEXT NOT NULL,"                # Document processing status.
            "uploaded_at TEXT NOT NULL,"           # Date and time of upload.
            "size_bytes INTEGER NOT NULL)"         # Uploaded file size in bytes.
        )

        # Create the messages table if it does not already exist.
        # This table stores user and assistant conversation messages.
        db.execute(
            "CREATE TABLE IF NOT EXISTS messages("
            "id INTEGER PRIMARY KEY AUTOINCREMENT," # Automatically generated message ID.
            "chat_id TEXT NOT NULL,"                # ID identifying the conversation.
            "document_id TEXT NOT NULL,"            # ID of the related uploaded document.
            "role TEXT NOT NULL,"                   # Identifies the sender: user or assistant.
            "content TEXT NOT NULL,"                # Actual message content.
            "created_at TEXT NOT NULL,"              # Date and time when the message was created.
            "sources_json TEXT)"                    # Source information stored as JSON text.
        )


# This function saves uploaded document information in the documents table.
def save_document(doc_id, filename, chunks, size):

    # Connect to the SQLite database.
    with connect() as db:

        # Delete all existing document records.
        # This project currently supports one active document at a time.
        db.execute("DELETE FROM documents")

        # Insert the new document information into the documents table.
        # Question marks are placeholders for safely passing values into the SQL query.
        db.execute(
            "INSERT INTO documents VALUES(?,?,?,?,?,?)",

            # Values supplied to the six placeholders in the same order as the table columns.
            (
                doc_id,                              # Unique document ID.
                filename,                            # Uploaded file name.
                chunks,                              # Number of generated chunks.
                "ready",                             # Document processing status.
                datetime.now(timezone.utc).isoformat(),  # Current UTC timestamp.
                size                                 # Uploaded file size in bytes.
            )
        )


# This function retrieves all uploaded document records.
def list_documents():

    # Connect to the SQLite database.
    with connect() as db:

        # Select all document records and sort them by upload time,
        # with the newest documents appearing first.
        # Convert every SQLite row into a Python dictionary.
        return [
            dict(r)
            for r in db.execute(
                "SELECT * FROM documents ORDER BY uploaded_at DESC"
            )
        ]


# This function retrieves one document using its unique document ID.
def get_document(doc_id):

    # Connect to the SQLite database.
    with connect() as db:

        # Search the documents table for the matching document ID.
        # The question mark is replaced with the supplied doc_id.
        # fetchone() returns the first matching record.
        r = db.execute(
            "SELECT * FROM documents WHERE document_id=?",
            (doc_id,)
        ).fetchone()

        # If a matching record exists, convert it into a dictionary.
        # Otherwise, return None.
        return dict(r) if r else None


# This function deletes a document record and its related chat messages.
def delete_document(doc_id):

    # Connect to the SQLite database.
    with connect() as db:

        # Delete the document record matching the supplied document ID.
        db.execute(
            "DELETE FROM documents WHERE document_id=?",
            (doc_id,)
        )

        # Delete all chat messages associated with the same document ID.
        db.execute(
            "DELETE FROM messages WHERE document_id=?",
            (doc_id,)
        )


# This function saves a user or assistant message in the messages table.
def save_message(chat_id, doc_id, role, content, sources=None):

    # Connect to the SQLite database.
    with connect() as db:

        # Insert a new conversation message into the messages table.
        db.execute(
            "INSERT INTO messages(chat_id,document_id,role,content,created_at,sources_json) VALUES(?,?,?,?,?,?)",

            # Provide the values for the six SQL placeholders.
            (
                chat_id,                              # Conversation ID.
                doc_id,                               # Related document ID.
                role,                                 # Sender: user or assistant.
                content,                              # Actual message text.
                datetime.now(timezone.utc).isoformat(),  # Current UTC timestamp.

                # Convert source information into a JSON string.
                # If sources is None or empty, store an empty JSON list.
                json.dumps(sources or [])
            )
        )


# This function retrieves the complete conversation history for a given chat ID.
def get_history(chat_id):

    # Connect to the SQLite database.
    with connect() as db:

        # Retrieve all messages belonging to the requested conversation.
        # ORDER BY id maintains the order in which messages were inserted.
        # fetchall() returns all matching message records.
        rows = db.execute(
            "SELECT * FROM messages WHERE chat_id=? ORDER BY id",
            (chat_id,)
        ).fetchall()

        # Convert every database row into a Python dictionary.
        # Restore the sources_json text into a Python object using json.loads().
        # If sources_json is empty or None, use an empty JSON list.
        return [
            {
                **dict(r),
                "sources": json.loads(r["sources_json"] or "[]")
            }
            for r in rows
        ]
