import requests
import time

# API URLs
GROQ_URL = "https://api.groq.com/openai/v1/chat/completions"

OLLAMA_URL = "http://localhost:11434/api/chat"

# Groq API Key
import os

GROQ_API_KEY = "YOUR_GROQ_API_KEY"

# Model names
GROQ_MODEL = "openai/gpt-oss-20b"

OLLAMA_MODEL = "llama3"

# Same prompt for both
PROMPT = "Explain Artificial Intelligence in simple English with 5 points."


# Connect to Groq
def ask_groq():

    headers = {
        "Authorization": f"Bearer {GROQ_API_KEY}",
        "Content-Type": "application/json"
    }

    data = {
        "model": GROQ_MODEL,
        "messages": [
            {
                "role": "user",
                "content": PROMPT
            }
        ]
    }

    start = time.perf_counter()

    response = requests.post(
        GROQ_URL,
        headers=headers,
        json=data,
        timeout=120
    )

    if not response.ok:
        print("Groq API Error:", response.status_code, response.text)

    response.raise_for_status()

    result = response.json()

    end = time.perf_counter()

    answer = result["choices"][0]["message"]["content"]

    return answer, end - start


# Connect to Ollama
def ask_ollama():

    headers = {
        "Authorization": f"Bearer {GROQ_API_KEY}",
        "Content-Type": "application/json"
    }

    data = {
        "model": "openai/gpt-oss-20b",
        "messages": [
            {
                "role": "user",
                "content": PROMPT
            }
        ]
    }

    start = time.perf_counter()

    response = requests.post(
        GROQ_URL,
        headers=headers,
        json=data,
        timeout=120
    )

    if not response.ok:
        print("Groq Error Details:", response.text)

    response.raise_for_status()

    result = response.json()

    end = time.perf_counter()

    answer = result["choices"][0]["message"]["content"]

    return answer, end - start

# Groq response
try:
    print("\n========== GROQ RESPONSE ==========")

    groq_answer, groq_time = ask_groq()

    print(groq_answer)

    print("\nGroq Response Time:", round(groq_time, 2), "seconds")

except requests.exceptions.RequestException as e:
    print("Groq Error:", e)

except Exception as e:
    print("Groq Error:", e)


# Ollama response
try:
    print("\n========== OLLAMA RESPONSE ==========")

    ollama_answer, ollama_time = ask_ollama()

    print(ollama_answer)

    print("\nOllama Response Time:", round(ollama_time, 2), "seconds")

except requests.exceptions.RequestException as e:
    print("Ollama Error:", e)

except Exception as e:
    print("Ollama Error:", e)


# Compare speed
if groq_time is not None and ollama_time is not None:

    print("\n========== SPEED COMPARISON ==========")

    print("Groq Time:", round(groq_time, 2), "seconds")

    print("Ollama Time:", round(ollama_time, 2), "seconds")

    if groq_time < ollama_time:
        print("\nGroq is faster!")

    elif ollama_time < groq_time:
        print("\nOllama is faster!")

    else:
        print("\nBoth have equal response time.")
