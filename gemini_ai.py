from google import genai


MODEL_NAME = "gemini-3.8-flash"


def ask_gemini(api_key, task, journal_text):
    """Generate journal assistance using Gemini AI."""

    if not api_key:
        raise ValueError("Gemini API key is missing.")

    if not journal_text.strip():
        raise ValueError("Please enter some journal text.")

    client = genai.Client(api_key=api_key)

    prompts = {
        "Improve Journal": """
Improve the following personal journal.
Keep the original meaning and personal voice.
Correct grammar and make it clear and natural.
Do not invent events or facts.
""",

        "Summarize Journal": """
Summarize the following journal in simple language.
Keep the important events and feelings.
Do not add information that is not present.
""",

        "Mood Analysis": """
Analyze the emotions expressed in this journal.
Give possible feelings, explain which words suggest them,
and offer a kind, supportive reflection.
This is not a medical or psychological diagnosis.
Do not make assumptions beyond the text.
""",

        "Daily Suggestions": """
Read the journal and suggest five thoughtful reflection
questions for the next day.
Keep them positive, practical and easy to answer.
""",

        "Journal Title": """
Suggest five suitable, creative and short titles
for the following journal.
"""
    }

    if task not in prompts:
        raise ValueError("Invalid AI task.")

    response = client.models.generate_content(
        model=MODEL_NAME,
        contents=(
            prompts[task]
            + "\n\nJournal text:\n"
            + journal_text
        )
    )

    if not response.text:
        raise RuntimeError("Gemini returned an empty response.")

    return response.text
