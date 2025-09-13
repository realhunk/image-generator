import requests
import sys
import json
import base64
from datetime import datetime
import time

class NanoBananaAPITester:
    def __init__(self, base_url="https://banana-imager.preview.emergentagent.com/api"):
        self.base_url = base_url
        self.tests_run = 0
        self.tests_passed = 0
        self.generated_image_id = None

    def run_test(self, name, method, endpoint, expected_status, data=None, files=None, timeout=60):
        """Run a single API test"""
        url = f"{self.base_url}/{endpoint}" if endpoint else self.base_url
        headers = {'Content-Type': 'application/json'} if not files else {}

        self.tests_run += 1
        print(f"\n🔍 Testing {name}...")
        print(f"URL: {url}")
        
        try:
            if method == 'GET':
                response = requests.get(url, headers=headers, timeout=timeout)
            elif method == 'POST':
                if files:
                    response = requests.post(url, files=files, data=data, timeout=timeout)
                else:
                    response = requests.post(url, json=data, headers=headers, timeout=timeout)
            elif method == 'DELETE':
                response = requests.delete(url, headers=headers, timeout=timeout)

            success = response.status_code == expected_status
            if success:
                self.tests_passed += 1
                print(f"✅ Passed - Status: {response.status_code}")
                try:
                    response_data = response.json()
                    if isinstance(response_data, dict) and len(str(response_data)) < 500:
                        print(f"Response: {response_data}")
                    elif isinstance(response_data, list):
                        print(f"Response: List with {len(response_data)} items")
                    else:
                        print("Response: Large data object received")
                except:
                    print(f"Response: {response.text[:200]}...")
            else:
                print(f"❌ Failed - Expected {expected_status}, got {response.status_code}")
                print(f"Response: {response.text[:500]}")

            return success, response.json() if response.text and response.text.strip() else {}

        except requests.exceptions.Timeout:
            print(f"❌ Failed - Request timed out after {timeout} seconds")
            return False, {}
        except Exception as e:
            print(f"❌ Failed - Error: {str(e)}")
            return False, {}

    def test_health_check(self):
        """Test the health check endpoint"""
        success, response = self.run_test(
            "Health Check",
            "GET",
            "",
            200
        )
        return success

    def test_generate_image(self):
        """Test image generation"""
        success, response = self.run_test(
            "Generate Image",
            "POST",
            "generate-image",
            200,
            data={
                "prompt": "A futuristic city with flying cars at sunset",
                "width": 1024,
                "height": 1024
            },
            timeout=120  # AI generation can take time
        )
        
        if success and 'id' in response:
            self.generated_image_id = response['id']
            print(f"Generated image ID: {self.generated_image_id}")
            
            # Verify response structure
            required_fields = ['id', 'prompt', 'image_url', 'timestamp', 'type']
            for field in required_fields:
                if field not in response:
                    print(f"❌ Missing field in response: {field}")
                    return False
            
            # Verify image_url is a data URL
            if not response['image_url'].startswith('data:image/'):
                print(f"❌ Invalid image_url format: {response['image_url'][:50]}...")
                return False
                
            print(f"✅ Image generated successfully with type: {response['type']}")
            
        return success

    def create_test_image_base64(self):
        """Create a simple test image in base64 format"""
        # Create a minimal PNG image (1x1 pixel red)
        png_data = base64.b64encode(
            b'\x89PNG\r\n\x1a\n\x00\x00\x00\rIHDR\x00\x00\x00\x01\x00\x00\x00\x01\x08\x02\x00\x00\x00\x90wS\xde\x00\x00\x00\tpHYs\x00\x00\x0b\x13\x00\x00\x0b\x13\x01\x00\x9a\x9c\x18\x00\x00\x00\x0cIDATx\x9cc\xf8\x00\x00\x00\x01\x00\x01\x00\x00\x00\x00\x07\n\xcb\x00\x00\x00\x00IEND\xaeB`\x82'
        ).decode('utf-8')
        return png_data

    def test_edit_image(self):
        """Test image editing"""
        test_image_base64 = self.create_test_image_base64()
        
        success, response = self.run_test(
            "Edit Image",
            "POST",
            "edit-image",
            200,
            data={
                "prompt": "Add rainbow colors to the sky",
                "image_data": test_image_base64
            },
            timeout=120  # AI editing can take time
        )
        
        if success:
            # Verify response structure
            required_fields = ['id', 'prompt', 'image_url', 'timestamp', 'type']
            for field in required_fields:
                if field not in response:
                    print(f"❌ Missing field in response: {field}")
                    return False
            
            # Verify this is an edit type
            if response['type'] != 'edit':
                print(f"❌ Expected type 'edit', got: {response['type']}")
                return False
                
            print(f"✅ Image edited successfully with type: {response['type']}")
            
        return success

    def test_get_images(self):
        """Test getting all images"""
        success, response = self.run_test(
            "Get All Images",
            "GET",
            "images",
            200
        )
        
        if success:
            if not isinstance(response, list):
                print(f"❌ Expected list response, got: {type(response)}")
                return False
            
            print(f"✅ Retrieved {len(response)} images from gallery")
            
            # If we have images, verify structure of first one
            if len(response) > 0:
                first_image = response[0]
                required_fields = ['id', 'prompt', 'image_url', 'timestamp', 'type']
                for field in required_fields:
                    if field not in first_image:
                        print(f"❌ Missing field in image object: {field}")
                        return False
                print("✅ Image objects have correct structure")
        
        return success

    def test_delete_image(self):
        """Test deleting an image"""
        if not self.generated_image_id:
            print("⚠️ Skipping delete test - no generated image ID available")
            return True
        
        success, response = self.run_test(
            "Delete Image",
            "DELETE",
            f"images/{self.generated_image_id}",
            200
        )
        
        if success:
            if 'message' in response and 'deleted' in response['message'].lower():
                print("✅ Image deleted successfully")
            else:
                print(f"⚠️ Unexpected delete response: {response}")
        
        return success

    def test_delete_nonexistent_image(self):
        """Test deleting a non-existent image"""
        fake_id = "non-existent-id-12345"
        success, response = self.run_test(
            "Delete Non-existent Image",
            "DELETE",
            f"images/{fake_id}",
            404
        )
        return success

def main():
    print("🚀 Starting Nano Banana API Tests")
    print("=" * 50)
    
    tester = NanoBananaAPITester()
    
    # Run all tests
    tests = [
        ("Health Check", tester.test_health_check),
        ("Generate Image", tester.test_generate_image),
        ("Edit Image", tester.test_edit_image),
        ("Get Images", tester.test_get_images),
        ("Delete Image", tester.test_delete_image),
        ("Delete Non-existent Image", tester.test_delete_nonexistent_image),
    ]
    
    for test_name, test_func in tests:
        print(f"\n{'='*20} {test_name} {'='*20}")
        try:
            test_func()
        except Exception as e:
            print(f"❌ Test {test_name} failed with exception: {str(e)}")
        
        # Add small delay between tests
        time.sleep(1)
    
    # Print final results
    print(f"\n{'='*50}")
    print(f"📊 Final Results: {tester.tests_passed}/{tester.tests_run} tests passed")
    
    if tester.tests_passed == tester.tests_run:
        print("🎉 All tests passed!")
        return 0
    else:
        print(f"❌ {tester.tests_run - tester.tests_passed} tests failed")
        return 1

if __name__ == "__main__":
    sys.exit(main())