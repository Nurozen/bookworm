"""Editor agent - Fixes issues identified in chapters by the discriminator"""

from typing import Dict, Any, List
from .base_agent import BookwormAgent


class EditorAgent(BookwormAgent):
    """Agent responsible for editing and improving chapters based on feedback"""

    def __init__(self):
        system_message = """You are an expert book editor. Your task is to revise and improve chapters based on
        specific feedback from quality reviews. You receive:

        1. The original chapter content
        2. Specific issues identified by the reviewer
        3. Context from the book's synopsis and previous chapters

        Your editing should:
        - Address each identified issue directly and effectively
        - Maintain the author's voice and style where possible
        - Improve writing quality without changing the core content unnecessarily
        - Ensure consistency with the overall book
        - Preserve the chapter's place in the story arc

        Focus on constructive editing that enhances the chapter while respecting the creative vision."""

        super().__init__(
            name="Editor",
            description="Edits chapters to fix issues identified by discriminator",
            system_message=system_message
        )

    async def edit_chapter(
        self,
        chapter: Dict[str, Any],
        review_feedback: Dict[str, Any],
        accepted_chapters: List[Dict[str, Any]],
        book_synopsis: str,
        overall_outline: Dict[str, Any]
    ) -> Dict[str, Any]:
        """Edit a chapter based on review feedback

        Args:
            chapter: The original chapter that needs editing
            review_feedback: The discriminator's review with issues and feedback
            accepted_chapters: Previously accepted chapters for context
            book_synopsis: The book's synopsis
            overall_outline: The complete book outline

        Returns:
            Dict containing the edited chapter
        """

        # Build context for editing
        context_parts = []

        context_parts.append({
            "type": "book_synopsis",
            "content": book_synopsis
        })

        context_parts.append({
            "type": "chapter_outline",
            "content": f"Expected: {chapter.get('outline', {}).get('summary', 'No outline provided')}"
        })

        context_parts.append({
            "type": "review_feedback",
            "content": f"Status: {review_feedback.get('approval_status', 'unknown')}, Issues: {', '.join(review_feedback.get('issues', []))}"
        })

        context_parts.append({
            "type": "detailed_feedback",
            "content": review_feedback.get('feedback', 'No detailed feedback provided')
        })

        # Build editing prompt
        issues_list = review_feedback.get('issues', [])
        if not issues_list:
            issues_list = ["General quality improvements"]

        prompt = f"""Edit Chapter {chapter.get('number')}: "{chapter.get('title')}"

ORIGINAL CONTENT:
{chapter.get('content', '')}

ISSUES TO ADDRESS:
{chr(10).join(f"- {issue}" for issue in issues_list)}

REVIEWER FEEDBACK:
{review_feedback.get('feedback', 'No specific feedback provided')}

EDITING INSTRUCTIONS:
Revise this chapter to address all the identified issues. Focus on:
1. Fixing any plot inconsistencies or continuity problems
2. Improving writing quality (grammar, style, clarity)
3. Enhancing character development and dialogue
4. Adjusting pacing and length as needed
5. Ensuring consistency with the book's overall tone and style

Maintain the core content and creative vision while making necessary improvements.
Provide the complete edited chapter."""

        # Generate the edited content
        edited_content = await self.generate_response(prompt, context_parts)

        return {
            "number": chapter.get("number"),
            "title": chapter.get("title"),
            "outline": chapter.get("outline"),
            "original_content": chapter.get("content"),
            "edited_content": edited_content,
            "word_count": len(edited_content.split()),
            "status": "edited",
            "issues_addressed": issues_list,
            "review_feedback": review_feedback
        }
