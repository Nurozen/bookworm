"""Main orchestrator for the book writing workflow"""

import asyncio
import json
import logging
from pathlib import Path
from typing import Dict, Any, List, Optional
from datetime import datetime

from .outliner import OutlinerAgent
from .writer import WriterAgent
from .discriminator import DiscriminatorAgent
from .editor import EditorAgent

logger = logging.getLogger(__name__)


class BookWritingOrchestrator:
    """Orchestrates the multi-agent book writing process"""

    def __init__(self, output_dir: str = "output"):
        self.output_dir = Path(output_dir)
        self.output_dir.mkdir(exist_ok=True)

        # Initialize agents
        self.outliner = OutlinerAgent()
        self.writer = WriterAgent()
        self.discriminator = DiscriminatorAgent()
        self.editor = EditorAgent()

        # State tracking
        self.book_data: Dict[str, Any] = {}
        self.accepted_chapters: List[Dict[str, Any]] = []

    async def write_book(self, synopsis: str, page_count: int, max_retries: int = 3) -> Dict[str, Any]:
        """Main method to orchestrate the complete book writing process

        Args:
            synopsis: Book back cover synopsis
            page_count: Target page count
            max_retries: Maximum retries per chapter before giving up

        Returns:
            Dict containing the complete book data
        """
        logger.info(f"Starting book writing process. Target: {page_count} pages")

        # Step 1: Create outline
        logger.info("Creating book outline...")
        self.book_data = await self.outliner.create_outline(synopsis, page_count)

        if not self.book_data.get("chapters"):
            raise ValueError("Failed to create book outline")

        logger.info(f"Created outline with {len(self.book_data['chapters'])} chapters")

        # Step 2: Write each chapter
        total_chapters = len(self.book_data["chapters"])
        logger.info(f"Starting to write {total_chapters} chapters")
        for i, chapter_outline in enumerate(self.book_data["chapters"], 1):
            logger.info(f"Writing chapter {i}/{total_chapters}: {chapter_outline.get('title', 'Unknown')}")
            await self._write_chapter_with_review(chapter_outline, max_retries)
            logger.info(f"Completed chapter {i}/{total_chapters}. Total accepted chapters: {len(self.accepted_chapters)}")

        # Step 3: Compile final book
        final_book = self._compile_final_book()
        await self._save_book(final_book)

        logger.info(f"Book writing complete! Total chapters: {len(self.accepted_chapters)}")
        return final_book

    async def _write_chapter_with_review(self, chapter_outline: Dict[str, Any], max_retries: int) -> None:
        """Write a single chapter with review and editing loop

        Args:
            chapter_outline: The outline for the chapter to write
            max_retries: Maximum number of review/edit cycles
        """
        chapter_num = chapter_outline.get("number")
        chapter_title = chapter_outline.get("title")
        logger.info(f"Writing Chapter {chapter_num}: {chapter_title}")

        for attempt in range(max_retries):
            try:
                # Step 1: Write the chapter
                chapter = await self.writer.write_chapter(
                    chapter_outline=chapter_outline,
                    previous_chapters=self.accepted_chapters,
                    book_synopsis=self.book_data.get("synopsis", ""),
                    overall_outline=self.book_data
                )

                # Step 2: Review the chapter
                review = await self.discriminator.review_chapter(
                    chapter=chapter,
                    accepted_chapters=self.accepted_chapters,
                    book_synopsis=self.book_data.get("synopsis", ""),
                    overall_outline=self.book_data
                )

                # Step 3: Check if approved
                logger.info(f"Chapter {chapter_num} review result: {review['approval_status']}")
                if review["approval_status"] == "approved":
                    logger.info(f"Chapter {chapter_num} approved on attempt {attempt + 1}")
                    chapter["status"] = "accepted"
                    chapter["review"] = review
                    self.accepted_chapters.append(chapter)
                    return

                # Step 4: Edit if needed
                if review["approval_status"] == "needs_work":
                    logger.info(f"Chapter {chapter_num} needs work (attempt {attempt + 1}/{max_retries})")
                    logger.debug(f"Issues: {review.get('issues', [])}")

                    if attempt < max_retries - 1:  # Don't edit on the last attempt
                        edited_chapter = await self.editor.edit_chapter(
                            chapter=chapter,
                            review_feedback=review,
                            accepted_chapters=self.accepted_chapters,
                            book_synopsis=self.book_data.get("synopsis", ""),
                            overall_outline=self.book_data
                        )

                        # Use edited version for next iteration
                        chapter = edited_chapter
                    else:
                        # On final attempt, accept with review notes
                        logger.warning(f"Chapter {chapter_num} accepted with issues after {max_retries} attempts")
                        chapter["status"] = "accepted_with_issues"
                        chapter["review"] = review
                        self.accepted_chapters.append(chapter)
                        return

            except Exception as e:
                error_msg = str(e).lower()
                logger.error(f"Error processing chapter {chapter_num} (attempt {attempt + 1}): {e}")

                # For API server errors, accept the chapter anyway
                if ("500" in error_msg or "internal" in error_msg or "server error" in error_msg) and attempt >= max_retries - 1:
                    logger.warning(f"Accepting chapter {chapter_num} due to API server error after {max_retries} attempts")
                    chapter["status"] = "accepted_due_to_api_error"
                    chapter["review"] = {"approval_status": "accepted", "issues": [f"API error prevented review: {str(e)}"]}
                    self.accepted_chapters.append(chapter)
                    return
                elif attempt == max_retries - 1:
                    raise

        # This should not be reached, but just in case
        raise RuntimeError(f"Failed to complete chapter {chapter_num} after {max_retries} attempts")

    def _compile_final_book(self) -> Dict[str, Any]:
        """Compile all accepted chapters into final book format"""
        return {
            "metadata": {
                "synopsis": self.book_data.get("synopsis"),
                "target_page_count": self.book_data.get("target_page_count"),
                "actual_chapters": len(self.accepted_chapters),
                "total_estimated_pages": sum(ch.get("word_count", 0) // 250 for ch in self.accepted_chapters),  # Rough page estimate
                "created_at": datetime.now().isoformat(),
            },
            "outline": self.book_data,
            "chapters": self.accepted_chapters
        }

    async def _save_book(self, book_data: Dict[str, Any]) -> None:
        """Save the completed book to files"""
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")

        # Save complete book data as JSON
        json_file = self.output_dir / f"book_{timestamp}.json"
        with open(json_file, 'w', encoding='utf-8') as f:
            json.dump(book_data, f, indent=2, ensure_ascii=False)

        # Save as plain text for easy reading
        text_file = self.output_dir / f"book_{timestamp}.txt"
        with open(text_file, 'w', encoding='utf-8') as f:
            f.write(f"BOOK TITLE: {book_data.get('metadata', {}).get('title', 'Untitled Book')}\n\n")
            f.write(f"SYNOPSIS:\n{book_data.get('metadata', {}).get('synopsis', '')}\n\n")
            f.write("=" * 50 + "\n\n")

            for chapter in book_data.get("chapters", []):
                f.write(f"Chapter {chapter.get('number')}: {chapter.get('title', '')}\n")
                f.write("-" * 30 + "\n\n")
                f.write(chapter.get('content', '') if 'content' in chapter else chapter.get('edited_content', ''))
                f.write("\n\n" + "=" * 50 + "\n\n")

        logger.info(f"Book saved to: {json_file} and {text_file}")

    def get_progress_summary(self) -> Dict[str, Any]:
        """Get current progress summary"""
        return {
            "total_chapters_planned": len(self.book_data.get("chapters", [])),
            "chapters_completed": len(self.accepted_chapters),
            "progress_percentage": (len(self.accepted_chapters) / max(1, len(self.book_data.get("chapters", [])))) * 100,
            "current_chapter": len(self.accepted_chapters) + 1 if self.accepted_chapters else 1
        }
