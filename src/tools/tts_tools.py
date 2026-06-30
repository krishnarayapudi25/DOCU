"""
TTS Tools for DuCO-Agent.

Uses Google Gemini to generate text-to-speech audio briefings.
"""

import os

from langchain_core.tools import tool

from src.config import AUDIO_BRIEFINGS_DIR, GOOGLE_API_KEY


@tool
def generate_audio_briefing(text: str, filename: str = "patient_briefing") -> str:
    """
    Generate an audio briefing from text using Google Gemini TTS.

    Creates a patient-friendly audio summary that explains the insurance
    coordination results in simple, non-technical language.

    Args:
        text: The text content to convert to speech.
        filename: Output filename (without extension).

    Returns:
        Path to the generated audio file, or error message.
    """
    try:
        from google import genai
        from google.genai import types

        client = genai.Client(api_key=GOOGLE_API_KEY)

        response = client.models.generate_content(
            model="gemini-2.5-flash-preview-tts",
            contents=text,
            config=types.GenerateContentConfig(
                response_modalities=["AUDIO"],
                speech_config=types.SpeechConfig(
                    voice_config=types.VoiceConfig(
                        prebuilt_voice_config=types.PrebuiltVoiceConfig(
                            voice_name="Kore",
                        )
                    )
                ),
            ),
        )

        output_path = os.path.join(AUDIO_BRIEFINGS_DIR, f"{filename}.wav")

        # Extract audio data from response
        if response.candidates and response.candidates[0].content.parts:
            audio_part = response.candidates[0].content.parts[0]
            if audio_part.inline_data:
                with open(output_path, "wb") as f:
                    f.write(audio_part.inline_data.data)
                return output_path

        return "Error: No audio data received from Gemini TTS"

    except ImportError:
        # Fallback: save as text file if TTS not available
        output_path = os.path.join(AUDIO_BRIEFINGS_DIR, f"{filename}.txt")
        with open(output_path, "w") as f:
            f.write(text)
        return f"TTS unavailable. Text saved to: {output_path}"

    except Exception as e:
        # Fallback: save text version
        output_path = os.path.join(AUDIO_BRIEFINGS_DIR, f"{filename}.txt")
        with open(output_path, "w") as f:
            f.write(text)
        return f"TTS error ({str(e)}). Text saved to: {output_path}"
