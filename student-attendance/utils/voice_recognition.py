import speech_recognition as sr
import re
from fuzzywuzzy import fuzz, process


ROLL_WORDS = {
    "one": "1", "two": "2", "three": "3", "four": "4", "five": "5",
    "six": "6", "seven": "7", "eight": "8", "nine": "9", "ten": "10",
    "eleven": "11", "twelve": "12", "thirteen": "13", "fourteen": "14",
    "fifteen": "15", "sixteen": "16", "seventeen": "17", "eighteen": "18",
    "nineteen": "19", "twenty": "20",
}


def words_to_number(text: str) -> str:
    """Convert spoken number words to digits."""
    text_lower = text.lower()
    for word, digit in ROLL_WORDS.items():
        text_lower = re.sub(rf"\b{word}\b", digit, text_lower)
    return text_lower


def extract_roll_and_name(transcript: str, student_df):
    """
    Parse voice transcript to detect roll number and student name.
    Returns (roll_number, matched_name, confidence) or (None, None, 0).
    """
    transcript = words_to_number(transcript.strip())

    # Try to find a number in the transcript
    numbers = re.findall(r"\b(\d{1,3})\b", transcript)
    roll_found = None
    for num in numbers:
        if int(num) in student_df["roll_number"].values:
            roll_found = int(num)
            break

    # Remove the number from transcript to isolate name portion
    name_text = re.sub(r"\b\d+\b", "", transcript).strip()

    if not name_text and roll_found is not None:
        # Only roll number spoken — match by roll
        row = student_df[student_df["roll_number"] == roll_found]
        if not row.empty:
            return roll_found, row.iloc[0]["name"], 100
        return None, None, 0

    # Fuzzy match name against student list
    student_names = student_df["name"].tolist()
    if student_names:
        best_match, score = process.extractOne(name_text, student_names, scorer=fuzz.token_sort_ratio)
        if score >= 60:
            row = student_df[student_df["name"] == best_match]
            matched_roll = int(row.iloc[0]["roll_number"])
            # Prefer roll from voice if it matches the name
            if roll_found is not None and roll_found != matched_roll:
                # Conflict: trust roll number over name
                row2 = student_df[student_df["roll_number"] == roll_found]
                if not row2.empty:
                    return roll_found, row2.iloc[0]["name"], max(score, 70)
            return matched_roll, best_match, score

    if roll_found is not None:
        row = student_df[student_df["roll_number"] == roll_found]
        if not row.empty:
            return roll_found, row.iloc[0]["name"], 80

    return None, None, 0


def listen_once(timeout: int = 5, phrase_time_limit: int = 8) -> tuple[str, str]:
    """
    Listen from microphone and return (transcript, error_message).
    transcript is empty string on error.
    """
    recognizer = sr.Recognizer()
    recognizer.energy_threshold = 300
    recognizer.dynamic_energy_threshold = True

    try:
        with sr.Microphone() as source:
            recognizer.adjust_for_ambient_noise(source, duration=0.5)
            audio = recognizer.listen(source, timeout=timeout, phrase_time_limit=phrase_time_limit)

        try:
            text = recognizer.recognize_google(audio)
            return text, ""
        except sr.UnknownValueError:
            return "", "Could not understand the audio. Please speak clearly."
        except sr.RequestError as e:
            return "", f"Speech service error: {e}"

    except sr.WaitTimeoutError:
        return "", "No speech detected within timeout. Try again."
    except OSError:
        return "", "Microphone not found. Please check your audio input device."
