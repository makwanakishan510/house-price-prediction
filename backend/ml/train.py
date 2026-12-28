"""
Machine Learning Training Pipeline for HOUSEPREDICT 2.0.
Trains a Scikit-Learn Random Forest Regressor on Ahmedabad property data,
evaluates R² and RMSE on held-out test data, and exports the reproducible model artifact.
"""
import os
import sys
from pathlib import Path
import numpy as np
import pandas as pd
import joblib
from sklearn.model_selection import train_test_split
from sklearn.preprocessing import OneHotEncoder, StandardScaler
from sklearn.compose import ColumnTransformer
from sklearn.pipeline import Pipeline
from sklearn.ensemble import RandomForestRegressor
from sklearn.metrics import r2_score, mean_squared_error, mean_absolute_error

# Add backend directory to sys.path for database imports
BASE_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(BASE_DIR))

def train_model(data_path=None, artifact_path=None, model_version="v2.0"):
    if data_path is None:
        data_path = BASE_DIR / 'ml' / 'data' / 'ahmedabad_house_prices_demo.csv'
    else:
        data_path = Path(data_path)

    if artifact_path is None:
        artifact_path = BASE_DIR / 'ml' / 'artifacts' / 'rf_model_v2.joblib'
    else:
        artifact_path = Path(artifact_path)

    artifact_path.parent.mkdir(parents=True, exist_ok=True)

    if not data_path.exists():
        raise FileNotFoundError(f"Dataset not found at {data_path}. Run generate_dataset.py first.")

    print(f"Loading dataset from: {data_path}")
    df = pd.read_csv(data_path)
    print(f"Dataset shape: {df.shape}")

    # Required columns validation
    required_cols = [
        'location', 'property_type', 'area_sqft', 'bedrooms', 'bathrooms',
        'property_age', 'property_condition', 'price_inr'
    ]
    for col in required_cols:
        if col not in df.columns:
            raise ValueError(f"Missing mandatory column: {col}")

    # Handle optional binary amenity columns with defaults
    amenity_cols = [
        'has_parking', 'has_security', 'has_lift', 'has_power_backup',
        'has_balcony', 'has_gym', 'has_garden', 'has_pool'
    ]
    for col in amenity_cols:
        if col not in df.columns:
            df[col] = 0

    # Categorical and numerical column sets
    cat_cols = ['location', 'property_type', 'property_age', 'property_condition']
    num_cols = ['area_sqft', 'bedrooms', 'bathrooms'] + amenity_cols

    X = df[cat_cols + num_cols]
    y = df['price_inr']

    # 80/20 train/test split to prevent data leakage
    X_train, X_test, y_train, y_test = train_test_split(
        X, y, test_size=0.2, random_state=42
    )

    print(f"Training samples: {len(X_train)}, Testing samples: {len(X_test)}")

    # Preprocessing pipeline
    preprocessor = ColumnTransformer(
        transformers=[
            ('num', StandardScaler(), num_cols),
            ('cat', OneHotEncoder(handle_unknown='ignore', sparse_output=False), cat_cols)
        ]
    )

    pipeline = Pipeline(steps=[
        ('preprocessor', preprocessor),
        ('regressor', RandomForestRegressor(
            n_estimators=100,
            max_depth=16,
            min_samples_split=3,
            random_state=42,
            n_jobs=-1
        ))
    ])

    print("Fitting Random Forest Regression pipeline...")
    pipeline.fit(X_train, y_train)

    # Evaluation on held-out test data
    y_pred = pipeline.predict(X_test)
    r2 = r2_score(y_test, y_pred)
    rmse = np.sqrt(mean_squared_error(y_test, y_pred))
    mae = mean_absolute_error(y_test, y_pred)
    accuracy_pct = round(max(0.0, r2 * 100), 2)

    print("=" * 50)
    print("MODEL EVALUATION RESULTS (Held-out Test Data):")
    print(f"R2 Score:     {r2:.4f}")
    print(f"RMSE (INR):   INR {rmse:,.2f}")
    print(f"MAE (INR):    INR {mae:,.2f}")
    print(f"Accuracy Pct: {accuracy_pct}%")
    print("=" * 50)

    # Save artifact
    joblib.dump(pipeline, artifact_path)
    print(f"Saved trained pipeline artifact -> {artifact_path}")

    # Optional: Log to database if available
    try:
        from app import create_app
        from app.extensions import db
        from app.models import MLModel
        from datetime import date

        app = create_app('development')
        with app.app_context():
            model_rec = MLModel.query.filter_by(Model_Name="Random Forest Regressor", Version=model_version).first()
            if not model_rec:
                model_rec = MLModel(
                    Model_Name="Random Forest Regressor",
                    Version=model_version,
                    Accuracy=accuracy_pct,
                    R2_Score=round(r2, 4),
                    RMSE=round(rmse, 2),
                    Artifact_Path=str(artifact_path.relative_to(BASE_DIR)),
                    Training_Date=date.today(),
                    Status="Active"
                )
                db.session.add(model_rec)
            else:
                model_rec.Accuracy = accuracy_pct
                model_rec.R2_Score = round(r2, 4)
                model_rec.RMSE = round(rmse, 2)
                model_rec.Training_Date = date.today()
                model_rec.Status = "Active"
            db.session.commit()
            print("Successfully recorded model metadata into ML_MODEL table.")
    except Exception as e:
        print(f"Database logging skipped or deferred: {e}")

    return {
        'r2': r2,
        'rmse': rmse,
        'mae': mae,
        'accuracy_pct': accuracy_pct,
        'artifact_path': str(artifact_path)
    }

if __name__ == '__main__':
    train_model()
