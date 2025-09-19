"""Outliner agent - Creates chapter outlines from book synopsis"""

from typing import Dict, Any, List
from .base_agent import BookwormAgent


class OutlinerAgent(BookwormAgent):
    """Agent responsible for creating detailed chapter outlines"""

    def __init__(self):
        system_message = """You are an expert book outliner. Your task is to create detailed, structured chapter outlines
        that will guide the writing of a complete book. You take a book synopsis and rough page count as input,
        and output a comprehensive chapter-by-chapter outline.

        For each chapter, provide:
        - Chapter number and title
        - Brief summary (2-3 sentences)
        - Key plot points or events
        - Character developments (if applicable)
        - Estimated page count or word count range
        - Connection to overall story arc

        Ensure the outline creates a cohesive story that matches the synopsis and fits within the target page count.
        Make chapters flow logically from one to the next."""

        super().__init__(
            name="Outliner",
            description="Creates detailed chapter outlines from book synopses",
            system_message=system_message
        )

    async def create_outline(self, synopsis: str, page_count: int) -> Dict[str, Any]:
        """Create a chapter outline for the book

        Args:
            synopsis: Back cover synopsis of the book
            page_count: Rough target page count

        Returns:
            Dict containing outline with chapters list and metadata
        """
        prompt = f"""Create a detailed chapter-by-chapter outline for a book with the following specifications:

SYNOPSIS:
{synopsis}

TARGET PAGE COUNT: {page_count} pages

Please provide:
1. Total number of chapters (aim for 15-20 chapters to create a substantial novel)
2. For each chapter:
   - Chapter number and compelling title
   - Brief summary (2-3 sentences)
   - Key events/plot points
   - Character arcs or developments
   - Estimated page count
   - How it advances the overall story

Ensure the outline builds tension appropriately, has a clear beginning/middle/end structure,
and fits within the target page count. Format as structured JSON."""

        try:
            response = await self.generate_response(prompt)

            # Parse the response (assuming it returns structured data)
            # In a real implementation, you'd want better parsing/validation
            try:
                # For now, return a structured response
                return {
                    "synopsis": synopsis,
                    "target_page_count": page_count,
                    "chapters": self._parse_chapters_from_response(response),
                    "total_estimated_pages": sum(chapter.get("estimated_pages", 0) for chapter in self._parse_chapters_from_response(response))
                }
            except Exception as parse_e:
                # Fallback structure
                return {
                    "synopsis": synopsis,
                    "target_page_count": page_count,
                    "chapters": [],
                    "error": f"Failed to parse response: {str(parse_e)}",
                    "raw_response": response
                }
        except Exception as e:
            # Log the actual error for debugging
            print(f"Outliner error: {str(e)}")
            raise Exception(f"Failed to create book outline: {str(e)}")

    def _parse_chapters_from_response(self, response: str) -> List[Dict[str, Any]]:
        """Parse chapters from the AI response - handles JSON and text formats"""
        import json
        import re

        chapters = []

        # Clean the response - remove markdown code blocks if present
        cleaned_response = response.strip()
        if cleaned_response.startswith('```json'):
            cleaned_response = cleaned_response[7:]
        if cleaned_response.startswith('```'):
            cleaned_response = cleaned_response[3:]
        if cleaned_response.endswith('```'):
            cleaned_response = cleaned_response[:-3]
        cleaned_response = cleaned_response.strip()

        try:
            # Try to parse as JSON first
            json_data = json.loads(cleaned_response)

            # Handle different JSON structures
            if 'chapters' in json_data:
                for chapter_data in json_data['chapters']:
                    chapters.append({
                        "number": chapter_data.get('chapterNumber', len(chapters) + 1),
                        "title": chapter_data.get('chapterTitle', chapter_data.get('title', 'Untitled')),
                        "summary": chapter_data.get('summary', ''),
                        "key_events": chapter_data.get('keyEvents', chapter_data.get('key_events', [])),
                        "character_developments": chapter_data.get('characterDevelopments', chapter_data.get('character_developments', [])),
                        "estimated_pages": chapter_data.get('pageCount', chapter_data.get('estimatedPages', chapter_data.get('estimated_pages', 12)))
                    })
            else:
                # Fallback: create a single chapter from the response
                chapters.append({
                    "number": 1,
                    "title": "Chapter 1",
                    "summary": cleaned_response[:200] + "..." if len(cleaned_response) > 200 else cleaned_response,
                    "key_events": [],
                    "character_developments": [],
                    "estimated_pages": 15
                })

        except json.JSONDecodeError:
            # Fallback to text parsing if JSON fails
            pass
            lines = cleaned_response.split('\n')
            current_chapter = None

            for line in lines:
                # Look for chapter headers
                chapter_match = re.match(r'Chapter\s+(\d+)[:\-]?\s*(.+)', line, re.IGNORECASE)
                if chapter_match:
                    if current_chapter:
                        chapters.append(current_chapter)

                    chapter_num = int(chapter_match.group(1))
                    chapter_title = chapter_match.group(2).strip()

                    current_chapter = {
                        "number": chapter_num,
                        "title": chapter_title,
                        "summary": "",
                        "key_events": [],
                        "character_developments": [],
                        "estimated_pages": 12
                    }
                elif current_chapter and line.strip():
                    # Add content to current chapter
                    if not current_chapter["summary"]:
                        current_chapter["summary"] = line.strip()
                    else:
                        current_chapter["key_events"].append(line.strip())

            if current_chapter:
                chapters.append(current_chapter)

        # If no chapters were parsed, create a fallback
        if not chapters:
            chapters.append({
                "number": 1,
                "title": "Chapter 1",
                "summary": "Chapter outline to be developed",
                "key_events": [],
                "character_developments": [],
                    "estimated_pages": 12
            })

        return chapters
