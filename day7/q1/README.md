# Student Assistant Agent

A Streamlit assistant that uses Groq tool calling to look up students by roll
number, retrieve their marks, calculate percentages, and report pass or fail.

## Step 1: Install dependencies

Run these commands from this folder:

```powershell
python -m pip install -r requirements.txt
```

## Step 2: Configure Groq

Create a `.env` file beside `app.py` and add your Groq API key:

```text
GROQ_API_KEY=your_groq_api_key
```

## Step 3: Check the student records

The demo data is in `students.csv`. Keep the `roll_number`, `name`, and `class`
columns, and add one column per subject. Marks must be whole numbers from 0 to
100. Roll numbers must be unique.

## Step 4: Start the assistant

```powershell
python -m streamlit run app.py
```

Ask questions such as “What are the marks and result for roll number 1001?”
The assistant calls the appropriate student tools and answers from the CSV.

## Step 5: Run the tests

```powershell
python -m unittest -v
```

Percentage is calculated as total marks divided by the maximum possible marks.
A student passes only when they have at least 40 marks in every subject.
