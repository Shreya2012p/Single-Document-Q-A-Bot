
# Import os to read environment variables and interact with the operating system.
import os

# Import Path to work with file and folder locations.
from pathlib import Path

# Import load_dotenv to load configuration values from a .env file.
from dotenv import load_dotenv


# Read the values stored inside the .env file.
load_dotenv()


# Find the location of the current config.py file.
# resolve() gives us its absolute path.
# parents[1] moves two directory levels up from config.py.
# In this project, ROOT points to the backend folder.
ROOT = Path(__file__).resolve().parents[1]


# Create a helper function to read an environment variable as an integer.
def integer(key, default):

    # Read the environment variable.
    # If it does not exist, use the default value.
    # Convert the final value into an integer.
    return int(os.getenv(key, str(default)))


# Create a helper function to read an environment variable as a decimal number.
def decimal(key, default):

    # Read the environment variable.
    # If it does not exist, use the default value.
    # Convert the final value into a float.
    return float(os.getenv(key, str(default)))


# --------------------------------------------------
# LLM CONFIGURATION
# --------------------------------------------------

# Read which Large Language Model provider we are using.
# If not specified, use Ollama.
# lower() converts the value to lowercase.
LLM_PROVIDER = os.getenv("LLM_PROVIDER", "ollama").lower()


# Define the address where the Ollama server is running.
# Port 11434 is Ollama's default local API port.
OLLAMA_BASE_URL = os.getenv(
    "OLLAMA_BASE_URL",
    "http://localhost:11434"
)


# Specify which language model Ollama should run.
# If no model is specified, use llama3.2:3b.
OLLAMA_MODEL = os.getenv("OLLAMA_MODEL", "llama3.2:3b")


# --------------------------------------------------
# EMBEDDING CONFIGURATION
# --------------------------------------------------

# Specify the embedding model used to convert text into numerical vectors.
# This model helps DocuMind understand the meaning of text.
EMBEDDING_MODEL = os.getenv(
    "EMBEDDING_MODEL",
    "sentence-transformers/all-MiniLM-L6-v2"
)


# --------------------------------------------------
# DATABASE AND VECTOR STORE CONFIGURATION
# --------------------------------------------------

# Define the folder where ChromaDB will permanently store vector data.
# ROOT / "data" / "chroma" creates the folder path.
CHROMA_DIR = os.getenv(
    "CHROMA_DIR",
    str(ROOT / "data" / "chroma")
)


# Define the name of the ChromaDB collection.
# A collection is similar to a table where document vectors are stored.
COLLECTION_NAME = os.getenv("COLLECTION_NAME", "documind")


# Define the location of the SQLite database file.
# SQLite stores document information and chat history.
DATABASE_PATH = os.getenv(
    "DATABASE_PATH",
    str(ROOT / "data" / "documind.sqlite3")
)


# --------------------------------------------------
# RAG CONFIGURATION
# --------------------------------------------------

# Set the maximum document upload size in megabytes.
# Default: 20 MB.
MAX_FILE_MB = integer("MAX_FILE_MB", 20)


# Specify how many relevant document chunks to retrieve for a question.
# Default: 5 chunks.
TOP_K = integer("TOP_K", 5)


# Set the maximum accepted ChromaDB distance for retrieved results.
# Results above this threshold are rejected by our agent.
MAX_DISTANCE = decimal("MAX_DISTANCE", 0.70)


# Specify the maximum size of each text chunk.
# Default: 900 characters.
CHUNK_SIZE = integer("CHUNK_SIZE", 900)


# Specify how many characters should overlap between consecutive chunks.
# Default: 150 characters.
CHUNK_OVERLAP = integer("CHUNK_OVERLAP", 150)


# --------------------------------------------------
# FRONTEND CONFIGURATION
# --------------------------------------------------

# Define which frontend addresses are allowed to communicate with the backend.
# Read multiple addresses separated by commas.
# strip() removes unnecessary spaces.
# The list comprehension ignores empty values.
CORS_ORIGINS = [
    x.strip()
    for x in os.getenv(
        "CORS_ORIGINS",
        "http://localhost:5173"
    ).split(",")
    if x.strip()
]


# --------------------------------------------------
# FALLBACK ANSWER
# --------------------------------------------------

# Define the message DocuMind returns when relevant information
# cannot be found in the uploaded document.
FALLBACK_ANSWER = (
    "I couldn't find that information in the uploaded document."
)
