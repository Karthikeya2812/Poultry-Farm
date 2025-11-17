import pandas as pd
import numpy as np
from sklearn.ensemble import RandomForestClassifier
from sklearn.model_selection import train_test_split
from sklearn.preprocessing import StandardScaler
import joblib
import os

# Define the path for the model file
MODEL_PATH = os.path.join(os.path.dirname(__file__), 'disease_model.pkl')
SCALER_PATH = os.path.join(os.path.dirname(__file__), 'scaler.pkl')

def create_sample_data():
    """Create sample training data for the model"""
    # Generate sample data
    np.random.seed(42)
    n_samples = 1000
    
    # Generate features
    temperature = np.random.normal(25, 5, n_samples)  # Temperature in Celsius
    humidity = np.random.normal(60, 15, n_samples)    # Humidity percentage
    ammonia_level = np.random.exponential(5, n_samples)  # Ammonia level in ppm
    feed_intake = np.random.normal(100, 20, n_samples)   # Feed intake in kg
    mortality_rate = np.random.exponential(2, n_samples) # Mortality rate percentage
    
    # Create labels based on realistic conditions
    # Healthy: normal conditions
    # Moderate Risk: some parameters out of normal range
    # High Risk: multiple parameters out of normal range
    labels = []
    for i in range(n_samples):
        # Define risk based on combinations of factors
        risk_score = 0
        
        # Temperature risk (optimal is 20-30°C)
        if temperature[i] < 15 or temperature[i] > 35:
            risk_score += 1
            
        # Humidity risk (optimal is 50-70%)
        if humidity[i] < 40 or humidity[i] > 80:
            risk_score += 1
            
        # Ammonia risk (dangerous above 10 ppm)
        if ammonia_level[i] > 10:
            risk_score += 2
        elif ammonia_level[i] > 5:
            risk_score += 1
            
        # Feed intake risk (low intake indicates problems)
        if feed_intake[i] < 70:
            risk_score += 1
            
        # Mortality rate risk
        if mortality_rate[i] > 5:
            risk_score += 2
        elif mortality_rate[i] > 2:
            risk_score += 1
            
        # Assign labels based on risk score
        if risk_score >= 4:
            labels.append(2)  # High Risk
        elif risk_score >= 2:
            labels.append(1)  # Moderate Risk
        else:
            labels.append(0)  # Healthy
            
    # Create DataFrame
    data = pd.DataFrame({
        'temperature': temperature,
        'humidity': humidity,
        'ammonia_level': ammonia_level,
        'feed_intake': feed_intake,
        'mortality_rate': mortality_rate,
        'risk_level': labels
    })
    
    return data

def train_model():
    """Train the disease prediction model"""
    # Create sample data
    data = create_sample_data()
    
    # Separate features and target
    X = data[['temperature', 'humidity', 'ammonia_level', 'feed_intake', 'mortality_rate']]
    y = data['risk_level']
    
    # Split the data
    X_train, X_test, y_train, y_test = train_test_split(X, y, test_size=0.2, random_state=42)
    
    # Scale the features
    scaler = StandardScaler()
    X_train_scaled = scaler.fit_transform(X_train)
    X_test_scaled = scaler.transform(X_test)
    
    # Train the model
    model = RandomForestClassifier(n_estimators=100, random_state=42)
    model.fit(X_train_scaled, y_train)
    
    # Save the model and scaler
    joblib.dump(model, MODEL_PATH)
    joblib.dump(scaler, SCALER_PATH)
    
    # Print accuracy
    accuracy = model.score(X_test_scaled, y_test)
    print(f"Model trained with accuracy: {accuracy:.2f}")
    
    return model, scaler

def load_model():
    """Load the trained model and scaler"""
    if os.path.exists(MODEL_PATH) and os.path.exists(SCALER_PATH):
        model = joblib.load(MODEL_PATH)
        scaler = joblib.load(SCALER_PATH)
        return model, scaler
    else:
        # Train model if not exists
        return train_model()

def predict_disease_risk(temperature, humidity, ammonia_level, feed_intake, mortality_rate):
    """Predict disease risk for given parameters"""
    try:
        # Load the model and scaler
        model, scaler = load_model()
        
        # Prepare the input data
        input_data = np.array([[temperature, humidity, ammonia_level, feed_intake, mortality_rate]])
        input_data_scaled = scaler.transform(input_data)
        
        # Make prediction
        prediction = model.predict(input_data_scaled)[0]
        probability = model.predict_proba(input_data_scaled)[0]
        
        # Map prediction to labels
        risk_labels = ['Healthy', 'Moderate Risk', 'High Risk']
        risk_label = risk_labels[prediction]
        
        # Get confidence (max probability)
        confidence = max(probability) * 100
        
        return risk_label, confidence
    except Exception as e:
        print(f"Error in prediction: {e}")
        return "Unknown", 0

# Train the model when this module is imported
if __name__ == "__main__":
    train_model()