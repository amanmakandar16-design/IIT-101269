import requests
import time
import os

# API URLs
GROQ_URL = "https://api.groq.com/openai/v1/chat/completions"
OLLAMA_URL = "http://localhost:11434/api/chat"

# Groq API Key
GROQ_API_KEY = os.getenv("GROQ_API_KEY")

# Models
GROQ_MODEL = "llama-3.3-70b-versatile"
OLLAMA_MODEL = "llama3"

# Same prompt for both models
PROMPT = "Explain Artificial Intelligence in simple English with 5 points."


# Function to connect with Groq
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

    response.raise_for_status()

    result = response.json()

    end = time.perf_counter()

    answer = result["choices"][0]["message"]["content"]

    return answer, end - start


# Function to connect with Ollama
def ask_ollama():

    data = {
        "model": OLLAMA_MODEL,
        "messages": [
            {
                "role": "user",
                "content": PROMPT
            }
        ],
        "stream": False
    }

    start = time.perf_counter()

    response = requests.post(
        OLLAMA_URL,
        json=data,
        timeout=300
    )

    response.raise_for_status()

    result = response.json()

    end = time.perf_counter()

    answer = result["message"]["content"]

    return answer, end - start


# Main program
print("\n========== GROQ vs OLLAMA ==========")

print("\nPrompt:", PROMPT)

# Groq Result
try:
    print("\n========== GROQ RESPONSE ==========")

    groq_answer, groq_time = ask_groq()

    print(groq_answer)

    print("\nGroq Response Time:", round(groq_time, 2), "seconds")

except Exception as e:
    print("Groq Error:", e)


# Ollama Result
try:
    print("\n========== OLLAMA RESPONSE ==========")

    ollama_answer, ollama_time = ask_ollama()

    print(ollama_answer)

    print("\nOllama Response Time:", round(ollama_time, 2), "seconds")

except Exception as e:
    print("Ollama Error:", e)


# Speed Comparison
if 'groq_time' in locals() and 'ollama_time' in locals():

    print("\n========== SPEED COMPARISON ==========")

    print("Groq Time:", round(groq_time, 2), "seconds")

    print("Ollama Time:", round(ollama_time, 2), "seconds")

    if groq_time < ollama_time:
        print("\nGroq is faster!")

    elif ollama_time < groq_time:
        print("\nOllama is faster!")

    else:
        print("\nBoth have equal response time.")
