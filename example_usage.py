#!/usr/bin/env python3
"""
Example usage of the Bookworm Agents multi-agent book writing system.

This script demonstrates how to use the AutoGen-based agents to write a complete book.
"""

import asyncio
import logging
import os
from pathlib import Path

# Add the bookworm_agents package to the path
import sys
sys.path.insert(0, str(Path(__file__).parent))

from bookworm_agents import BookWritingOrchestrator

# Set up logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)

async def main():
    """Main example function demonstrating book writing"""

    # Example book synopsis - you can replace this with your own
    synopsis = """
    In a world where artificial intelligence has become indistinguishable from human consciousness,
    Dr. Elena Vasquez discovers a way to upload human minds to the cloud. But when her husband's
    consciousness begins to deteriorate after the upload, she must navigate the ethical dilemmas
    of digital immortality, corporate greed, and what it truly means to be human.

    As she races against time to save her loved one, Elena uncovers a conspiracy that threatens
    to change the nature of human existence forever. In this near-future thriller, questions of
    identity, love, and the soul collide in a high-stakes battle for the future of humanity.
    """

    target_page_count = 250  # Roughly 50,000-60,000 words

    print("🤖 Bookworm Agents - Multi-Agent Book Writing System")
    print("=" * 60)
    print(f"Target: {target_page_count} pages")
    print(f"Synopsis preview: {synopsis[:100]}...")
    print()

    # Check for API key
    if not os.getenv("GOOGLE_API_KEY"):
        print("❌ Error: GOOGLE_API_KEY environment variable not set!")
        print("Please set your Google Gemini API key:")
        print("export GOOGLE_API_KEY='your_api_key_here'")
        print("Or create a .env file with: GOOGLE_API_KEY=your_api_key_here")
        return

    try:
        # Initialize the orchestrator
        orchestrator = BookWritingOrchestrator(output_dir="book_output")

        print("🚀 Starting book writing process...")
        print("This may take several minutes to hours depending on book length.")
        print()

        # Write the book
        book_data = await orchestrator.write_book(
            synopsis=synopsis.strip(),
            page_count=target_page_count,
            max_retries=3
        )

        # Print completion summary
        print()
        print("✅ Book writing complete!")
        print("=" * 40)
        print(f"Chapters written: {len(book_data['chapters'])}")
        print(f"Estimated pages: {book_data['metadata']['total_estimated_pages']}")
        print(f"Output saved to: book_output/")
        print()

        # Show chapter summary
        print("📚 Chapter Summary:")
        for chapter in book_data['chapters']:
            status = "✅" if chapter.get('status') == 'accepted' else "⚠️"
            print(f"{status} Chapter {chapter['number']}: {chapter['title']} ({chapter.get('word_count', 0)} words)")

    except Exception as e:
        print(f"❌ Error during book writing: {e}")
        logging.exception("Detailed error information:")
        return

if __name__ == "__main__":
    # Load environment variables if .env file exists
    try:
        from dotenv import load_dotenv
        load_dotenv()
    except ImportError:
        pass  # dotenv not required, can use environment variables directly

    # Run the example
    asyncio.run(main())
