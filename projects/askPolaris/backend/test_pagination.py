#!/usr/bin/env python3
"""
Test script for chat pagination functionality.
Run this to verify the pagination endpoints work correctly.
"""

import requests
import json
from datetime import datetime

# Configuration
BASE_URL = "http://localhost:5001"
TEST_USER_ID = "SF148"
TEST_SESSION_ID = None

def get_existing_user():
    """Try to get an existing user from the system to use for testing"""
    try:
        # First, try the manually configured user ID
        if TEST_USER_ID != "test_user_pagination":
            print(f"🔍 Testing manually configured user: {TEST_USER_ID}")
            # Try to create a test session to see if user exists
            response = requests.post(f"{BASE_URL}/api/chat/session", 
                                   json={"userId": TEST_USER_ID})
            if response.status_code == 200:
                print(f"✅ Manually configured user works: {TEST_USER_ID}")
                return TEST_USER_ID
            else:
                print(f"❌ Manually configured user failed: {response.text}")
        
        # Try to get user sessions to see if any users exist
        response = requests.get(f"{BASE_URL}/api/chat/sessions/dummy")
        # If this doesn't error out, we know the endpoint works
        
        # Let's try a few common test user IDs that might exist
        test_users = ["admin", "test", "user1", "testuser", "demo"]
        
        for user_id in test_users:
            # Test by trying to create a session instead of just checking sessions
            response = requests.post(f"{BASE_URL}/api/chat/session", 
                                   json={"userId": user_id})
            if response.status_code == 200:
                print(f"✅ Found working user: {user_id}")
                return user_id
            else:
                print(f"❌ User {user_id} failed: {response.status_code}")
                
        # If no existing users found, we'll need to use a different approach
        print("⚠️  No existing users found. Using direct database approach...")
        return None
        
    except Exception as e:
        print(f"⚠️  Could not check for existing users: {e}")
        return None

def create_test_user():
    """Create a test user in the profiles table if needed"""
    try:
        # Try to create a minimal user profile
        # Note: This would require access to the profiles endpoint
        # For now, we'll skip this and use manual approach
        print("⚠️  Test user creation not implemented - manual setup required")
        return False
    except Exception as e:
        print(f"❌ Could not create test user: {e}")
        return False

def test_pagination_with_manual_session():
    """Test pagination using a manually created session with direct save calls"""
    print("🧪 Testing Chat Pagination Functionality (Manual Session)")
    print("=" * 60)
    
    # Use the existing session ID that was provided
    print(f"1. Using existing session: {TEST_SESSION_ID}")
    print(f"   Using user ID: {TEST_USER_ID}")
    
    # Add test messages to the existing session
    print("\n2. Adding test messages to existing session...")
    for i in range(1, 26):  # Add 25 messages (total 25 exchanges = 50 messages)
        user_msg = f"Test message {i} - This is a test message for pagination testing."
        bot_response = f"Bot response {i} - This is an automated response to test message {i}."
        
        response = requests.post(f"{BASE_URL}/api/chat/save",
                               json={
                                   "UserID": TEST_USER_ID,
                                   "UserMessage": user_msg,
                                   "BotResponse": bot_response,
                                   "SessionID": TEST_SESSION_ID
                               })
        
        if response.status_code != 200:
            print(f"❌ Failed to save message {i}: {response.text}")
            return False
            
        if i % 5 == 0:
            print(f"   Added {i} messages...")
    
    print(f"✅ Added 25 chat exchanges (50 total messages)")
    
    # Continue with the rest of the test
    return continue_pagination_test()

def continue_pagination_test():
    """Continue with the pagination testing after session is created"""
    
    # Step 3: Test regular (non-paginated) endpoint
    print("\n3. Testing regular endpoint...")
    response = requests.get(f"{BASE_URL}/api/chat/history/{TEST_SESSION_ID}")
    
    if response.status_code != 200:
        print(f"❌ Failed to get regular history: {response.text}")
        return False
        
    regular_messages = response.json()
    print(f"✅ Regular endpoint returned {len(regular_messages)} messages")
    
    # Step 4: Test paginated endpoint - first page
    print("\n4. Testing paginated endpoint (page 0, limit 20)...")
    response = requests.get(f"{BASE_URL}/api/chat/history/{TEST_SESSION_ID}/paginated?page=0&limit=20")
    
    if response.status_code != 200:
        print(f"❌ Failed to get paginated history: {response.text}")
        return False
        
    page_0_data = response.json()
    print(f"✅ Page 0: {len(page_0_data['messages'])} messages")
    print(f"   Has more: {page_0_data['hasMore']}")
    print(f"   Total count: {page_0_data['totalCount']}")
    print(f"   Page: {page_0_data['page']}")
    
    # Step 5: Test paginated endpoint - second page
    print("\n5. Testing paginated endpoint (page 1, limit 20)...")
    response = requests.get(f"{BASE_URL}/api/chat/history/{TEST_SESSION_ID}/paginated?page=1&limit=20")
    
    if response.status_code != 200:
        print(f"❌ Failed to get page 1: {response.text}")
        return False
        
    page_1_data = response.json()
    print(f"✅ Page 1: {len(page_1_data['messages'])} messages")
    print(f"   Has more: {page_1_data['hasMore']}")
    print(f"   Total count: {page_1_data['totalCount']}")
    
    # Step 6: Test paginated endpoint - third page
    print("\n6. Testing paginated endpoint (page 2, limit 20)...")
    response = requests.get(f"{BASE_URL}/api/chat/history/{TEST_SESSION_ID}/paginated?page=2&limit=20")
    
    if response.status_code != 200:
        print(f"❌ Failed to get page 2: {response.text}")
        return False
        
    page_2_data = response.json()
    print(f"✅ Page 2: {len(page_2_data['messages'])} messages")
    print(f"   Has more: {page_2_data['hasMore']}")
    print(f"   Total count: {page_2_data['totalCount']}")
    
    # Step 7: Verify data consistency
    print("\n7. Verifying data consistency...")
    
    # Check total counts match
    if page_0_data['totalCount'] != len(regular_messages):
        print(f"❌ Total count mismatch: paginated={page_0_data['totalCount']}, regular={len(regular_messages)}")
        return False
        
    # Check page sizes
    expected_page_0_size = min(20, page_0_data['totalCount'])
    expected_page_1_size = min(20, max(0, page_0_data['totalCount'] - 20))
    expected_page_2_size = min(20, max(0, page_0_data['totalCount'] - 40))
    
    if len(page_0_data['messages']) != expected_page_0_size:
        print(f"❌ Page 0 size mismatch: got {len(page_0_data['messages'])}, expected {expected_page_0_size}")
        return False
        
    if len(page_1_data['messages']) != expected_page_1_size:
        print(f"❌ Page 1 size mismatch: got {len(page_1_data['messages'])}, expected {expected_page_1_size}")
        return False
        
    # Check hasMore flags
    if page_0_data['totalCount'] > 20 and not page_0_data['hasMore']:
        print("❌ Page 0 should have hasMore=True")
        return False
        
    if page_1_data['totalCount'] <= 40 and page_1_data['hasMore']:
        print("❌ Page 1 should have hasMore=False")
        return False
    
    print("✅ Data consistency checks passed")
    
    # Step 8: Test edge cases
    print("\n8. Testing edge cases...")
    
    # Test invalid page number
    response = requests.get(f"{BASE_URL}/api/chat/history/{TEST_SESSION_ID}/paginated?page=-1&limit=20")
    if response.status_code == 200:
        data = response.json()
        if data['page'] != 0:
            print("❌ Negative page number should default to 0")
            return False
        print("✅ Negative page number handled correctly")
    
    # Test excessive limit
    response = requests.get(f"{BASE_URL}/api/chat/history/{TEST_SESSION_ID}/paginated?page=0&limit=200")
    if response.status_code == 200:
        data = response.json()
        if data['limit'] > 100:
            print("❌ Excessive limit should be capped at 100")
            return False
        print("✅ Excessive limit handled correctly")
    
    print("\n" + "=" * 60)
    print("🎉 All pagination tests passed!")
    print(f"📊 Session {TEST_SESSION_ID} has {page_0_data['totalCount']} total messages")
    print("💡 You can now enable ENABLE_LAZY_LOADING=true in the frontend")
    return True

def test_pagination():
    """Original test function - tries to create session directly"""
    global TEST_SESSION_ID
    
    print("🧪 Testing Chat Pagination Functionality")
    print("=" * 50)
    
    # Step 1: Create a new session
    print("1. Creating new session...")
    response = requests.post(f"{BASE_URL}/api/chat/session", 
                           json={"userId": TEST_USER_ID})
    
    if response.status_code != 200:
        print(f"❌ Failed to create session: {response.text}")
        return False
        
    TEST_SESSION_ID = response.json()["sessionId"]
    print(f"✅ Created session: {TEST_SESSION_ID}")
    
    # Step 2: Add multiple messages to test pagination
    print("\n2. Adding test messages...")
    for i in range(1, 26):  # Add 25 messages (50 total with responses)
        user_msg = f"Test message {i} - This is a test message for pagination testing."
        bot_response = f"Bot response {i} - This is an automated response to test message {i}."
        
        response = requests.post(f"{BASE_URL}/api/chat/save",
                               json={
                                   "UserID": TEST_USER_ID,
                                   "UserMessage": user_msg,
                                   "BotResponse": bot_response,
                                   "SessionID": TEST_SESSION_ID
                               })
        
        if response.status_code != 200:
            print(f"❌ Failed to save message {i}: {response.text}")
            return False
            
        if i % 5 == 0:
            print(f"   Added {i} messages...")
    
    print(f"✅ Added 25 chat exchanges (50 total messages)")
    
    return continue_pagination_test()

if __name__ == "__main__":
    try:
        # Try the manual approach first
        success = test_pagination_with_manual_session()
        if not success:
            print("\n" + "=" * 60)
            print("❌ Tests failed. Please check the solutions above.")
    except requests.exceptions.ConnectionError:
        print("❌ Could not connect to backend server at http://localhost:5001")
        print("   Make sure your Flask server is running")
    except Exception as e:
        print(f"❌ Test failed with error: {e}")
        import traceback
        traceback.print_exc()