
import streamlit as st
from sqlalchemy import create_engine
DB_URL = st.secrets["myPagilaDatabase"]["url"]

@st.cache_resource
def get_engine():
    return create_engine(DB_URL)

engine = get_engine()