"""Optional voice mode: speak your question, hear the answer (English).

    pip install -r requirements-voice.txt
    python voice.py

Uses the same assistant as the web app (offline knowledge base, or the AI model when OPENAI_API_KEY is set).
Say "stop" to quit."""

import speech_recognition as sr
import pyttsx3
from dotenv import load_dotenv

from mediguide.assistant import Assistant, Conversation


def main() -> None:
    load_dotenv()
    assistant, conversation = Assistant(), Conversation()
    recognizer, voice = sr.Recognizer(), pyttsx3.init()
    voice.setProperty("rate", 160)

    def say(text: str) -> None:
        print(f"MediGuide: {text}\n")
        voice.say(text)
        voice.runAndWait()

    say("Hello, I am MediGuide. Ask me a health question.")
    while True:
        with sr.Microphone() as microphone:
            recognizer.adjust_for_ambient_noise(microphone, duration=0.5)
            print("Listening…")
            audio = recognizer.listen(microphone, phrase_time_limit=12)
        try:
            question = recognizer.recognize_google(audio)
        except sr.UnknownValueError:
            say("Sorry, I did not catch that. Please try again.")
            continue
        except sr.RequestError:
            say("The speech service is unreachable. Check your internet connection.")
            break
        print(f"You: {question}")
        if question.strip().lower() in {"stop", "exit", "quit", "goodbye"}:
            say("Take care. Goodbye!")
            break
        say(assistant.reply(conversation, question).text)


if __name__ == "__main__":
    main()
