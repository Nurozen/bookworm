"""PDF generation functionality for book exports"""

import os
from pathlib import Path
from reportlab.lib.pagesizes import letter
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, PageBreak
from reportlab.lib.units import inch
from reportlab.lib.enums import TA_CENTER, TA_LEFT
from typing import Dict, Any, List


class BookPDFGenerator:
    """Generates PDF files from book data"""

    def __init__(self, output_dir: str = "pdf_output"):
        self.output_dir = Path(output_dir)
        self.output_dir.mkdir(exist_ok=True)

    def generate_pdf(self, book_data: Dict[str, Any]) -> str:
        """Generate a PDF from book data

        Args:
            book_data: Complete book data dictionary

        Returns:
            Path to the generated PDF file
        """
        # Create filename
        import uuid
        filename = f"book_{uuid.uuid4().hex[:8]}.pdf"
        filepath = self.output_dir / filename

        # Create PDF document
        doc = SimpleDocTemplate(
            str(filepath),
            pagesize=letter,
            rightMargin=72,
            leftMargin=72,
            topMargin=72,
            bottomMargin=72
        )

        # Get styles
        styles = getSampleStyleSheet()

        # Custom styles
        title_style = ParagraphStyle(
            'Title',
            parent=styles['Heading1'],
            fontSize=24,
            alignment=TA_CENTER,
            spaceAfter=30,
        )

        chapter_title_style = ParagraphStyle(
            'ChapterTitle',
            parent=styles['Heading1'],
            fontSize=18,
            alignment=TA_LEFT,
            spaceAfter=20,
        )

        synopsis_style = ParagraphStyle(
            'Synopsis',
            parent=styles['Normal'],
            fontSize=12,
            alignment=TA_LEFT,
            spaceAfter=20,
        )

        content_style = ParagraphStyle(
            'Content',
            parent=styles['Normal'],
            fontSize=11,
            alignment=TA_LEFT,
            spaceAfter=12,
        )

        # Build PDF content
        story = []

        # Title page
        story.append(Paragraph("Generated Book", title_style))
        story.append(Spacer(1, 0.5*inch))

        # Synopsis
        metadata = book_data.get('metadata', {})
        synopsis = metadata.get('synopsis', 'No synopsis available')
        story.append(Paragraph("<b>Synopsis:</b>", styles['Heading2']))
        story.append(Spacer(1, 0.2*inch))
        story.append(Paragraph(synopsis, synopsis_style))
        story.append(PageBreak())

        # Chapters
        chapters = book_data.get('chapters', [])
        for i, chapter in enumerate(chapters):
            # Chapter title
            chapter_title = f"Chapter {chapter.get('number', i+1)}: {chapter.get('title', 'Untitled')}"
            story.append(Paragraph(chapter_title, chapter_title_style))

            # Chapter content
            content = chapter.get('content', chapter.get('edited_content', 'No content available'))
            if content:
                # Split content into paragraphs and clean up
                paragraphs = [p.strip() for p in content.split('\n\n') if p.strip()]

                for para in paragraphs:
                    if para.strip():
                        story.append(Paragraph(para, content_style))
                        story.append(Spacer(1, 0.1*inch))

            # Page break between chapters (except for the last one)
            if i < len(chapters) - 1:
                story.append(PageBreak())

        # Build the PDF
        doc.build(story)

        return str(filepath)

    def cleanup_old_files(self, max_age_hours: int = 24) -> None:
        """Clean up old PDF files"""
        import time

        cutoff_time = time.time() - (max_age_hours * 3600)

        for pdf_file in self.output_dir.glob("*.pdf"):
            if pdf_file.stat().st_mtime < cutoff_time:
                try:
                    pdf_file.unlink()
                except Exception:
                    pass  # Ignore cleanup errors
