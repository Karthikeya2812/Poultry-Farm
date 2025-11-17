"""
Test script to demonstrate the ML model functionality.
This script shows how the AI prediction would work in the Django application.
"""

def predict_disease_risk(temperature, humidity, ammonia_level, feed_intake, mortality_rate):
    """
    Simple rule-based prediction function for demonstration purposes.
    In the actual implementation, this would use a trained ML model.
    """
    # Simple rule-based system for demonstration
    risk_score = 0
    
    # Temperature risk (optimal is 20-30°C)
    if temperature < 15 or temperature > 35:
        risk_score += 1
        
    # Humidity risk (optimal is 50-70%)
    if humidity < 40 or humidity > 80:
        risk_score += 1
        
    # Ammonia risk (dangerous above 10 ppm)
    if ammonia_level > 10:
        risk_score += 2
    elif ammonia_level > 5:
        risk_score += 1
        
    # Feed intake risk (low intake indicates problems)
    if feed_intake < 70:
        risk_score += 1
        
    # Mortality rate risk
    if mortality_rate > 5:
        risk_score += 2
    elif mortality_rate > 2:
        risk_score += 1
        
    # Assign labels based on risk score
    if risk_score >= 4:
        risk_label = "High Risk"
        confidence = 90
    elif risk_score >= 2:
        risk_label = "Moderate Risk"
        confidence = 70
    else:
        risk_label = "Healthy"
        confidence = 85
    
    # Generate recommendations based on risk level
    if risk_label == "High Risk":
        recommendations = [
            "⚠ Increase ventilation immediately",
            "⚠ Check and clean water systems",
            "⚠ Isolate affected birds",
            "⚠ Consult with a veterinarian",
            "⚠ Sanitize equipment and facilities"
        ]
    elif risk_label == "Moderate Risk":
        recommendations = [
            "Monitor conditions closely",
            "Check ventilation systems",
            "Review feeding protocols",
            "Sanitize high-touch areas"
        ]
    else:
        recommendations = [
            "继续保持良好的农场管理实践",
            "定期监测环境条件",
            "维持适当的卫生标准"
        ]
    
    return {
        'risk_level': risk_label,
        'confidence': confidence,
        'recommendations': recommendations
    }

# Example usage
if __name__ == "__main__":
    # Test with sample data
    result = predict_disease_risk(
        temperature=32.5,
        humidity=85.0,
        ammonia_level=12.5,
        feed_intake=65.0,
        mortality_rate=6.2
    )
    
    print("AI Disease Risk Prediction Result:")
    print(f"Risk Level: {result['risk_level']}")
    print(f"Confidence: {result['confidence']}%")
    print("Recommendations:")
    for rec in result['recommendations']:
        print(f"  - {rec}")