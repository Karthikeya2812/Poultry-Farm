from django.shortcuts import render
from django.http import JsonResponse
from django.conf import settings
import json
import base64
import requests
import os
import time
import re
import google.generativeai as genai
from PIL import Image

def home(request):
    return render(request, 'home/index.html')

def dashboard(request):
    return render(request, 'dashboard.html')

def predict_risk(request):
    if request.method == 'POST':
        try:
            # Get data from request
            data = json.loads(request.body)
            
            # Extract parameters
            temperature = float(data.get('temperature', 0))
            humidity = float(data.get('humidity', 0))
            ammonia_level = float(data.get('ammonia_level', 0))
            feed_intake = float(data.get('feed_intake', 0))
            mortality_rate = float(data.get('mortality_rate', 0))
            
            # Make prediction using rule-based system for demonstration
            result = predict_disease_risk(temperature, humidity, ammonia_level, feed_intake, mortality_rate)
            
            # Return JSON response
            return JsonResponse(result)
        except Exception as e:
            return JsonResponse({'error': str(e)}, status=400)
    
    return JsonResponse({'error': 'Invalid request method'}, status=405)

def analyze_poultry_image(request):
    if request.method == 'POST':
        try:
            # Get the image data from the request
            image_data = request.FILES.get('image')
            
            if not image_data:
                return JsonResponse({'error': 'No image provided'}, status=400)
            
            # Configure Gemini API
            genai.configure(api_key=settings.GEMINI_API_KEY)
            
            # Load the image
            image = Image.open(image_data)
            
            # Initialize the Gemini model - prioritize free-tier models
            model = None
            try:
                # List all available models
                available_models = list(genai.list_models())
                
                # Find models that support generateContent (for vision tasks)
                # Exclude experimental models (they often have quota restrictions)
                vision_models = []
                free_tier_models = []
                
                for m in available_models:
                    if hasattr(m, 'supported_generation_methods') and 'generateContent' in m.supported_generation_methods:
                        # Extract just the model name (remove the full path)
                        model_name = m.name.split('/')[-1] if '/' in m.name else m.name
                        vision_models.append(model_name)
                        
                        # Prioritize free-tier models (exclude experimental/exp models)
                        if 'exp' not in model_name.lower() and 'experimental' not in model_name.lower():
                            free_tier_models.append(model_name)
                
                if not vision_models:
                    raise Exception('No models with generateContent support found. Available models: ' + 
                                  ', '.join([m.name for m in available_models[:5]]))
                
                # Try free-tier models first (most reliable for free API keys)
                preferred_order = ['gemini-pro', 'gemini-pro-vision', 'gemini-1.0-pro', 'gemini-1.5-flash']
                
                # First try free-tier preferred models
                for preferred in preferred_order:
                    if preferred in free_tier_models:
                        model = genai.GenerativeModel(preferred)
                        break
                
                # If no free-tier preferred model, try any free-tier model
                if model is None and free_tier_models:
                    model = genai.GenerativeModel(free_tier_models[0])
                
                # Last resort: use any available model (may have quota restrictions)
                if model is None:
                    model = genai.GenerativeModel(vision_models[0])
                    
            except Exception as e:
                # If listing fails, try common free-tier model names as fallback
                fallback_models = ['gemini-pro', 'gemini-pro-vision']
                for model_name in fallback_models:
                    try:
                        model = genai.GenerativeModel(model_name)
                        break
                    except Exception:
                        continue
                
                if model is None:
                    raise Exception(f'Failed to find available model. Error: {str(e)}. Please check your API key.')
            
            # Create a detailed prompt for poultry health analysis
            prompt = """Analyze this poultry image and provide a comprehensive health assessment. 
            Look for:
            1. Signs of disease or illness (discoloration, lesions, abnormal posture, etc.)
            2. Overall health condition of the bird(s)
            3. Environmental conditions visible in the image
            4. Any visible injuries or abnormalities
            5. Behavioral indicators of health
            
            Provide:
            - A detailed analysis of what you observe
            - Health status assessment (Healthy, At Risk, or Concerning)
            - Specific recommendations for care if any issues are detected
            
            Be specific and professional in your analysis."""
            
            # Generate analysis using Gemini with retry logic for rate limits
            max_retries = 3
            retry_delay = 2  # Start with 2 seconds
            response = None
            
            for attempt in range(max_retries):
                try:
                    response = model.generate_content([prompt, image])
                    break  # Success, exit retry loop
                except Exception as e:
                    error_str = str(e)
                    # Check if it's a rate limit error (429)
                    if '429' in error_str or 'quota' in error_str.lower() or 'rate limit' in error_str.lower():
                        if attempt < max_retries - 1:
                            # Extract retry delay from error if available
                            if 'retry_delay' in error_str or 'retry in' in error_str.lower():
                                # Try to extract seconds from error message
                                delay_match = re.search(r'(\d+\.?\d*)\s*[sS]', error_str)
                                if delay_match:
                                    retry_delay = float(delay_match.group(1)) + 1
                                else:
                                    retry_delay = retry_delay * 2  # Exponential backoff
                            else:
                                retry_delay = retry_delay * 2  # Exponential backoff
                            
                            time.sleep(min(retry_delay, 60))  # Cap at 60 seconds
                            continue
                        else:
                            # Provide helpful error message with guidance
                            error_msg = (
                                "⚠️ API Quota Exceeded\n\n"
                                "You've reached your free tier quota limit for today.\n\n"
                                "Options:\n"
                                "1. Wait for the quota to reset (usually resets daily)\n"
                                "2. Check your usage: https://ai.dev/usage?tab=rate-limit\n"
                                "3. Consider upgrading your plan for more requests\n\n"
                                f"Technical details: {error_str[:150]}"
                            )
                            raise Exception(error_msg)
                    else:
                        # Not a rate limit error, raise immediately
                        raise
            
            if response is None:
                raise Exception('Failed to generate analysis after retries.')
            
            # Parse the response
            analysis_text = response.text
            
            # Extract recommendations (simple parsing - you can enhance this)
            recommendations = []
            if 'recommendation' in analysis_text.lower() or 'suggest' in analysis_text.lower():
                # Try to extract recommendations from the response
                lines = analysis_text.split('\n')
                for line in lines:
                    if any(keyword in line.lower() for keyword in ['recommend', 'suggest', 'should', 'ensure', 'maintain', 'monitor']):
                        if line.strip() and len(line.strip()) > 10:
                            recommendations.append(line.strip())
            
            # If no specific recommendations found, add general ones
            if not recommendations:
                recommendations = [
                    'Continue monitoring the poultry regularly',
                    'Maintain proper hygiene and sanitation',
                    'Ensure adequate nutrition and water supply',
                    'Consult with a veterinarian if concerns persist'
                ]
            
            # Determine health status from analysis
            analysis_lower = analysis_text.lower()
            if any(word in analysis_lower for word in ['healthy', 'normal', 'good condition', 'no signs']):
                health_status = 'Healthy'
            elif any(word in analysis_lower for word in ['concern', 'risk', 'abnormal', 'disease', 'illness', 'symptom']):
                health_status = 'At Risk'
            else:
                health_status = 'Needs Further Assessment'
            
            response_data = {
                'status': 'success',
                'analysis': analysis_text,
                'health_status': health_status,
                'recommendations': recommendations[:5]  # Limit to 5 recommendations
            }
            
            return JsonResponse(response_data)
            
        except Exception as e:
            return JsonResponse({'error': f'Error analyzing image: {str(e)}'}, status=500)
    
    return JsonResponse({'error': 'Invalid request method'}, status=405)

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
            "Continue good farm management practices",
            "Regularly monitor environmental conditions",
            "Maintain appropriate hygiene standards"
        ]
    
    return {
        'risk_level': risk_label,
        'confidence': confidence,
        'recommendations': recommendations
    }