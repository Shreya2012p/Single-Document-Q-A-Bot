
# Import Path to work with file names, extensions, and file paths.
from pathlib import Path

# Import PdfReader from pypdf to read and extract text from PDF files.
from pypdf import PdfReader

# Import io to treat uploaded PDF bytes as an in-memory file.
# This allows us to read PDFs without saving them to the disk first.
import io


# This function loads an uploaded document and extracts its text.
# filename: Name of the uploaded file.
# content: Actual file content in bytes.
# Returns: A list of dictionaries containing extracted text and page numbers.
def load_document(filename: str, content: bytes) -> list[dict]:

    # Extract the file extension from the filename and convert it to lowercase.
    # Example: REPORT.PDF becomes .pdf.
    ext = Path(filename).suffix.lower()

    # Check whether the uploaded file is a TXT file.
    if ext == ".txt":

        # Try to decode the uploaded bytes into readable UTF-8 text.
        # utf-8-sig also handles a UTF-8 byte order mark if present.
        try:
            text = content.decode("utf-8-sig")

        # Handle cases where the TXT file is not encoded using UTF-8.
        except UnicodeDecodeError as e:

            # Raise a clear error message and preserve the original exception.
            raise ValueError("TXT files must be UTF-8 encoded.") from e

        # Return the extracted text as a dictionary.
        # TXT files do not have page numbers, so page is set to None.
        return [{"text": text, "page": None}]

    # Check whether the uploaded file is a PDF.
    if ext == ".pdf":

        # Try to read the PDF and extract its text.
        try:

            # Convert the uploaded bytes into an in-memory file-like object.
            # PdfReader can read this object just like a regular PDF file.
            # strict=False allows some PDF structural issues to be tolerated.
            reader = PdfReader(io.BytesIO(content), strict=False)

            # Check whether the PDF is encrypted or password-protected.
            if reader.is_encrypted:

                # Stop processing because password-protected PDFs are unsupported.
                raise ValueError("Password-protected PDFs are not supported.")

            # Extract text from every PDF page.
            # enumerate(reader.pages, 1) numbers pages starting from 1.
            # p.extract_text() extracts readable text from the current page.
            # If no text is extracted, an empty string is returned.
            return [
                {"text": p.extract_text() or "", "page": i}
                for i, p in enumerate(reader.pages, 1)
            ]

        # If a ValueError occurs, raise it again without changing the message.
        except ValueError:
            raise

        # Handle other PDF reading or parsing errors.
        except Exception as e:

            # Convert the original error into a clear PDF parsing error.
            raise ValueError(f"Could not parse PDF: {e}") from e

    # Reject files that are neither PDF nor TXT.
    raise ValueError("Only PDF and TXT files are supported.")


# This function splits extracted document text into smaller chunks.
# pages: List of dictionaries containing page text and page numbers.
# chunk_size: Maximum preferred number of characters in each chunk.
# overlap: Number of characters repeated between consecutive chunks.
# Returns: A list of dictionaries containing text chunks and page metadata.
def chunk_pages(pages: list[dict], chunk_size: int, overlap: int) -> list[dict]:

    # Validate the chunk size and overlap values before processing.
    # Chunk size must be at least 100 characters.
    # Overlap cannot be negative or greater than or equal to chunk size.
    if chunk_size < 100 or overlap < 0 or overlap >= chunk_size:

        # Stop execution if the chunk configuration is invalid.
        raise ValueError(
            "Use CHUNK_SIZE >= 100 and 0 <= CHUNK_OVERLAP < CHUNK_SIZE."
        )

    # Create an empty list to store all generated chunks.
    out = []

    # Process each extracted page individually.
    for page in pages:

        # Get the page text, replacing None with an empty string.
        # split() removes unnecessary whitespace and newlines.
        # join() combines the remaining words using single spaces.
        text = " ".join((page.get("text") or "").split())

        # Start reading the page text from character position zero.
        start = 0

        # Continue creating chunks until the entire page text is processed.
        while start < len(text):

            # Calculate the tentative ending position of the current chunk.
            # min() prevents the ending position from exceeding the text length.
            end = min(start + chunk_size, len(text))

            # If this is not the final chunk, try to find a natural text boundary.
            if end < len(text):

                # Find the last sentence-ending boundary and last space
                # within the current chunk range.
                # Choose whichever boundary appears later.
                boundary = max(
                    text.rfind(". ", start, end),
                    text.rfind(" ", start, end)
                )

                # If the boundary is sufficiently far into the chunk,
                # use it instead of cutting exactly at chunk_size.
                # The 60% condition avoids producing unnecessarily short chunks.
                if boundary > start + int(chunk_size * 0.6):

                    # Include the boundary character in the current chunk.
                    end = boundary + 1

            # Extract the text between start and end.
            # strip() removes extra spaces from the beginning and end.
            piece = text[start:end].strip()

            # Add the chunk to the output list if it contains text.
            # Preserve the original page number as metadata.
            if piece:
                out.append({
                    "text": piece,
                    "page": page.get("page")
                })

            # Stop if the end of the page text has been reached.
            if end >= len(text):
                break

            # Move the starting position forward for the next chunk.
            # Subtract overlap so that some text is repeated between chunks.
            # start + 1 ensures that the loop always makes progress.
            start = max(end - overlap, start + 1)

    # Return the complete list of generated text chunks.
    return out
