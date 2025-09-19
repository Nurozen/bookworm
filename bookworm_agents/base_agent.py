"""Base agent class for Bookworm agents"""

import google.generativeai as genai
from typing import List, Dict, Any, Optional
import logging

from .config import settings

logger = logging.getLogger(__name__)


class BookwormAgent:
    """Base class for all Bookworm agents using Google Gemini"""

    def __init__(self, name: str, description: str, system_message: str):
        self.name = name
        self.description = description
        self.system_message = system_message

        # Configure Gemini
        genai.configure(api_key=settings.google_api_key)

        # Initialize model
        self.model = genai.GenerativeModel(settings.default_model)

    async def generate_response(self, prompt: str, context: Optional[List[Dict[str, Any]]] = None) -> str:
        """Generate a response using Gemini directly"""
        try:
            # Combine system message, context and prompt
            full_prompt = f"System: {self.system_message}\n\n"

            if context:
                full_prompt += "Context:\n"
                for item in context:
                    if isinstance(item, dict):
                        full_prompt += f"- {item.get('type', 'info')}: {item.get('content', str(item))}\n"
                    else:
                        full_prompt += f"- {str(item)}\n"
                full_prompt += "\n"

            full_prompt += f"Task: {prompt}"

            # Add timeout and error handling for model generation
            try:
                response = self.model.generate_content(
                    full_prompt,
                    generation_config={
                        "temperature": 0.7,
                        "max_output_tokens": 16384,  # Much higher limit for long chapters
                    }
                )
                return response.text.strip()
            except Exception as model_error:
                error_msg = str(model_error).lower()
                if "model" in error_msg and ("not found" in error_msg or "invalid" in error_msg):
                    raise Exception(f"Invalid model '{self.model.model_name}'. Valid models: gemini-1.5-flash, gemini-1.5-pro, gemini-pro")
                elif "api" in error_msg and ("key" in error_msg or "auth" in error_msg):
                    raise Exception("Invalid or missing API key. Please check your Google Gemini API key.")
                elif "quota" in error_msg:
                    raise Exception("API quota exceeded. Please check your Google Cloud billing/quota.")
                elif "500" in error_msg or "internal" in error_msg.lower():
                    raise Exception("Gemini API temporary server error (500). Please try again in a few minutes.")
                else:
                    raise Exception(f"Gemini API error: {str(model_error)}")

        except Exception as e:
            logger.error(f"Error generating response for {self.name}: {e}")
            raise
