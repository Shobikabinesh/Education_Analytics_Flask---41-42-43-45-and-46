# app.py
from flask import Flask, render_template, request, redirect, flash
import pandas as pd
import matplotlib
import seaborn as sns
matplotlib.use('Agg')  # For non-GUI environments
import matplotlib.pyplot as plt
from io import BytesIO
import base64
from textblob import TextBlob
import os
from werkzeug.utils import secure_filename
from config import Config

# Initialize Flask
app = Flask(__name__)
app.secret_key = 'education_dashboard_secret'

# Folder to temporarily save uploaded CSVs
DATA_PATH = os.path.join(os.getcwd(), 'uploads')
os.makedirs(DATA_PATH, exist_ok=True)

# ================================
# Home route
# ================================
@app.route('/')
def home():
    return """
    <h1>Education Analytics Dashboard</h1>
    <ul>
        <li><a href='/performance'>Student Performance</a></li>
        <li><a href='/dropout'>Dropout Analysis</a></li>
        <li><a href='/sentiment'>Course Feedback Sentiment</a></li>
        <li><a href='/engagement'>Online Learning Engagement</a></li>
        <li><a href='/placement'>Placement Trend Analysis</a></li>
    </ul>
    """

# ========================
# 1. Student Performance
# ========================
# ========================
# 1. Student Performance
# ========================
@app.route('/performance', methods=['GET','POST'])
def performance():
    results = None
    plot_url = None
    if request.method == 'POST':
        if 'file' not in request.files:
            flash('No file part')
            return render_template('performance.html', title="Student Performance", results=results, plot_url=plot_url)
        file = request.files['file']
        if file.filename == '':
            flash('No file selected')
            return render_template('performance.html', title="Student Performance", results=results, plot_url=plot_url)
        filepath = os.path.join(DATA_PATH, file.filename)
        file.save(filepath)

        try:
            df = pd.read_csv(filepath)
        except Exception as e:
            flash(f"Error reading CSV: {e}")
            return render_template('performance.html', title="Student Performance", results=results, plot_url=plot_url)

        results = df.head(10).to_dict(orient='records')

        # Plot G3 grade distribution
        if 'G3' in df.columns:
            plt.figure(figsize=(8,5))
            sns.histplot(df['G3'], bins=10, kde=True)
            plt.title('G3 Grade Distribution')
            img = BytesIO()
            plt.savefig(img, format='png')
            img.seek(0)
            plot_url = base64.b64encode(img.getvalue()).decode()
            plt.close()

    return render_template('performance.html', title="Student Performance", results=results, plot_url=plot_url)


# ================================
# 2. Dropout Rate Analysis
# ================================
@app.route('/dropout', methods=['GET','POST'])
def dropout():
    results = None
    plot_url = None

    if request.method == 'POST':
        if 'file' not in request.files:
            flash('No file part')
            return redirect(request.url)
        file = request.files['file']
        if file.filename == '':
            flash('No file selected')
            return redirect(request.url)

        filepath = os.path.join(DATA_PATH, file.filename)
        file.save(filepath)

        try:
            df = pd.read_csv(filepath, sep=';')
            df.columns = df.columns.str.strip()
        except Exception as e:
            flash(f'Error reading CSV: {e}')
            return redirect(request.url)

        REQUIRED_COLS = ['Course','Output']  # Only essential for dropout calculation
        missing_cols = [c for c in REQUIRED_COLS if c not in df.columns]
        if missing_cols:
            flash(f'Missing columns: {missing_cols}')
            return redirect(request.url)

        results = df.head(10).to_dict(orient='records')

        # Calculate dropout rate per course (Output=0 means dropout)
        dropout_df = df.groupby('Course')['Output'].apply(lambda x: (x==0).sum()/len(x)*100).reset_index()
        dropout_df.columns = ['Course','Dropout Rate (%)']

        plt.figure(figsize=(10,6))
        plt.bar(dropout_df['Course'], dropout_df['Dropout Rate (%)'], color='coral')
        plt.xticks(rotation=45)
        plt.ylabel('Dropout Rate (%)')
        plt.title('Dropout Rate by Course')
        plt.tight_layout()
        img = BytesIO()
        plt.savefig(img, format='png')
        img.seek(0)
        plot_url = base64.b64encode(img.getvalue()).decode()
        plt.close()

    return render_template('dropout.html', title='Dropout Rate Analysis', results=results, plot_url=plot_url)

# ================================
# 3. Course Feedback Sentiment Analysis
# ================================
@app.route('/sentiment', methods=['GET','POST'])
def sentiment():
    results = None
    plot_url = None

    if request.method == 'POST':
        if 'file' not in request.files:
            flash('No file part')
            return redirect(request.url)
        file = request.files['file']
        if file.filename == '':
            flash('No file selected')
            return redirect(request.url)

        filepath = os.path.join(DATA_PATH, file.filename)
        file.save(filepath)

        try:
            df = pd.read_csv(filepath, encoding='latin1')
            df.columns = df.columns.str.strip()
        except Exception as e:
            flash(f'Error reading CSV: {e}')
            return redirect(request.url)

        REQUIRED_COLS = ['textID','text','sentiment']
        missing_cols = [c for c in REQUIRED_COLS if c not in df.columns]
        if missing_cols:
            flash(f'Missing columns: {missing_cols}')
            return redirect(request.url)

        # Compute sentiment if missing
        if 'sentiment' not in df.columns or df['sentiment'].isnull().any():
            def get_sentiment(text):
                analysis = TextBlob(str(text))
                if analysis.sentiment.polarity > 0:
                    return 'Positive'
                elif analysis.sentiment.polarity < 0:
                    return 'Negative'
                else:
                    return 'Neutral'
            df['sentiment'] = df['text'].apply(get_sentiment)

        results = df[['textID','text','sentiment']].head(10).to_dict(orient='records')

        # Plot sentiment distribution
        sentiment_counts = df['sentiment'].value_counts()
        plt.figure(figsize=(6,4))
        sentiment_counts.plot(kind='bar', color=['green','red','gray'])
        plt.title('Sentiment Distribution')
        plt.ylabel('Count')
        plt.xticks(rotation=0)
        plt.tight_layout()
        img = BytesIO()
        plt.savefig(img, format='png')
        img.seek(0)
        plot_url = base64.b64encode(img.getvalue()).decode()
        plt.close()

    return render_template('sentiment.html', title='Course Feedback Sentiment Analysis', results=results, plot_url=plot_url)

# ================================
# 4. Online Learning Engagement Dashboard
# ================================
@app.route('/engagement', methods=['GET', 'POST'])
def engagement():
    results = None
    plot_url = None

    if request.method == 'POST':
        try:
            file = request.files['file']
            if file.filename == '':
                flash('No file selected')
                return redirect(request.url)

            # ✅ Safe save location
            upload_dir = os.path.join(os.getcwd(), 'uploads')
            os.makedirs(upload_dir, exist_ok=True)

            # ✅ Use unique filename to avoid permission issues
            orig_name = file.filename
            safe_name = os.path.basename(orig_name)
            filepath = os.path.join(upload_dir, safe_name)
            if os.path.exists(filepath):
                base, ext = os.path.splitext(filepath)
                filepath = f"{base}_new{ext}"

            file.save(filepath)

            # ✅ Load CSV
            df = pd.read_csv(filepath)

            # ✅ Column normalization (fix common naming issues)
            df.columns = [c.strip() for c in df.columns]

            REQUIRED_COLS = ['Course_ID', 'Course_Name', 'Enrolled_Students', 'Completion_Rate (%)']
            missing_cols = [c for c in REQUIRED_COLS if c not in df.columns]
            if missing_cols:
                flash(f'Missing columns in CSV: {missing_cols}')
                return redirect(request.url)

            # ✅ Display sample data
            results = df.head(10).to_dict(orient='records')

            # ✅ Visualization: Completion Rate by Course
            plt.figure(figsize=(10, 5))
            plt.bar(df['Course_Name'], df['Completion_Rate (%)'], color='skyblue')
            plt.xlabel('Course Name')
            plt.ylabel('Completion Rate (%)')
            plt.title('Course Completion Rate')
            plt.xticks(rotation=45)
            plt.tight_layout()

            img = BytesIO()
            plt.savefig(img, format='png')
            img.seek(0)
            plot_url = base64.b64encode(img.getvalue()).decode()
            plt.close()

        except Exception as e:
            flash(f"Error processing file: {e}")

    return render_template('engagement.html', title='Online Learning Engagement Dashboard', results=results, plot_url=plot_url)


# ================================
# 5. Placement Trend Analysis
# ================================
@app.route('/placement', methods=['GET', 'POST'])
def placement():
    results = None
    plot_url = None

    if request.method == 'POST':
        try:
            file = request.files['file']
            if file.filename == '':
                flash('No file selected')
                return redirect(request.url)

            # ✅ Safe save directory
            upload_dir = os.path.join(os.getcwd(), 'uploads')
            os.makedirs(upload_dir, exist_ok=True)

            # ✅ Avoid overwriting locked files
            orig_name = file.filename
            safe_name = os.path.basename(orig_name)
            filepath = os.path.join(upload_dir, safe_name)
            if os.path.exists(filepath):
                base, ext = os.path.splitext(filepath)
                filepath = f"{base}_new{ext}"

            file.save(filepath)

            # ✅ Load CSV and normalize
            df = pd.read_csv(filepath)
            df.columns = [c.strip() for c in df.columns]

            REQUIRED_COLS = ['StudentID', 'CGPA', 'PlacementStatus']
            missing_cols = [c for c in REQUIRED_COLS if c not in df.columns]
            if missing_cols:
                flash(f'Missing columns in CSV: {missing_cols}')
                return redirect(request.url)

            results = df.head(10).to_dict(orient='records')

            # ✅ Visualization: Placement Distribution by CGPA
            plt.figure(figsize=(8, 5))
            df.groupby('PlacementStatus')['CGPA'].mean().plot(kind='bar', color=['lightgreen', 'lightcoral'])
            plt.xlabel('Placement Status')
            plt.ylabel('Average CGPA')
            plt.title('Average CGPA by Placement Status')
            plt.tight_layout()

            img = BytesIO()
            plt.savefig(img, format='png')
            img.seek(0)
            plot_url = base64.b64encode(img.getvalue()).decode()
            plt.close()

        except Exception as e:
            flash(f"Error processing file: {e}")

    return render_template('placement.html', title='Placement Trend Analysis', results=results, plot_url=plot_url)


# ================================
# Run the app
# ================================
if __name__ == '__main__':
    app.run(debug=True)
