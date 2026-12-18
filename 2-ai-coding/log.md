# AI Coding and Debugging Log

## Project: Suspicious Transaction Explainer

### 1. AI-Assisted Coding

AI tools were used during the development of the Suspicious Transaction Explainer to:

- Write and improve Python code.
- Process transaction data using Pandas.
- Validate CSV files and handle invalid data.
- Implement rule-based suspicious transaction detection.
- Develop the Streamlit user interface.
- Integrate the Groq API for AI-generated explanations.
- Debug errors and improve exception handling.

### 2. Bug Identified: Groq Model Not Available

**Problem:**

The application initially used the Groq model `llama-3.3-70b-versatile`. According to the project review, this model was discontinued for free API keys, causing problems when requesting AI-generated explanations.

**Original code:**

```python
model="llama-3.3-70b-versatile"
```

**Correction:**

The model was changed to `openai/gpt-oss-120b`, as recommended in the project review.

**Updated code:**

```python
model="openai/gpt-oss-120b"
```

This change allows the application to use the recommended model instead of the discontinued one.

### 3. Error Handling Improvement

The application was also designed to handle situations where the Groq API is unavailable or returns an error.

For example, when an AI explanation cannot be generated, the application displays an appropriate fallback message.

```python
except Exception as exc:
    return (
        f"AI explanation unavailable ({type(exc).__name__}). "
        "The Pandas flag remains valid and unchanged."
    )
```

This ensures that transaction detection continues to work even if the AI service is unavailable.

### 4. Important Design Principle

- Pandas performs all suspicious transaction detection.
- The application applies predefined rules to identify unusual transactions.
- Groq AI only explains transactions that have already been flagged.
- AI-generated explanations cannot create, remove, or modify transaction flags.

### 5. Testing and Outcome

According to the project review:

- 12 tests passed.
- 0 tests failed.
- The Streamlit application opened successfully.
- The rule-based transaction detection worked.
- The AI integration was tested using a stand-in AI response.

The live AI response should be verified separately after deployment.

### 6. Learning Outcomes

- Learned to use AI tools for Python development.
- Improved understanding of Pandas and data validation.
- Gained experience integrating an external AI API.
- Learned to identify and fix API model compatibility issues.
- Understood exception handling and fallback mechanisms.
- Learned the importance of keeping rule-based decisions separate from AI-generated explanations.
