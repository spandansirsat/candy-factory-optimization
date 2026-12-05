Nassau Candy — revised dashboard
Python 3.10+; open CMD in this folder:
python -m pip install -r requirements.txt
python -m streamlit run app.py
Data are aggregated by product, region, mode and factory. No customer identifiers, dates or postal coordinates are included. Small groups and commercial data may still be sensitive; obtain permission before public deployment. Keep original analytical ZIP private. The dashboard uses conditional financial scenarios and assumed dispatch midpoints, not validated real-world predictions. Full-history scores are fixed; interactive scores use filtered distance and P10 savings. No serialized models are loaded.
