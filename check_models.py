import google.generativeai as genai
import os


API_KEY = "AIzaSyD7tJQ9xqtZ6ORNOhBwuRKcU5Dq6N7YuD8" 


genai.configure(api_key=API_KEY)

print("Listing available models...\n")

try:
    # This is the "Call ListModels" part
    for model in genai.list_models():
        # We only care about models that can do what we need (generateContent)
        if 'generateContent' in model.supported_generation_methods:
            print(f"Model name: {model.name}")

except Exception as e:
    print(f"An error occurred: {e}")
    print("\nPlease double-check your API key and network connection.")

print("\n---")
print("Find a model from the list above (like 'gemini-1.5-pro-latest') and use that name in app.py")