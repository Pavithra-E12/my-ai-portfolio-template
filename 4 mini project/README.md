# Suspicious Transaction Explainer (AI-20)

A Streamlit mini-project that applies transparent transaction rules with Pandas and uses the Groq API to explain already-flagged rows in neutral language.

## Problem statement

Analysts need to identify unusual card transactions and understand why each one was flagged. This app applies three explicit rules in Pandas and asks Groq to write short reviewer notes and a daily flagged-activity summary. **The AI never decides which transactions are flagged.**

## Tech stack

- Python
- Streamlit (`app.py`)
- Pandas (all validation, rules, counts, totals, averages, and filtering)
- Groq API (LLM explanations only; model: `llama-3.3-70b-versatile`)

## Dataset

`data/card_transactions.csv` is a synthetic dataset with 240 rows and the required columns:

`txn_id, customer_id, timestamp, amount, merchant_category, city, home_city`

All customer identifiers are masked synthetic IDs. No real card numbers or personal/confidential transaction records are included. The dataset is generated for this assignment; it is not sourced from real customers or Kaggle.

## Setup and run locally

1. Install Python 3.10 or newer.
2. Create and activate a virtual environment.
3. Install dependencies:

   ```bash
   pip install -r requirements.txt
   ```

4. Copy `.env.example` to `.env` and set your own key:

   ```text
   GROQ_API_KEY=your_real_groq_api_key
   ```

   Never commit `.env`. The app reads the key from `st.secrets` first, then `.env`/environment variables.

5. Start the app:

   ```bash
   streamlit run app.py
   ```

The app can preview and flag transactions without a key. Groq reviewer notes and the AI-written daily summary require a valid key. API failures and empty AI responses are shown as neutral fallback messages; Pandas flags remain unchanged.

## Rule logic

1. **Amount above 5× customer's average:** compares the transaction with the average amount of that customer's *other* transactions in the uploaded dataset. For a customer with only one transaction, its own amount is used as the baseline, so it cannot exceed 5× itself. The comparison is strictly `>`; exactly 5× does not trigger.
2. **City differs from home city:** case-insensitive comparison of `city` and `home_city`.
3. **Night-time purchase:** timestamp hour is from 22:00 inclusive through 05:59 (22:00–06:00).

Risk mapping: 0 rules = None; 1 = Low; 2 = Medium; 3 = High.

## AI workflow and prompts

- `prompts/reviewer_note_prompt.txt`: asks Groq for a concise explanation of the already-triggered rules.
- `prompts/daily_summary_prompt.txt`: asks Groq for one paragraph based only on Pandas-computed daily aggregates.
- Only the flagged row fields needed for explanation are sent for reviewer notes. The full CSV is never placed in a prompt.
- Daily summary sends aggregate counts/totals/categories, not the full transaction file.
- The prompt change and honest re-test note are in `prompts/prompt_change_log.md`.

## Critical AI safety invariant

Pandas computes the flags before the AI call. Groq receives a read-only representation of each flagged row and returns text only. The app checks that the flagged-row count before and after the AI stage is identical. AI output is never parsed into rule flags or risk levels.

## Testing

Run:

```bash
python -m unittest discover -s tests -v
```

See `test-log.md` for the 12 recorded test outcomes. Tests include all three rules, exact 5× boundary, a one-transaction customer, case-insensitive city comparison, risk levels, missing/empty data, duplicate IDs, and invalid amounts.

## Responsible AI checks

- Notes must not accuse a customer of fraud.
- Only masked synthetic customer IDs are used in the sample.
- No card numbers are collected or sent.
- Do not upload real personal, financial, or confidential data.
- Flags are review signals, not proof of wrongdoing.
- Counts, averages, totals, and filters are computed with Pandas, not the LLM.

## Streamlit Community Cloud deployment

1. Push this project to a GitHub repository.
2. In Streamlit Community Cloud, create an app from that repository and select `app.py` as the main file.
3. In the app's **Settings → Secrets**, add:

   ```toml
   GROQ_API_KEY = "your_real_groq_api_key"
   ```

4. Deploy and verify the sample CSV runs end-to-end.
5. Replace the placeholder below with the actual deployed URL after publishing.

**Live app link:** Not deployed yet. Add your Streamlit Community Cloud URL here after deployment.

## GitHub submission

Suggested meaningful commit sequence:
1. `Create Streamlit app structure and sample transaction dataset`
2. `Implement Pandas validation and suspicious transaction rules`
3. `Integrate Groq reviewer notes and daily summary prompts`
4. `Add risk filters, CSV export, and AI flag-count invariant`
5. `Add automated tests and responsible AI documentation`

A real GitHub repository, commit history, and public deployment require your GitHub/Streamlit accounts and Groq secret; they cannot be published from this local ZIP alone.
