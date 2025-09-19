"""FastAPI backend for Bookworm Agents"""

import os
import asyncio
import tempfile
from pathlib import Path
from typing import Dict, Any, Optional
from contextlib import asynccontextmanager

# Load environment variables from .env file
try:
    from dotenv import load_dotenv
    load_dotenv()
except ImportError:
    pass  # dotenv not available, rely on system environment

from fastapi import FastAPI, HTTPException, BackgroundTasks
from fastapi.responses import FileResponse
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field
import uvicorn

from bookworm_agents import BookWritingOrchestrator
from bookworm_agents.pdf_generator import BookPDFGenerator


class BookRequest(BaseModel):
    synopsis: str = Field(..., min_length=10, description="Book synopsis/back cover description")
    page_count: int = Field(..., ge=50, le=500, description="Target page count")
    api_key: Optional[str] = Field(None, description="Google Gemini API key (optional if set in .env)")


class BookStatus(BaseModel):
    status: str  # "pending", "writing", "completed", "failed"
    progress: float = 0.0
    current_chapter: int = 0
    total_chapters: int = 0
    message: str = ""
    book_id: Optional[str] = None


# Global state for tracking book generation jobs
book_jobs: Dict[str, Dict[str, Any]] = {}


@asynccontextmanager
async def lifespan(app: FastAPI):
    # Startup
    yield
    # Shutdown - cleanup any running jobs
    for job_id, job in book_jobs.items():
        if job.get("status") == "writing":
            job["status"] = "cancelled"
            job["message"] = "Server shutting down"


app = FastAPI(
    title="Bookworm Agents API",
    description="Multi-agent book writing system with AI",
    version="1.0.0",
    lifespan=lifespan
)

# CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000", "http://127.0.0.1:3000"],  # React dev server
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.post("/api/books/generate", response_model=Dict[str, str])
async def generate_book(request: BookRequest, background_tasks: BackgroundTasks):
    """Start book generation job"""
    import uuid
    book_id = str(uuid.uuid4())

    # Get API key from request or environment
    api_key = request.api_key or os.getenv("GOOGLE_API_KEY")
    if not api_key:
        raise HTTPException(
            status_code=400,
            detail="API key is required. Provide it in the request or set GOOGLE_API_KEY in your .env file"
        )

    # Store API key temporarily for this job
    book_jobs[book_id] = {
        "status": "pending",
        "progress": 0.0,
        "current_chapter": 0,
        "total_chapters": 0,
        "message": "Initializing book generation...",
        "api_key": api_key,
        "synopsis": request.synopsis,
        "page_count": request.page_count,
        "book_data": None,
        "pdf_path": None
    }

    # Start background task
    background_tasks.add_task(process_book_generation, book_id)

    return {"book_id": book_id, "message": "Book generation started"}


@app.get("/api/books/{book_id}/status", response_model=BookStatus)
async def get_book_status(book_id: str):
    """Get status of book generation job"""
    # First check in-memory jobs
    if book_id in book_jobs:
        job = book_jobs[book_id]
        return BookStatus(
            status=job["status"],
            progress=job["progress"],
            current_chapter=job["current_chapter"],
            total_chapters=job["total_chapters"],
            message=job["message"],
            book_id=book_id
        )

    # If not in memory, check if book files exist (meaning it was completed)
    import glob
    book_found = False

    # Check for any generated files with this book_id
    for output_dir in ["pdf_output", "optimized_output", "test_output", "book_output", "temp_books"]:
        if Path(output_dir).exists():
            # Look for any files with this book_id
            pattern = f"{output_dir}/*{book_id[:8]}*"
            matching_files = glob.glob(pattern)
            if matching_files:
                book_found = True
                break

    if book_found:
        # Book was completed but job is no longer in memory
        return BookStatus(
            status="completed",
            progress=100.0,
            current_chapter=0,  # Don't know exact numbers
            total_chapters=0,
            message="Book generation completed (job details no longer in memory)",
            book_id=book_id
        )

    raise HTTPException(status_code=404, detail="Book job not found")


@app.get("/api/books/{book_id}/download")
async def download_book(book_id: str):
    """Download completed book as PDF"""
    # First try to get from in-memory jobs
    if book_id in book_jobs:
        job = book_jobs[book_id]
        if job["status"] != "completed":
            raise HTTPException(status_code=400, detail="Book is not ready for download")

        pdf_path = job.get("pdf_path")
        if pdf_path and Path(pdf_path).exists():
            return FileResponse(
                pdf_path,
                media_type='application/pdf',
                filename=f"generated_book_{book_id[:8]}.pdf"
            )

    # If not in memory or PDF path not found, search filesystem
    import glob

    # Search in pdf_output directory for any PDF with this book_id
    pdf_pattern = f"pdf_output/book_{book_id[:8]}*.pdf"
    matching_files = glob.glob(pdf_pattern)

    if matching_files:
        pdf_path = matching_files[0]  # Take the first match
        if Path(pdf_path).exists():
            return FileResponse(
                pdf_path,
                media_type='application/pdf',
                filename=f"generated_book_{book_id[:8]}.pdf"
            )

    # If still not found, search in all output directories
    for output_dir in ["pdf_output", "optimized_output", "test_output", "book_output"]:
        if Path(output_dir).exists():
            pdf_pattern = f"{output_dir}/book_{book_id[:8]}*.pdf"
            matching_files = glob.glob(pdf_pattern)
            if matching_files:
                pdf_path = matching_files[0]
                if Path(pdf_path).exists():
                    return FileResponse(
                        pdf_path,
                        media_type='application/pdf',
                        filename=f"generated_book_{book_id[:8]}.pdf"
                    )

    raise HTTPException(status_code=404, detail="Book PDF not found. The book may not have been generated yet or the file was deleted.")


async def process_book_generation(book_id: str):
    """Background task to generate a book"""
    try:
        job = book_jobs[book_id]
        job["status"] = "writing"
        job["message"] = "Setting up book writing environment..."

        # Ensure temp_books directory exists
        temp_dir = Path("temp_books")
        temp_dir.mkdir(parents=True, exist_ok=True)

        # Set API key in environment
        original_api_key = os.environ.get("GOOGLE_API_KEY")
        os.environ["GOOGLE_API_KEY"] = job["api_key"]

        try:
            # Initialize orchestrator
            orchestrator = BookWritingOrchestrator(output_dir=f"temp_books/{book_id}")

            # Create progress callback
            def progress_callback(current: int, total: int, chapter_title: str):
                job["current_chapter"] = current
                job["total_chapters"] = total
                job["progress"] = (current / max(1, total)) * 100
                job["message"] = f"Writing: {chapter_title}"

            # Generate book
            job["message"] = "Creating book outline..."
            book_data = await orchestrator.write_book(
                synopsis=job["synopsis"],
                page_count=job["page_count"],
                max_retries=3
            )

            # Store book data
            job["book_data"] = book_data

            # Generate PDF
            job["message"] = "Generating PDF..."
            pdf_generator = BookPDFGenerator()
            pdf_path = pdf_generator.generate_pdf(book_data)

            job["pdf_path"] = pdf_path
            job["status"] = "completed"
            job["progress"] = 100.0
            job["message"] = "Book completed successfully!"

        finally:
            # Restore original API key
            if original_api_key:
                os.environ["GOOGLE_API_KEY"] = original_api_key
            else:
                os.environ.pop("GOOGLE_API_KEY", None)

    except Exception as e:
        job["status"] = "failed"
        job["message"] = f"Book generation failed: {str(e)}"
        print(f"Book generation error for {book_id}: {e}")


@app.get("/api/health")
async def health_check():
    """Health check endpoint"""
    return {"status": "healthy"}


if __name__ == "__main__":
    uvicorn.run(
        "api:app",
        host="0.0.0.0",
        port=8000,
        reload=True
    )
