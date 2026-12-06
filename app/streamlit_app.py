"""Entry point: streamlit run app/streamlit_app.py"""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

import streamlit as st  # noqa: E402

st.set_page_config(page_title="Email campaign lift", page_icon=str(Path(__file__).parent / "assets" / "favicon.png"),
                   layout="wide")

from app.lib.ui import apply_style  # noqa: E402

apply_style()

PAGES = Path(__file__).parent / "views"  # not "pages": that folder name triggers legacy auto-navigation
nav = st.navigation([
    st.Page(PAGES / "1_overview.py", title="Overview", default=True),
    st.Page(PAGES / "2_segments.py", title="Segments"),
    st.Page(PAGES / "3_targeting.py", title="Targeting"),
    st.Page(PAGES / "4_holdout_planner.py", title="Holdout planner"),
    st.Page(PAGES / "5_methods.py", title="Methods"),
], position="top")
nav.run()
