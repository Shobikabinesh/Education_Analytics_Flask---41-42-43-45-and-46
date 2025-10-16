import os

# ===============================
# Flask Configuration Class
# ===============================
class Config:
    
    # Path to store uploaded CSV files
    DATA_PATH = os.path.join(os.path.dirname(__file__), 'uploads')
    
    # Secret key for sessions and forms
    SECRET_KEY = 'education_dashboard_secret'

    # Path to store ML models or other saved files
    MODEL_PATH = os.path.join(os.getcwd(), 'models')

    # Optional: debug mode (not necessary here, handled in app.py)
    DEBUG = True

