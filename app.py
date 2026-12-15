from __future__ import annotations

import json
import os
from pathlib import Path

import pandas as pd
import streamlit as st
from dotenv import load_dotenv
from groq import Groq

from transaction_rules import (
    REQUIRED_COLUMNS,
    RULE_COLUMNS,
    TransactionDataError,
    analyze_transactions,
    validate_transactions,
    flagged_count,
)

ROOT = Path(__file__).parent
load_dotenv(ROOT / ".env")

st.set_page_config(
    page_title="Suspicious Transaction Explainer",
    page_icon="🔎",
    layout="wide",
)

st.title("🔎 Suspicious Transaction Explainer")
st.caption(
    "AI-20 Mini Project · Rule-based detection with neutral, AI-assisted explanations"
)
st.info(
    "Detection is performed only by Pandas. Groq explains the already-flagged rows; "
    "the AI is not allowed to create, remove, or change flags."
)


def get_api_key() -> str:
    """Read the Groq key from Streamlit Secrets or the local .env file."""
    try:
        secret = st.secrets.get("GROQ_API_KEY", "")
    except Exception:
        secret = ""

    return str(secret or os.getenv("GROQ_API_KEY", "")).strip()


def get_prompt(filename: str) -> str:
    prompt_path = ROOT / "prompts" / filename
    return prompt_path.read_text(encoding="utf-8")


def groq_client():
    key = get_api_key()
    if not key:
        return None
    return Groq(api_key=key)


def ask_groq(client, prompt: str, max_tokens: int = 220) -> str:
    response = client.chat.completions.create(
        model="openai/gpt-oss-120b",
        messages=[
            {
                "role": "system",
                "content": (
                    "You are a careful financial transaction review assistant. "
                    "Follow the user's constraints exactly. Do not decide whether "
                    "a transaction should be flagged."
                ),
            },
            {"role": "user", "content": prompt},
        ],
        temperature=0.2,
        max_tokens=max_tokens,
    )

    content = response.choices[0].message.content
    if not content or not content.strip():
        raise ValueError("The AI returned an empty response.")
    return content.strip()


def safe_reviewer_note(client, row) -> str:
    if client is None:
        return (
            "AI note unavailable: add GROQ_API_KEY in .env or Streamlit Secrets. "
            "The Pandas flag is unchanged."
        )

    prompt_template = get_prompt("reviewer_note_prompt.txt")
    payload = {
        "txn_id": row["txn_id"],
        "customer_id": row["customer_id"],
        "timestamp": row["timestamp"].strftime("%Y-%m-%d %H:%M:%S"),
        "amount_inr": float(row["amount"]),
        "customer_average_inr": round(
            float(row["customer_average_amount"]), 2
        ),
        "merchant_category": row["merchant_category"],
        "city": row["city"],
        "home_city": row["home_city"],
        "rules_triggered": row["rules_triggered"],
        "risk_level": row["risk_level"],
    }
    prompt = (
        prompt_template
        + "\n\nTRANSACTION DATA (JSON):\n"
        + json.dumps(payload, ensure_ascii=False)
    )

    try:
        return ask_groq(client, prompt, max_tokens=180)
    except Exception as exc:
        return (
            f"AI explanation unavailable ({type(exc).__name__}). "
            "The Pandas flag remains valid and unchanged."
        )


def daily_summary(client, day_df, selected_day) -> str:
    if day_df.empty:
        return "No transactions were flagged for the selected day."

    summary_data = {
        "date": str(selected_day),
        "flagged_transaction_count": int(len(day_df)),
        "risk_level_counts": day_df["risk_level"].value_counts().to_dict(),
        "rule_counts": {
            rule: int(day_df[rule].sum()) for rule in RULE_COLUMNS
        },
        "total_flagged_amount_inr": round(
            float(day_df["amount"].sum()), 2
        ),
        "categories": (
            day_df["merchant_category"].value_counts().head(6).to_dict()
        ),
    }

    if client is None:
        return (
            f"On {selected_day}, {len(day_df)} transactions were flagged, "
            f"with a combined value of "
            f"₹{summary_data['total_flagged_amount_inr']:,.2f}. "
            "Configure GROQ_API_KEY to generate the AI-written daily summary."
        )

    prompt = (
        get_prompt("daily_summary_prompt.txt")
        + "\n\nDAILY AGGREGATES (JSON):\n"
        + json.dumps(summary_data, ensure_ascii=False)
    )
    try:
        return ask_groq(client, prompt, max_tokens=220)
    except Exception as exc:
        return (
            f"AI daily summary unavailable ({type(exc).__name__}). "
            "The Pandas totals above remain available."
        )


uploaded = st.file_uploader(
    "Upload card_transactions.csv",
    type=["csv"],
    help="Required columns: " + ", ".join(REQUIRED_COLUMNS),
)
use_sample = st.checkbox(
    "Use the included sample dataset instead",
    value=uploaded is None,
)

raw = None
if uploaded is not None and not use_sample:
    try:
        raw = pd.read_csv(uploaded)
    except pd.errors.EmptyDataError:
        st.error("The uploaded CSV is empty. Please choose a populated CSV file.")
    except Exception as exc:
        st.error(f"Could not read this CSV: {exc}")
elif use_sample:
    sample_path = ROOT / "data" / "card_transactions.csv"
    try:
        raw = pd.read_csv(sample_path)
    except Exception as exc:
        st.error(f"Could not load the included sample dataset: {exc}")

if raw is not None:
    try:
        clean = validate_transactions(raw)
        analyzed = analyze_transactions(clean)
    except TransactionDataError as exc:
        st.error(str(exc))
        st.stop()
    except Exception as exc:
        st.error(f"Unexpected data validation error: {exc}")
        st.stop()

    st.subheader("1. Uploaded transaction data")
    st.caption(
        f"{len(clean):,} transaction rows · {len(clean.columns)} input columns"
    )
    st.dataframe(clean, use_container_width=True, hide_index=True)

    # Pandas alone determines the flagged rows.
    flagged = analyzed.loc[analyzed["is_flagged"]].copy()
    count_before_ai = flagged_count(analyzed)

    st.subheader("2. Pandas rule results")
    col1, col2, col3, col4 = st.columns(4)
    col1.metric("Transactions", f"{len(analyzed):,}")
    col2.metric("Flagged", f"{count_before_ai:,}")
    col3.metric("Flagged amount", f"₹{flagged['amount'].sum():,.2f}")
    flag_rate = (
        count_before_ai / len(analyzed) * 100 if len(analyzed) else 0.0
    )
    col4.metric("Flag rate", f"{flag_rate:.1f}%")

    st.caption(
        "Amount rule compares a transaction with the customer's average of "
        "their other uploaded transactions. Night-time means 22:00–06:00. "
        "Exactly 5× is not above the threshold."
    )

    if flagged.empty:
        st.success("No transactions triggered the configured rules.")
        st.subheader("3. AI reviewer notes (Groq)")
        st.info("There are no flagged transactions to explain.")
    else:
        st.write(
            "Risk levels are determined from the number of triggered rules: "
            "1 = Low, 2 = Medium, 3 = High."
        )
        st.dataframe(
            flagged[
                [
                    "txn_id",
                    "customer_id",
                    "timestamp",
                    "amount",
                    "merchant_category",
                    "city",
                    "rules_triggered",
                    "rule_count",
                    "risk_level",
                ]
            ],
            use_container_width=True,
            hide_index=True,
        )

        st.subheader("3. AI reviewer notes (Groq)")
        client = groq_client()

        if client is None:
            st.warning(
                "GROQ_API_KEY is not configured. Rule detection works, but "
                "AI notes and the AI-written summary require a Groq API key."
            )

        # Clear notes if the set/order of flagged transaction IDs has changed.
        current_txn_ids = tuple(flagged["txn_id"].astype(str).tolist())
        saved_txn_ids = st.session_state.get("review_notes_txn_ids")
        if saved_txn_ids != current_txn_ids:
            st.session_state.pop("review_notes", None)
            st.session_state["review_notes_txn_ids"] = current_txn_ids

        if st.button(
            "Generate / refresh AI reviewer notes",
            type="primary",
            disabled=client is None,
        ):
            notes = []
            progress = st.progress(0.0)
            total_rows = len(flagged)

            for index, (_, row) in enumerate(
                flagged.iterrows(), start=1
            ):
                notes.append(safe_reviewer_note(client, row))
                progress.progress(index / total_rows)

            # Store notes separately. Do not add the note column to `flagged`
            # before merging; doing both caused duplicate columns.
            st.session_state["review_notes"] = pd.DataFrame(
                {
                    "txn_id": flagged["txn_id"].tolist(),
                    "ai_reviewer_note": notes,
                }
            )
            st.session_state["review_notes_txn_ids"] = current_txn_ids
            st.success(
                "Reviewer notes generated. Pandas flags were not modified."
            )

        notes_frame = st.session_state.get("review_notes")

        if notes_frame is not None:
            # One-to-one merge ensures a note cannot duplicate or remove rows.
            flagged = flagged.merge(
                notes_frame,
                on="txn_id",
                how="left",
                validate="one_to_one",
            )
        else:
            flagged["ai_reviewer_note"] = (
                "Select 'Generate / refresh AI reviewer notes' "
                "to request a Groq explanation."
            )

        count_after_ai = len(flagged)
        if count_after_ai != count_before_ai:
            st.error(
                "Safety check failed: flagged-row count changed after the AI "
                "step. Do not use this result."
            )
            st.stop()

        st.success(
            f"AI safety invariant passed: {count_before_ai} flagged rows "
            f"before AI and {count_after_ai} after AI."
        )

        risk_options = ["All", "Low", "Medium", "High"]
        selected_risk = st.selectbox(
            "Filter review list by risk level", risk_options
        )
        review = (
            flagged
            if selected_risk == "All"
            else flagged[flagged["risk_level"] == selected_risk]
        )

        display_columns = [
            "txn_id",
            "customer_id",
            "timestamp",
            "amount",
            "merchant_category",
            "city",
            "home_city",
            "rules_triggered",
            "risk_level",
            "ai_reviewer_note",
        ]

        st.subheader("4. Flagged transaction review list")
        st.dataframe(
            review[display_columns],
            use_container_width=True,
            hide_index=True,
        )
        st.download_button(
            "⬇️ Download filtered review list (CSV)",
            data=review[display_columns].to_csv(index=False).encode("utf-8"),
            file_name="suspicious_transaction_review.csv",
            mime="text/csv",
        )

        st.subheader("5. Daily flagged-activity summary")
        available_days = sorted(
            flagged["timestamp"].dt.date.unique()
        )
        selected_day = st.selectbox(
            "Select transaction date",
            available_days,
            format_func=str,
        )
        day_rows = flagged[
            flagged["timestamp"].dt.date == selected_day
        ]

        # Show deterministic Pandas summary by default. Call Groq only when
        # the user clicks the button, avoiding an API request on every rerun.
        pandas_total = float(day_rows["amount"].sum())
        st.write(
            f"On {selected_day}, {len(day_rows)} transactions were flagged, "
            f"with a combined value of ₹{pandas_total:,.2f}."
        )

        if st.button(
            "Generate / refresh AI daily summary",
            disabled=client is None,
        ):
            st.write(daily_summary(client, day_rows, selected_day))

    with st.expander("Rule definitions and responsible-AI notes"):
        st.markdown(
            """
            - **High amount:** amount is strictly greater than 5 times the
              customer's average of other transactions in this uploaded dataset.
            - **Different city:** transaction city does not match home city
              (case-insensitive).
            - **Night-time:** local timestamp hour is from 22:00 inclusive
              until 06:00 exclusive.
            - **Risk:** 1 triggered rule = Low; 2 = Medium; 3 = High;
              no rules = None.
            - These are review indicators, not conclusions. A flag does not
              establish fraud or wrongdoing.
            - The app uses masked customer IDs and does not request card numbers.
            """
        )
else:
    st.caption("Upload a CSV or choose the included sample data to begin.")
