"""Writer agent - Writes individual chapters based on outline and context"""

from typing import Dict, Any, List, Optional
from .base_agent import BookwormAgent


class WriterAgent(BookwormAgent):
    """Agent responsible for writing individual chapters"""

    def __init__(self):
        system_message = """You are an expert fiction writer. Your task is to write compelling, well-crafted chapters
        that fit seamlessly into the overall book narrative. You receive:

        1. The book's overall synopsis and outline
        2. All previously written and accepted chapters
        3. The specific outline for the chapter you need to write

        Your writing should:
        - Maintain consistent tone, style, and voice throughout
        - Advance the plot according to the chapter outline
        - Include vivid descriptions and engaging dialogue
        - Develop characters naturally
        - Build tension and maintain pacing appropriate to the story
        - Ensure continuity with previous chapters
        - Meet the estimated length requirements

        Write in a professional, publishable style suitable for the book's genre."""

        super().__init__(
            name="Writer",
            description="Writes individual chapters based on outline and context",
            system_message=system_message
        )

    async def write_chapter(
        self,
        chapter_outline: Dict[str, Any],
        previous_chapters: List[Dict[str, Any]],
        book_synopsis: str,
        overall_outline: Dict[str, Any]
    ) -> Dict[str, Any]:
        """Write a single chapter based on outline and context

        Args:
            chapter_outline: The outline for the chapter to write
            previous_chapters: List of previously written/accepted chapters
            book_synopsis: The book's back cover synopsis
            overall_outline: The complete book outline

        Returns:
            Dict containing the written chapter
        """

        # Build minimal context to avoid timeout - chunked writing handles continuity internally
        context_parts = []

        # Add book synopsis (keep this minimal)
        context_parts.append({
            "type": "book_synopsis",
            "content": book_synopsis[:500] + "..." if len(book_synopsis) > 500 else book_synopsis
        })

        # Add overall outline summary
        context_parts.append({
            "type": "overall_outline",
            "content": f"Total chapters: {len(overall_outline.get('chapters', []))}, Target pages: {overall_outline.get('target_page_count', 'Unknown')}"
        })

        # Only add brief summary of the most recent chapter for continuity
        if previous_chapters:
            last_chapter = previous_chapters[-1]
            context_parts.append({
                "type": "previous_chapter_brief",
                "content": f"Previous Chapter {last_chapter.get('number')}: {last_chapter.get('title')} - {last_chapter.get('summary', 'No summary')[:200]}"
            })

        # Build the writing prompt
        prompt = f"""Write Chapter {chapter_outline.get('number', 'Unknown')}: "{chapter_outline.get('title', 'Untitled')}"

CHAPTER OUTLINE:
- Summary: {chapter_outline.get('summary', 'No summary provided')}
- Key Events: {', '.join(chapter_outline.get('key_events', []))}
- Character Developments: {', '.join(chapter_outline.get('character_developments', []))}
- Estimated Length: {chapter_outline.get('estimated_pages', 'Unknown')} pages

INSTRUCTIONS:
Write this chapter in a compelling, professional novel style. Ensure it flows naturally from the previous chapters and advances the plot according to the outline. Include vivid descriptions, natural dialogue, and appropriate pacing.

CRITICAL LENGTH REQUIREMENT: This chapter MUST be approximately {chapter_outline.get('estimated_pages', 12)} pages long when formatted as a paperback book (roughly 400-500 words per page, so aim for at least {chapter_outline.get('estimated_pages', 12) * 450} words total).

To achieve this length, you MUST include:
- Multiple detailed scenes with rich descriptions
- Extended character interactions and dialogue
- Subplot development and world-building
- Internal monologues and emotional depth
- Sensory details and atmospheric descriptions
- Plot complications and tension-building
- Meaningful character development moments
- Transitions between different settings/locations
- Foreshadowing and thematic elements

Expand every scene thoroughly. Don't rush through events. Develop conversations with realistic back-and-forth dialogue. Include character thoughts, motivations, and emotional reactions. Build suspense and anticipation throughout the chapter.

The chapter should feel substantial and immersive, like a chapter from a bestselling novel. It should be complete and self-contained while maintaining continuity with the overall story arc."""

        # Generate the chapter content in chunks to achieve target length
        target_words = chapter_outline.get('estimated_pages', 12) * 400  # More conservative: 400 words per page
        min_words = max(800, target_words // 3)  # At least 800 words or 1/3 the target

        chapter_content = ""
        chunk_number = 1
        max_chunks = 6  # Limit chunks to avoid timeouts

        while len(chapter_content.split()) < min_words and chunk_number <= max_chunks:
            # Create chunk-specific prompt
            current_words = len(chapter_content.split())

            if chunk_number == 1:
                # First chunk - start the chapter
                chunk_prompt = f"""Write the FIRST PART of Chapter {chapter_outline.get('number', 'Unknown')}: "{chapter_outline.get('title', 'Untitled')}"

{f"Continue from: {chapter_content[-200:]}" if chapter_content else ""}

CHAPTER OUTLINE:
- Summary: {chapter_outline.get('summary', 'No summary provided')}
- Key Events: {', '.join(chapter_outline.get('key_events', []))}
- Character Developments: {', '.join(chapter_outline.get('character_developments', []))}
- Target Length: {chapter_outline.get('estimated_pages', 12)} pages ({target_words} words total)

INSTRUCTIONS:
Write the opening section of this chapter. Focus on:
- Setting the scene and establishing atmosphere
- Introducing characters and their current situations
- Building initial tension or conflict
- Creating engagement for the reader

Aim for approximately 600-800 words in this first section. Make it compelling and immersive."""
            else:
                # Subsequent chunks - continue the chapter
                chunk_prompt = f"""Continue Chapter {chapter_outline.get('number')}: "{chapter_outline.get('title')}"

PREVIOUS CONTENT SUMMARY:
{chapter_content[-500:] if len(chapter_content) > 500 else chapter_content}

Continue the story from where it left off. Write the next section of the chapter, maintaining continuity and building toward the chapter's goals.

Aim for another 500-700 words. Keep the pacing engaging and develop characters/plot naturally.

Current total: {current_words} words. Target: {target_words} words."""

            # Generate this chunk
            chunk_content = await self.generate_response(chunk_prompt, context_parts)

            # Clean up the chunk (remove any duplicate content from previous chunks)
            if chunk_number > 1 and chunk_content.startswith(chapter_content[-100:]):
                # Remove overlap
                overlap_start = chunk_content.find(chapter_content[-100:]) + len(chapter_content[-100:])
                chunk_content = chunk_content[overlap_start:].strip()

            chapter_content += "\n\n" + chunk_content if chapter_content else chunk_content
            chunk_number += 1

            # Check if we're close enough to target
            current_words = len(chapter_content.split())
            if current_words >= target_words * 0.8:  # 80% of target is good enough
                break

        # Final cleanup
        chapter_content = chapter_content.strip()

        return {
            "number": chapter_outline.get("number"),
            "title": chapter_outline.get("title"),
            "outline": chapter_outline,
            "content": chapter_content,
            "word_count": len(chapter_content.split()),
            "status": "written"
        }
