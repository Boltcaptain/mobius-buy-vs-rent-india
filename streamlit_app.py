import streamlit as st
import os
import sys

# Add root to path so we can import packages
sys.path.append(os.path.dirname(__file__))

from app.main import main

if __name__ == "__main__":
    main()
