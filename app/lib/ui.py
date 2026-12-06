"""Shared presentation pieces: page styling and the answer box each page opens with."""
import streamlit as st

# Less dead space above the first heading, and titles a step smaller than Streamlit's default.
CSS = """
<style>
[data-testid="stMainBlockContainer"] { padding-top: 4.5rem; }
[data-testid="stMainBlockContainer"] h1 { font-size: 2.25rem; line-height: 1.2; }
[data-testid="stMainBlockContainer"] h2 { font-size: 1.6rem; }
</style>
"""


def apply_style() -> None:
    st.html(CSS)


def answer(text: str) -> None:
    st.info(f"**Answer.** {text}")
