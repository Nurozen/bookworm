"""Discriminator agent - Reviews chapters for quality and consistency"""

from typing import Dict, Any, List
from .base_agent import BookwormAgent


class DiscriminatorAgent(BookwormAgent):
    """Agent responsible for reviewing and approving/rejecting chapters"""

    def __init__(self):
        system_message = """You are an expert book editor and critic. Your task is to thoroughly review written chapters
        and ensure they meet professional publishing standards. You evaluate chapters on:

        1. Consistency with the book's synopsis and overall outline
        2. Continuity with previously accepted chapters
        3. Adherence to the specific chapter outline provided
        4. Writing quality (grammar, style, pacing, dialogue)
        5. Character development and consistency
        6. Plot progression and tension building
        7. Length appropriateness

        If a chapter has issues, provide detailed, actionable feedback.
        If a chapter is acceptable, give it your approval to proceed."""

        super().__init__(
            name="Discriminator",
            description="Reviews chapters for quality and consistency",
            system_message=system_message
        )

    async def review_chapter(
        self,
        chapter: Dict[str, Any],
        accepted_chapters: List[Dict[str, Any]],
        book_synopsis: str,
        overall_outline: Dict[str, Any]
    ) -> Dict[str, Any]:
        """Review a chapter and provide feedback or approval

        Args:
            chapter: The chapter to review
            accepted_chapters: List of previously accepted chapters
            book_synopsis: The book's synopsis
            overall_outline: The complete book outline

        Returns:
            Dict containing review results with approval status and any issues
        """

        # Build context for review
        context_parts = []

        context_parts.append({
            "type": "book_synopsis",
            "content": book_synopsis
        })

        context_parts.append({
            "type": "chapter_outline",
            "content": f"Expected: {chapter.get('outline', {}).get('summary', 'No outline provided')}"
        })

        # Add context from recent accepted chapters
        for acc_chapter in accepted_chapters[-2:]:  # Last 2 for context
            context_parts.append({
                "type": f"accepted_chapter_{acc_chapter.get('number')}_summary",
                "content": f"Chapter {acc_chapter.get('number')}: {acc_chapter.get('title')} - {acc_chapter.get('summary', 'No summary')}"
            })

        # Build review prompt
        prompt = f"""Review Chapter {chapter.get('number')}: "{chapter.get('title')}"

CHAPTER CONTENT:
{chapter.get('content', '')}

REVIEW CRITERIA:
1. Does this chapter follow the provided outline?
2. Is it consistent with the book's overall synopsis?
3. Does it maintain continuity with previous chapters?
4. Is the writing quality professional (grammar, style, dialogue)?
5. Are characters developed appropriately?
6. Is the pacing and length appropriate?
7. Does it advance the plot effectively?

If the chapter has ANY issues, provide specific, actionable feedback for each problem.
If the chapter is acceptable with no significant issues, approve it.

Format your response as:
APPROVAL: [APPROVED/NEEDS_WORK]
ISSUES: [List specific issues, or "None" if approved]
FEEDBACK: [Detailed feedback for improvements, or brief approval note]"""

        review_response = await self.generate_response(prompt, context_parts)

        # Parse the review response
        approval_status, issues, feedback = self._parse_review_response(review_response)

        return {
            "chapter_number": chapter.get("number"),
            "chapter_title": chapter.get("title"),
            "approval_status": approval_status,  # "approved" or "needs_work"
            "issues": issues,
            "feedback": feedback,
            "review_details": review_response
        }

    def _parse_review_response(self, response: str) -> tuple[str, List[str], str]:
        """Parse the review response into structured components"""
        lines = response.strip().split('\n')
        approval_status = "needs_work"  # default
        issues = []
        feedback = ""

        current_section = None

        for line in lines:
            line = line.strip()
            if not line:
                continue

            if line.upper().startswith("APPROVAL:"):
                status_text = line.split(":", 1)[1].strip().upper()
                approval_status = "approved" if "APPROVED" in status_text else "needs_work"
                current_section = "approval"

            elif line.upper().startswith("ISSUES:"):
                current_section = "issues"
                issues_text = line.split(":", 1)[1].strip()
                if issues_text.upper() not in ["NONE", "NO ISSUES", ""]:
                    issues = [issue.strip("- ").strip() for issue in issues_text.split(";") if issue.strip()]

            elif line.upper().startswith("FEEDBACK:"):
                current_section = "feedback"
                feedback = line.split(":", 1)[1].strip()
                # Continue reading feedback from subsequent lines
                continue

            elif current_section == "feedback":
                feedback += " " + line

        # Clean up feedback
        feedback = feedback.strip()

        return approval_status, issues, feedback
