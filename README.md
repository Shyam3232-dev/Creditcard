# AI-Based Credit Card Fraud Detection with Virtual Bank Alert System

This project is a full-stack, end-to-end demo of an **AI-based credit card fraud detection system** with:

- Synthetic dataset generation
- Machine learning training pipeline (Logistic Regression, Random Forest, XGBoost)
- FastAPI backend for prediction and fraud alert management
- Streamlit frontend for customer payments, bank fraud dashboard, and analytics
- SQLite database for transactions, alerts, and bank officer actions
- SHAP-based explainability for flagged transactions

The system is designed to be **easy to run locally** and suitable for a **university final-year project**.

## Project Structure

```text
fraud-detection-system/
  data/
  models/
  backend/
  frontend/
  dataset_generator/
  training_pipeline/
  utils/
  requirements.txt
  README.md
```

## Quick Start

1. **Create and activate a virtual environment (recommended)**.
2. **Install dependencies**:

```bash
pip install -r requirements.txt
```

3. **Generate synthetic dataset**:

```bash
python -m dataset_generator.generate_transactions
```

4. **Train the fraud detection model**:

```bash
python -m training_pipeline.train_model
```

5. **Run the FastAPI backend**:

```bash
uvicorn backend.main:app --reload
```

6. **Run the Streamlit frontend**:

```bash
streamlit run frontend/app.py
```

Then open the Streamlit URL in your browser to access:

- Customer Payment Page
- Bank Fraud Dashboard
- Fraud Analytics Page

## Notes

- The dataset, models, and database are all stored locally.
- This project is for educational and demonstration purposes only and should **not** be used in production banking environments.

