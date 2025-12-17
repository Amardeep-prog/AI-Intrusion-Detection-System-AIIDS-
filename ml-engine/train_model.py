import pandas as pd
import numpy as np
import os  # ← ADDED: for directory creation
from sklearn.model_selection import train_test_split, cross_val_score
from sklearn.preprocessing import StandardScaler, LabelEncoder
from sklearn.ensemble import IsolationForest, RandomForestClassifier
from sklearn.metrics import classification_report, confusion_matrix, accuracy_score, precision_score, recall_score, f1_score
import joblib
import json
from datetime import datetime
import warnings
warnings.filterwarnings('ignore')

class AIIDSTrainer:
    def __init__(self):
        self.isolation_model = None
        self.classifier_model = None
        self.scaler = StandardScaler()
        self.label_encoder = LabelEncoder()
        self.feature_columns = []
        self.training_stats = {}
        
    def create_synthetic_data(self, n_samples=10000):
        """
        Create synthetic network traffic data for training
        In production, replace this with real network traffic logs
        """
        print("Generating synthetic training data...")
        
        np.random.seed(42)
        
        # Normal traffic (80%)
        n_normal = int(n_samples * 0.8)
        normal_data = {
            'request_count': np.random.poisson(5, n_normal),
            'avg_response_time': np.random.normal(100, 20, n_normal),
            'error_rate': np.random.uniform(0, 0.05, n_normal),
            'bytes_sent': np.random.normal(1000, 200, n_normal),
            'bytes_received': np.random.normal(2000, 400, n_normal),
            'unique_paths': np.random.poisson(3, n_normal),
            'failed_logins': np.random.poisson(0.5, n_normal),
            'sql_injection_score': np.random.uniform(0, 0.1, n_normal),
            'xss_score': np.random.uniform(0, 0.1, n_normal),
            'connection_duration': np.random.normal(5, 2, n_normal),
            'label': ['normal'] * n_normal
        }
        
        # Anomalous traffic (20%)
        n_anomaly = n_samples - n_normal
        
        # DDoS attacks (8%)
        n_ddos = int(n_anomaly * 0.4)
        ddos_data = {
            'request_count': np.random.poisson(100, n_ddos),
            'avg_response_time': np.random.normal(300, 50, n_ddos),
            'error_rate': np.random.uniform(0.3, 0.8, n_ddos),
            'bytes_sent': np.random.normal(500, 100, n_ddos),
            'bytes_received': np.random.normal(500, 100, n_ddos),
            'unique_paths': np.random.poisson(1, n_ddos),
            'failed_logins': np.random.poisson(0.5, n_ddos),
            'sql_injection_score': np.random.uniform(0, 0.1, n_ddos),
            'xss_score': np.random.uniform(0, 0.1, n_ddos),
            'connection_duration': np.random.normal(1, 0.5, n_ddos),
            'label': ['ddos'] * n_ddos
        }
        
        # SQL Injection (5%)
        n_sqli = int(n_anomaly * 0.25)
        sqli_data = {
            'request_count': np.random.poisson(10, n_sqli),
            'avg_response_time': np.random.normal(200, 40, n_sqli),
            'error_rate': np.random.uniform(0.5, 0.9, n_sqli),
            'bytes_sent': np.random.normal(2000, 500, n_sqli),
            'bytes_received': np.random.normal(3000, 600, n_sqli),
            'unique_paths': np.random.poisson(5, n_sqli),
            'failed_logins': np.random.poisson(1, n_sqli),
            'sql_injection_score': np.random.uniform(0.7, 1.0, n_sqli),
            'xss_score': np.random.uniform(0, 0.2, n_sqli),
            'connection_duration': np.random.normal(8, 3, n_sqli),
            'label': ['sql_injection'] * n_sqli
        }
        
        # Brute Force (4%)
        n_brute = int(n_anomaly * 0.2)
        brute_data = {
            'request_count': np.random.poisson(50, n_brute),
            'avg_response_time': np.random.normal(150, 30, n_brute),
            'error_rate': np.random.uniform(0.8, 1.0, n_brute),
            'bytes_sent': np.random.normal(800, 150, n_brute),
            'bytes_received': np.random.normal(600, 100, n_brute),
            'unique_paths': np.random.poisson(2, n_brute),
            'failed_logins': np.random.poisson(20, n_brute),
            'sql_injection_score': np.random.uniform(0, 0.1, n_brute),
            'xss_score': np.random.uniform(0, 0.1, n_brute),
            'connection_duration': np.random.normal(10, 4, n_brute),
            'label': ['brute_force'] * n_brute
        }
        
        # XSS attacks (3%)
        n_xss = n_anomaly - n_ddos - n_sqli - n_brute
        xss_data = {
            'request_count': np.random.poisson(8, n_xss),
            'avg_response_time': np.random.normal(180, 35, n_xss),
            'error_rate': np.random.uniform(0.2, 0.5, n_xss),
            'bytes_sent': np.random.normal(1500, 300, n_xss),
            'bytes_received': np.random.normal(2500, 500, n_xss),
            'unique_paths': np.random.poisson(4, n_xss),
            'failed_logins': np.random.poisson(1, n_xss),
            'sql_injection_score': np.random.uniform(0, 0.2, n_xss),
            'xss_score': np.random.uniform(0.7, 1.0, n_xss),
            'connection_duration': np.random.normal(6, 2, n_xss),
            'label': ['xss'] * n_xss
        }
        
        # Combine all data
        all_data = []
        for data_dict in [normal_data, ddos_data, sqli_data, brute_data, xss_data]:
            all_data.append(pd.DataFrame(data_dict))
        
        df = pd.concat(all_data, ignore_index=True)
        df = df.sample(frac=1, random_state=42).reset_index(drop=True)
        
        print(f"Generated {len(df)} samples")
        print(f"Label distribution:\n{df['label'].value_counts()}")
        
        return df
    
    def prepare_features(self, df):
        """
        Prepare features for training
        """
        print("\nPreparing features...")
        
        # Separate features and labels
        self.feature_columns = [col for col in df.columns if col != 'label']
        X = df[self.feature_columns].values
        y = df['label'].values
        
        # Encode labels
        y_encoded = self.label_encoder.fit_transform(y)
        
        # Scale features
        X_scaled = self.scaler.fit_transform(X)
        
        return X_scaled, y_encoded, y
    
    def train_isolation_forest(self, X):
        """
        Train Isolation Forest for anomaly detection
        """
        print("\nTraining Isolation Forest for anomaly detection...")
        
        self.isolation_model = IsolationForest(
            contamination=0.2,  # Expected proportion of anomalies
            random_state=42,
            n_estimators=100,
            max_samples='auto',
            n_jobs=-1,
            verbose=1
        )
        
        self.isolation_model.fit(X)
        
        # Get anomaly scores
        scores = self.isolation_model.score_samples(X)
        predictions = self.isolation_model.predict(X)
        
        anomaly_rate = (predictions == -1).sum() / len(predictions)
        print(f"Anomaly detection rate: {anomaly_rate:.2%}")
        
        return predictions, scores
    
    def train_classifier(self, X_train, X_test, y_train, y_test):
        """
        Train Random Forest classifier for attack type classification
        """
        print("\nTraining Random Forest classifier for attack classification...")
        
        self.classifier_model = RandomForestClassifier(
            n_estimators=200,
            max_depth=20,
            min_samples_split=5,
            min_samples_leaf=2,
            random_state=42,
            n_jobs=-1,
            verbose=1
        )
        
        self.classifier_model.fit(X_train, y_train)
        
        # Evaluate on test set
        y_pred = self.classifier_model.predict(X_test)
        
        print("\n" + "="*60)
        print("CLASSIFICATION REPORT")
        print("="*60)
        print(classification_report(
            y_test, 
            y_pred, 
            target_names=self.label_encoder.classes_
        ))
        
        # Confusion Matrix
        print("\nConfusion Matrix:")
        cm = confusion_matrix(y_test, y_pred)
        print(cm)
        
        # Cross-validation score
        cv_scores = cross_val_score(
            self.classifier_model, 
            X_train, 
            y_train, 
            cv=5, 
            scoring='accuracy'
        )
        print(f"\nCross-validation scores: {cv_scores}")
        print(f"Mean CV accuracy: {cv_scores.mean():.4f} (+/- {cv_scores.std() * 2:.4f})")
        
        # Feature importance
        feature_importance = pd.DataFrame({
            'feature': self.feature_columns,
            'importance': self.classifier_model.feature_importances_
        }).sort_values('importance', ascending=False)
        
        print("\nTop 5 Most Important Features:")
        print(feature_importance.head())
        
        return y_pred, feature_importance
    
    def save_models(self, output_dir='.'):  # ← FIXED: Default to current directory
        """
        Save trained models and preprocessing objects
        """
        print(f"\nSaving models to {output_dir}...")
        
        # FIXED: Create directory if it doesn't exist
        os.makedirs(output_dir, exist_ok=True)
        
        # FIXED: Use os.path.join for cross-platform compatibility
        joblib.dump(self.isolation_model, os.path.join(output_dir, 'isolation_model.pkl'))
        joblib.dump(self.classifier_model, os.path.join(output_dir, 'classifier_model.pkl'))
        joblib.dump(self.scaler, os.path.join(output_dir, 'scaler.pkl'))
        joblib.dump(self.label_encoder, os.path.join(output_dir, 'label_encoder.pkl'))
        
        # Save metadata
        metadata = {
            'training_date': datetime.now().isoformat(),
            'feature_columns': self.feature_columns,
            'attack_types': self.label_encoder.classes_.tolist(),
            'n_features': len(self.feature_columns),
            'model_type': 'IsolationForest + RandomForest',
            'training_stats': self.training_stats
        }
        
        with open(os.path.join(output_dir, 'model_metadata.json'), 'w') as f:
            json.dump(metadata, f, indent=2)
        
        print("✓ Models saved successfully!")
        print(f"  - isolation_model.pkl")
        print(f"  - classifier_model.pkl")
        print(f"  - scaler.pkl")
        print(f"  - label_encoder.pkl")
        print(f"  - model_metadata.json")
    
    def train(self, data=None, test_size=0.2):
        """
        Main training pipeline
        """
        print("="*60)
        print("AI-BASED INTRUSION DETECTION SYSTEM - MODEL TRAINING")
        print("="*60)
        
        # Load or create data
        if data is None:
            df = self.create_synthetic_data(n_samples=10000)
        else:
            df = data
        
        # Prepare features
        X, y_encoded, y_original = self.prepare_features(df)
        
        # Split data
        X_train, X_test, y_train, y_test = train_test_split(
            X, y_encoded, test_size=test_size, random_state=42, stratify=y_encoded
        )
        
        print(f"\nTraining set size: {len(X_train)}")
        print(f"Test set size: {len(X_test)}")
        
        # Train Isolation Forest
        anomaly_preds, anomaly_scores = self.train_isolation_forest(X)
        
        # Train Classifier
        y_pred, feature_importance = self.train_classifier(
            X_train, X_test, y_train, y_test
        )
        
        # Calculate final metrics
        accuracy = accuracy_score(y_test, y_pred)
        precision = precision_score(y_test, y_pred, average='weighted')
        recall = recall_score(y_test, y_pred, average='weighted')
        f1 = f1_score(y_test, y_pred, average='weighted')
        
        self.training_stats = {
            'accuracy': float(accuracy),
            'precision': float(precision),
            'recall': float(recall),
            'f1_score': float(f1),
            'n_samples': len(df),
            'n_train': len(X_train),
            'n_test': len(X_test)
        }
        
        print("\n" + "="*60)
        print("FINAL MODEL PERFORMANCE")
        print("="*60)
        print(f"Accuracy:  {accuracy:.4f}")
        print(f"Precision: {precision:.4f}")
        print(f"Recall:    {recall:.4f}")
        print(f"F1-Score:  {f1:.4f}")
        print("="*60)
        
        # Save models
        self.save_models()
        
        return self.training_stats


def main():
    """
    Main execution function
    """
    trainer = AIIDSTrainer()
    
    # Option 1: Train with synthetic data
    stats = trainer.train()
    
    # Option 2: Train with your own data (uncomment to use)
    # df = pd.read_csv('your_network_traffic.csv')
    # stats = trainer.train(data=df)
    
    print("\n✓ Training completed successfully!")
    print(f"\nModel Performance Summary:")
    for key, value in stats.items():
        print(f"  {key}: {value}")


if __name__ == "__main__":
    main()
