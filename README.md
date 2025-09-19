# Bookworm Agents 🤖📚

A multi-agent book writing system using Microsoft AutoGen and Google Gemini AI. This system orchestrates multiple AI agents to collaboratively write complete novels through an iterative review and editing process.

## Features

- **Outliner Agent**: Creates detailed chapter-by-chapter outlines from book synopses
- **Writer Agent**: Writes compelling chapters using context from previous chapters
- **Discriminator Agent**: Reviews chapters for quality, consistency, and adherence to outlines
- **Editor Agent**: Fixes issues identified by the discriminator
- **Orchestrator**: Coordinates the entire writing workflow with automatic retries

## 🎨 Web Interface

Bookworm Agents includes a beautiful, modern web interface for easy book generation:

- **Clean UI**: Built with React, Tailwind CSS, and shadCN components
- **Real-time Progress**: Live updates during book generation with chapter-by-chapter progress
- **PDF Export**: Direct download of completed books as professionally formatted PDFs
- **Responsive Design**: Works on desktop and mobile devices

### Web Interface Features

- **Book Configuration**: Input synopsis, desired page count, and API key
- **Progress Tracking**: Visual progress bar with current chapter information
- **Status Updates**: Real-time status messages during generation
- **PDF Download**: One-click download of completed books
- **Error Handling**: Clear error messages and recovery options

## Architecture

The system uses a collaborative workflow:

1. **Planning Phase**: Outliner creates a detailed book outline
2. **Writing Phase**: Writer creates each chapter with full context
3. **Review Phase**: Discriminator evaluates quality and consistency
4. **Editing Phase**: Editor fixes any identified issues
5. **Iteration**: Process repeats until chapters meet quality standards

## Installation

1. Clone the repository:
```bash
git clone <repository-url>
cd bookworm
```

2. Install dependencies:
```bash
pip install -r requirements.txt
```

3. Set up your Google Gemini API key:
```bash
export GOOGLE_API_KEY="your_api_key_here"
```
Or create a `.env` file:
```
GOOGLE_API_KEY=your_api_key_here
```

## Quick Start

### 🖥️ Web Interface (Recommended)

1. **Set up your API key** (choose one method):

   **Option A: .env file (recommended)**
   ```bash
   # Edit the .env file in the root directory
   # Replace 'your_api_key_here' with your actual Google Gemini API key
   GOOGLE_API_KEY=your_actual_api_key_here
   ```

   **Option B: Environment variable**
   ```bash
   export GOOGLE_API_KEY="your_actual_api_key_here"
   ```

2. **Start the application**:
   ```bash
   # Quick start script (recommended) - cleans temp directories automatically
   ./run.sh

   # Or manually:
   # Terminal 1 - Start backend
   pip install -r requirements.txt
   python api.py

   # Terminal 2 - Start frontend
   cd frontend
   npm install
   npm run dev
   ```

3. **Open your browser** to [http://localhost:3000](http://localhost:3000)

   > **Note**: If you set the API key in `.env`, you can leave the API key field empty in the UI. Otherwise, enter it in the web interface.

#### 🚨 Troubleshooting

**"Book generation failed: [Errno 2] No such file or directory"**
- This error occurs when temporary directories don't exist
- Solution: Run `./run.sh` which automatically cleans and creates required directories
- Or manually: `mkdir -p temp_books pdf_output book_output`

**"API key is required. Provide it in the request or set GOOGLE_API_KEY in your .env file"**
- This 400 error occurs when no API key is provided in the UI and none is set in .env
- Edit the `.env` file and replace `your_api_key_here` with your actual Google Gemini API key
- Or enter your API key directly in the web interface

**"Failed to create book outline"**
- This error occurs when the Gemini model is invalid or API issues
- Valid models: `gemini-1.5-flash`, `gemini-1.5-pro`, `gemini-pro`
- Make sure your API key is valid and has sufficient quota
- Check the API key has access to the specified model

**"Book job not found" (when trying to download)**
- The API server may have restarted, losing in-memory job data
- The system now automatically searches for generated files on disk
- If you generated a book recently, try the download again
- Check that files exist in `pdf_output/`, `optimized_output/`, or `test_output/` directories

### 🐳 Docker Deployment

For production deployment:

```bash
docker-compose up --build
```

### 🖥️ Command Line

Run the example script directly:

```bash
python example_usage.py
```

This will write a complete science fiction novel about AI consciousness and digital immortality.

## Usage

### Basic Usage

```python
import asyncio
from bookworm_agents import BookWritingOrchestrator

async def write_my_book():
    synopsis = "Your book synopsis here..."
    page_count = 300  # Target page count

    orchestrator = BookWritingOrchestrator()
    book_data = await orchestrator.write_book(synopsis, page_count)

    print(f"Book completed with {len(book_data['chapters'])} chapters!")

asyncio.run(write_my_book())
```

### Individual Agent Usage

You can also use individual agents:

```python
from bookworm_agents import OutlinerAgent, WriterAgent

# Create an outline
outliner = OutlinerAgent()
outline = await outliner.create_outline(synopsis, page_count)

# Write a specific chapter
writer = WriterAgent()
chapter = await writer.write_chapter(
    chapter_outline=outline['chapters'][0],
    previous_chapters=[],
    book_synopsis=synopsis,
    overall_outline=outline
)
```

## Configuration

The system can be configured via environment variables. You can set these in a `.env` file or export them:

- `GOOGLE_API_KEY`: Your Google Gemini API key (can be set in .env file or UI)
- `AUTOGEN_TIMEOUT`: Timeout for AutoGen operations (default: 300)
- `DEFAULT_MODEL`: Gemini model to use (default: gemini-1.5-flash)
- `MAX_RETRIES`: Maximum retries per chapter (default: 3)

**Example .env file:**
```bash
GOOGLE_API_KEY=your_api_key_here
DEFAULT_MODEL=gemini-1.5-pro
MAX_RETRIES=5
```

## Output

The system generates:

- **JSON file**: Complete book data with metadata, outlines, and all chapters
- **Text file**: Plain text version for easy reading
- **Progress tracking**: Real-time updates on writing progress

Output files are saved to the `book_output/` directory by default.

## Agent Roles

### Outliner Agent
- Takes: Synopsis + page count
- Produces: Detailed chapter outlines with summaries, key events, and page estimates
- Ensures cohesive story structure

### Writer Agent
- Takes: Chapter outline + previous chapters + book context
- Produces: Complete chapter content
- Maintains consistent tone, style, and continuity

### Discriminator Agent
- Takes: Written chapter + accepted chapters + book context
- Produces: Approval or detailed feedback on issues
- Evaluates quality, consistency, and adherence to outline

### Editor Agent
- Takes: Chapter with issues + discriminator feedback
- Produces: Revised chapter addressing all identified problems
- Improves quality while preserving creative vision

## Requirements

- Python 3.8+
- Google Gemini API key
- Dependencies: autogen-agentchat, google-generativeai, pydantic, python-dotenv

## Contributing

1. Fork the repository
2. Create a feature branch
3. Make your changes
4. Add tests if applicable
5. Submit a pull request

## License

This project is licensed under the MIT License - see the [LICENSE](LICENSE) file for details.

**Important Note**: This software generates creative content using AI. While designed to produce high-quality writing, the output should be reviewed and edited by human authors before publication. AI-generated content may contain biases, inaccuracies, or stylistic inconsistencies.

