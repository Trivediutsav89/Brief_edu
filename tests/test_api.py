#!/usr/bin/env python3
"""
API Test Script for EduBrief
Tests both OpenAI and Gemini API connectivity and key validity
"""

import os

import requests
from dotenv import load_dotenv


def test_openai_api():
    """Test OpenAI API connection"""
    print("🔍 Testing OpenAI API Connection...")
    print("=" * 50)

    # Load environment variables
    load_dotenv()

    # Check if API key exists
    api_key = os.getenv("OPENAI_API_KEY")
    if not api_key:
        print("⚠️  OPENAI_API_KEY not found in environment")
        print("💡 Set it in .env file to test OpenAI")
        return False

    # Check API key format
    if not api_key.startswith("sk-"):
        print("❌ ERROR: Invalid OpenAI API key format")
        print(f"🔍 Key starts with: {api_key[:10]}...")
        print("💡 OpenAI keys should start with 'sk-'")
        return False

    print(f"✅ API Key found: {api_key[:12]}...{api_key[-4:]}")

    # Test API endpoint
    url = "https://api.openai.com/v1/models"
    headers = {"Authorization": f"Bearer {api_key}", "Content-Type": "application/json"}

    try:
        print("🌐 Testing OpenAI endpoint...")
        response = requests.get(url, headers=headers, timeout=10)

        if response.status_code == 200:
            models = response.json()
            print("✅ OpenAI API connection successful!")
            print(f"📊 Available models: {len(models.get('data', []))}")

            # Check for GPT models
            gpt_models = [m for m in models.get("data", []) if "gpt" in m.get("id", "").lower()]
            if gpt_models:
                print("✅ GPT models available:")
                for model in sorted(gpt_models, key=lambda x: x["id"])[:5]:  # Show first 5
                    print(f"   - {model['id']}")
                if len(gpt_models) > 5:
                    print(f"   ... and {len(gpt_models) - 5} more")
            else:
                print("⚠️  No GPT models found")

            return True

        elif response.status_code == 401:
            print("❌ ERROR: Invalid OpenAI API key (401 Unauthorized)")
            print("💡 Please check your API key in .env file")

        elif response.status_code == 404:
            print("❌ ERROR: OpenAI endpoint not found (404)")
            print("💡 This might indicate an API key issue")

        elif response.status_code == 429:
            print("❌ ERROR: OpenAI rate limit exceeded (429)")
            print("💡 Too many requests, try again later")

        else:
            print(f"❌ ERROR: Unexpected status code {response.status_code}")
            print(f"📝 Response: {response.text[:200]}...")

        return False

    except requests.exceptions.ConnectionError:
        print("❌ ERROR: Connection failed")
        print("💡 Check your internet connection")
        return False

    except requests.exceptions.Timeout:
        print("❌ ERROR: Request timeout")
        print("💡 Network might be slow")
        return False

    except Exception as e:
        print(f"❌ ERROR: Unexpected error: {e}")
        return False


def test_gemini_api():
    """Test Gemini API connection"""
    print("\n🔍 Testing Gemini API Connection...")
    print("=" * 50)

    load_dotenv()

    # Check if API key exists
    api_key = os.getenv("GEMINI_API_KEY")
    if not api_key:
        print("⚠️  GEMINI_API_KEY not found in environment")
        print("💡 Set it in .env file to test Gemini")
        return False

    print(f"✅ API Key found: {api_key[:12]}...{api_key[-4:]}")

    # Test API endpoint - list models
    url = "https://generativelanguage.googleapis.com/v1beta/models"
    headers = {"X-goog-api-key": api_key}

    try:
        print("🌐 Testing Gemini endpoint...")
        response = requests.get(url, headers=headers, timeout=10)

        if response.status_code == 200:
            models = response.json()
            print("✅ Gemini API connection successful!")

            model_list = models.get("models", [])
            print(f"📊 Available models: {len(model_list)}")

            # Filter for text generation models
            text_models = [
                m
                for m in model_list
                if "generateContent" in m.get("supportedGenerationMethods", [])
            ]
            if text_models:
                print("✅ Text generation models available:")
                for model in text_models[:5]:  # Show first 5
                    model_name = model.get("name", "Unknown").replace("models/", "")
                    print(f"   - {model_name}")
                if len(text_models) > 5:
                    print(f"   ... and {len(text_models) - 5} more")
            else:
                print("⚠️  No text generation models found")

            return True

        elif response.status_code == 400:
            print("❌ ERROR: Invalid Gemini API key (400 Bad Request)")
            print("💡 Please check your API key in .env file")

        elif response.status_code == 403:
            print("❌ ERROR: Gemini API access forbidden (403)")
            print("💡 Check if your API key has the required permissions")

        elif response.status_code == 429:
            print("❌ ERROR: Gemini rate limit exceeded (429)")
            print("💡 Too many requests, try again later")

        else:
            print(f"❌ ERROR: Unexpected status code {response.status_code}")
            print(f"📝 Response: {response.text[:200]}...")

        return False

    except requests.exceptions.ConnectionError:
        print("❌ ERROR: Connection failed")
        print("💡 Check your internet connection")
        return False

    except requests.exceptions.Timeout:
        print("❌ ERROR: Request timeout")
        print("💡 Network might be slow")
        return False

    except Exception as e:
        print(f"❌ ERROR: Unexpected error: {e}")
        return False


def test_openai_chat():
    """Test OpenAI chat completion"""
    print("\n🤖 Testing OpenAI Chat Completion...")
    print("=" * 50)

    load_dotenv()
    api_key = os.getenv("OPENAI_API_KEY")

    if not api_key:
        print("❌ No OpenAI API key available for chat test")
        return False

    url = "https://api.openai.com/v1/chat/completions"
    headers = {"Authorization": f"Bearer {api_key}", "Content-Type": "application/json"}

    # Try gpt-4o first, fallback to gpt-3.5-turbo
    models_to_try = ["gpt-4o", "gpt-4o-mini", "gpt-3.5-turbo"]

    for model in models_to_try:
        data = {
            "model": model,
            "messages": [
                {"role": "user", "content": "Say 'OpenAI test successful' in exactly those words."}
            ],
            "max_tokens": 10,
            "temperature": 0,
        }

        try:
            print(f"📤 Testing {model}...")
            response = requests.post(url, headers=headers, json=data, timeout=30)

            if response.status_code == 200:
                result = response.json()
                content = result.get("choices", [{}])[0].get("message", {}).get("content", "")
                print(f"✅ OpenAI chat completion successful with {model}!")
                print(f"🤖 Response: {content}")
                return True
            elif response.status_code == 404:
                print(f"⚠️  Model {model} not available, trying next...")
                continue
            else:
                print(f"❌ Chat completion failed with {model}: {response.status_code}")
                print(f"📝 Error: {response.text[:200]}...")
                continue

        except Exception as e:
            print(f"❌ Chat completion error with {model}: {e}")
            continue

    print("❌ All OpenAI models failed")
    return False


def test_gemini_chat():
    """Test Gemini chat completion"""
    print("\n🤖 Testing Gemini Content Generation...")
    print("=" * 50)

    load_dotenv()
    api_key = os.getenv("GEMINI_API_KEY")

    if not api_key:
        print("❌ No Gemini API key available for chat test")
        return False

    # Try different Gemini models
    models_to_try = ["gemini-2.0-flash", "gemini-1.5-pro", "gemini-1.5-flash"]

    for model in models_to_try:
        url = f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent"
        headers = {"Content-Type": "application/json", "X-goog-api-key": api_key}

        data = {
            "contents": [
                {"parts": [{"text": "Say 'Gemini test successful' in exactly those words."}]}
            ],
            "generationConfig": {"temperature": 0, "maxOutputTokens": 10},
        }

        try:
            print(f"📤 Testing {model}...")
            response = requests.post(url, headers=headers, json=data, timeout=30)

            if response.status_code == 200:
                result = response.json()
                if "candidates" in result and result["candidates"]:
                    content = result["candidates"][0]["content"]["parts"][0].get("text", "")
                    print(f"✅ Gemini content generation successful with {model}!")
                    print(f"🤖 Response: {content}")
                    return True
                else:
                    print(f"⚠️  No content generated by {model}, trying next...")
                    continue
            elif response.status_code == 404:
                print(f"⚠️  Model {model} not available, trying next...")
                continue
            else:
                print(f"❌ Content generation failed with {model}: {response.status_code}")
                print(f"📝 Error: {response.text[:200]}...")
                continue

        except Exception as e:
            print(f"❌ Content generation error with {model}: {e}")
            continue

    print("❌ All Gemini models failed")
    return False


def test_provider_configuration():
    """Test EduBrief provider configuration"""
    print("\n⚙️  Testing EduBrief Configuration...")
    print("=" * 50)

    load_dotenv()

    provider = os.getenv("AI_PROVIDER", "auto").lower()
    openai_key = os.getenv("OPENAI_API_KEY")
    gemini_key = os.getenv("GEMINI_API_KEY")

    print(f"🔧 AI_PROVIDER: {provider}")
    print(f"🔑 OpenAI key: {'✅ Present' if openai_key else '❌ Missing'}")
    print(f"🔑 Gemini key: {'✅ Present' if gemini_key else '❌ Missing'}")

    if not openai_key and not gemini_key:
        print("❌ ERROR: No API keys configured!")
        print("💡 Add at least one API key to your .env file")
        return False

    if provider == "openai" and not openai_key:
        print("❌ ERROR: OpenAI provider selected but no OpenAI key!")
        return False

    if provider == "gemini" and not gemini_key:
        print("❌ ERROR: Gemini provider selected but no Gemini key!")
        return False

    print("✅ Configuration looks good!")
    return True


def main():
    """Run all tests"""
    print("🧪 EduBrief Multi-Provider API Diagnostics")
    print("=" * 70)

    # Test configuration
    config_ok = test_provider_configuration()

    # Test APIs
    openai_ok = test_openai_api()
    gemini_ok = test_gemini_api()

    # Test chat completions for available providers
    openai_chat_ok = False
    gemini_chat_ok = False

    if openai_ok:
        openai_chat_ok = test_openai_chat()

    if gemini_ok:
        gemini_chat_ok = test_gemini_chat()

    # Summary
    print("\n" + "=" * 70)
    print("🎯 TEST SUMMARY")
    print("=" * 70)

    working_providers = []

    if openai_chat_ok:
        working_providers.append("OpenAI")
        print("✅ OpenAI: Fully functional")
    elif openai_ok:
        print("⚠️  OpenAI: Connection OK, but chat failed")
    else:
        print("❌ OpenAI: Not working")

    if gemini_chat_ok:
        working_providers.append("Gemini")
        print("✅ Gemini: Fully functional")
    elif gemini_ok:
        print("⚠️  Gemini: Connection OK, but generation failed")
    else:
        print("❌ Gemini: Not working")

    if working_providers:
        print(f"\n🎉 READY TO USE: {', '.join(working_providers)}")
        print("🚀 You can now run: python main.py syllabus.pdf")

        if len(working_providers) > 1:
            print("💡 Both providers work! EduBrief will use Gemini first, then OpenAI as fallback")
        elif "Gemini" in working_providers:
            print("💡 Consider setting AI_PROVIDER=gemini in .env for faster generation")
        elif "OpenAI" in working_providers:
            print("💡 Consider getting a Gemini key for faster/cheaper generation")
    else:
        print("\n❌ NO WORKING PROVIDERS")
        print("🔧 Fix the API key issues before running EduBrief")
        print("\nGet API keys from:")
        print("- OpenAI: https://platform.openai.com/api-keys")
        print("- Gemini: https://makersuite.google.com/app/apikey")

    print("\n" + "=" * 70)


if __name__ == "__main__":
    main()
