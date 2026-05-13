import os
import sys

# Add current directory to path
sys.path.append(os.getcwd())

import database as db

def test_auth():
    print("Starting Auth Verification...")
    
    # Init DB
    db.init_db()
    
    # 1. Test Signup
    test_user = "testuser_" + str(os.urandom(4).hex())
    test_pass = "password123"
    
    print(f"Creating user: {test_user}...")
    success = db.create_user(test_user, test_pass)
    assert success is True, "User creation failed"
    
    # 2. Test Login
    print("Verifying login...")
    user_id = db.verify_user(test_user, test_pass)
    assert user_id is not None, "Login verification failed"
    print(f"User ID: {user_id}")
    
    # 3. Test Wrong Password
    print("Verifying wrong password fails...")
    assert db.verify_user(test_user, "wrongpass") is None, "Wrong password accepted"
    
    # 4. Test Data Isolation
    print("Testing data isolation...")
    user2 = "testuser2_" + str(os.urandom(4).hex())
    db.create_user(user2, test_pass)
    user2_id = db.verify_user(user2, test_pass)
    
    # Add expense for user 1
    db.add_expense("2024-01-01", 100.0, "Food", "User 1 expense", user_id=user_id)
    
    # Add expense for user 2
    db.add_expense("2024-01-01", 200.0, "Transport", "User 2 expense", user_id=user2_id)
    
    # Get user 1 expenses
    df1 = db.get_all_expenses(user_id=user_id)
    print(f"User 1 expenses count: {len(df1)}")
    assert len(df1) == 1, "User 1 should have 1 expense"
    assert df1.iloc[0]['amount'] == 100.0
    
    # Get user 2 expenses
    df2 = db.get_all_expenses(user_id=user2_id)
    print(f"User 2 expenses count: {len(df2)}")
    assert len(df2) == 1, "User 2 should have 1 expense"
    assert df2.iloc[0]['amount'] == 200.0
    
    print("\n✅ Verification SUCCESSFUL!")

if __name__ == "__main__":
    try:
        test_auth()
    except Exception as e:
        print(f"\n❌ Verification FAILED: {str(e)}")
        sys.exit(1)
