#!/usr/bin/env python3
"""
Comprehensive Backend API Tests for Offshore Tycoon Game
Tests all core endpoints for game state, contracts, and analytics
"""

import requests
import json
import time
from datetime import datetime
from typing import Dict, Any

# Configuration
BASE_URL = "https://offshore-tycoon.preview.emergentagent.com/api"
PLAYER_ID = "player_1"

class OffshoreTycoonAPITester:
    def __init__(self):
        self.base_url = BASE_URL
        self.player_id = PLAYER_ID
        self.session = requests.Session()
        self.test_results = []
        self.contract_id = None
        
    def log_test(self, test_name: str, success: bool, details: str = "", response_data: Any = None):
        """Log test results"""
        result = {
            "test": test_name,
            "success": success,
            "details": details,
            "timestamp": datetime.now().isoformat(),
            "response_data": response_data
        }
        self.test_results.append(result)
        status = "✅ PASS" if success else "❌ FAIL"
        print(f"{status} {test_name}: {details}")
        
    def test_health_check(self):
        """Test basic health check endpoint"""
        try:
            response = self.session.get(f"{self.base_url}/")
            
            if response.status_code == 200:
                data = response.json()
                if "message" in data and "version" in data:
                    self.log_test("Health Check", True, f"API running version {data.get('version')}", data)
                else:
                    self.log_test("Health Check", False, "Missing expected fields in response", data)
            else:
                self.log_test("Health Check", False, f"HTTP {response.status_code}: {response.text}")
                
        except Exception as e:
            self.log_test("Health Check", False, f"Connection error: {str(e)}")
    
    def test_game_state_creation(self):
        """Test creating/saving game state"""
        try:
            game_state_data = {
                "playerId": self.player_id,
                "money": 75000,
                "reputation": 15,
                "totalContracts": 2,
                "completedContracts": 1
            }
            
            response = self.session.post(
                f"{self.base_url}/game-state",
                json=game_state_data,
                headers={"Content-Type": "application/json"}
            )
            
            if response.status_code == 200:
                data = response.json()
                if (data.get("playerId") == self.player_id and 
                    data.get("money") == 75000 and
                    data.get("reputation") == 15):
                    self.log_test("Game State Creation", True, "Game state saved successfully", data)
                else:
                    self.log_test("Game State Creation", False, "Response data doesn't match input", data)
            else:
                self.log_test("Game State Creation", False, f"HTTP {response.status_code}: {response.text}")
                
        except Exception as e:
            self.log_test("Game State Creation", False, f"Error: {str(e)}")
    
    def test_game_state_retrieval(self):
        """Test retrieving game state"""
        try:
            response = self.session.get(f"{self.base_url}/game-state/{self.player_id}")
            
            if response.status_code == 200:
                data = response.json()
                if (data.get("playerId") == self.player_id and 
                    "money" in data and "reputation" in data):
                    self.log_test("Game State Retrieval", True, f"Retrieved state: Money={data.get('money')}, Rep={data.get('reputation')}", data)
                else:
                    self.log_test("Game State Retrieval", False, "Missing required fields in response", data)
            else:
                self.log_test("Game State Retrieval", False, f"HTTP {response.status_code}: {response.text}")
                
        except Exception as e:
            self.log_test("Game State Retrieval", False, f"Error: {str(e)}")
    
    def test_contract_creation(self):
        """Test creating a new contract"""
        try:
            contract_data = {
                "playerId": self.player_id,
                "title": "ROV Inspection",
                "type": "rov",
                "description": "Deep water ROV inspection of offshore platform structural integrity",
                "reward": 50000,
                "duration": 2.0,
                "riskLevel": "low",
                "reputationGain": 5
            }
            
            response = self.session.post(
                f"{self.base_url}/contracts",
                json=contract_data,
                headers={"Content-Type": "application/json"}
            )
            
            if response.status_code == 200:
                data = response.json()
                if (data.get("title") == "ROV Inspection" and 
                    data.get("reward") == 50000 and
                    "id" in data):
                    self.contract_id = data["id"]  # Store for later tests
                    self.log_test("Contract Creation", True, f"Contract created with ID: {self.contract_id}", data)
                else:
                    self.log_test("Contract Creation", False, "Response data doesn't match input", data)
            else:
                self.log_test("Contract Creation", False, f"HTTP {response.status_code}: {response.text}")
                
        except Exception as e:
            self.log_test("Contract Creation", False, f"Error: {str(e)}")
    
    def test_get_player_contracts(self):
        """Test retrieving player contracts"""
        try:
            response = self.session.get(f"{self.base_url}/contracts/{self.player_id}")
            
            if response.status_code == 200:
                data = response.json()
                if isinstance(data, list):
                    contract_count = len(data)
                    self.log_test("Get Player Contracts", True, f"Retrieved {contract_count} contracts", {"count": contract_count, "contracts": data})
                else:
                    self.log_test("Get Player Contracts", False, "Response is not a list", data)
            else:
                self.log_test("Get Player Contracts", False, f"HTTP {response.status_code}: {response.text}")
                
        except Exception as e:
            self.log_test("Get Player Contracts", False, f"Error: {str(e)}")
    
    def test_start_contract(self):
        """Test starting a contract"""
        if not self.contract_id:
            self.log_test("Start Contract", False, "No contract ID available from previous test")
            return
            
        try:
            response = self.session.put(f"{self.base_url}/contracts/{self.contract_id}/start")
            
            if response.status_code == 200:
                data = response.json()
                if data.get("isActive") == True and "startTime" in data:
                    self.log_test("Start Contract", True, f"Contract started successfully", data)
                else:
                    self.log_test("Start Contract", False, "Contract not marked as active or missing startTime", data)
            else:
                self.log_test("Start Contract", False, f"HTTP {response.status_code}: {response.text}")
                
        except Exception as e:
            self.log_test("Start Contract", False, f"Error: {str(e)}")
    
    def test_update_contract_progress(self):
        """Test updating contract progress"""
        if not self.contract_id:
            self.log_test("Update Contract Progress", False, "No contract ID available from previous test")
            return
            
        try:
            # Test with 50% progress
            progress_value = 50.0
            response = self.session.put(
                f"{self.base_url}/contracts/{self.contract_id}/progress",
                params={"progress": progress_value}
            )
            
            if response.status_code == 200:
                data = response.json()
                if data.get("progress") == progress_value:
                    self.log_test("Update Contract Progress", True, f"Progress updated to {progress_value}%", data)
                else:
                    self.log_test("Update Contract Progress", False, f"Progress not updated correctly. Expected {progress_value}, got {data.get('progress')}", data)
            else:
                self.log_test("Update Contract Progress", False, f"HTTP {response.status_code}: {response.text}")
                
        except Exception as e:
            self.log_test("Update Contract Progress", False, f"Error: {str(e)}")
    
    def test_complete_contract(self):
        """Test completing a contract"""
        if not self.contract_id:
            self.log_test("Complete Contract", False, "No contract ID available from previous test")
            return
            
        try:
            response = self.session.post(f"{self.base_url}/contracts/{self.contract_id}/complete")
            
            if response.status_code == 200:
                data = response.json()
                if "message" in data and "reward" in data:
                    self.log_test("Complete Contract", True, f"Contract completed. Reward: {data.get('reward')}", data)
                else:
                    self.log_test("Complete Contract", False, "Missing expected fields in completion response", data)
            else:
                self.log_test("Complete Contract", False, f"HTTP {response.status_code}: {response.text}")
                
        except Exception as e:
            self.log_test("Complete Contract", False, f"Error: {str(e)}")
    
    def test_get_completed_contracts(self):
        """Test retrieving completed contracts"""
        try:
            response = self.session.get(f"{self.base_url}/completed-contracts/{self.player_id}")
            
            if response.status_code == 200:
                data = response.json()
                if isinstance(data, list):
                    completed_count = len(data)
                    self.log_test("Get Completed Contracts", True, f"Retrieved {completed_count} completed contracts", {"count": completed_count, "contracts": data})
                else:
                    self.log_test("Get Completed Contracts", False, "Response is not a list", data)
            else:
                self.log_test("Get Completed Contracts", False, f"HTTP {response.status_code}: {response.text}")
                
        except Exception as e:
            self.log_test("Get Completed Contracts", False, f"Error: {str(e)}")
    
    def test_player_statistics(self):
        """Test retrieving player statistics"""
        try:
            response = self.session.get(f"{self.base_url}/stats/{self.player_id}")
            
            if response.status_code == 200:
                data = response.json()
                required_fields = ["playerId", "currentMoney", "currentReputation", "totalEarnings", "completedContracts"]
                
                if all(field in data for field in required_fields):
                    self.log_test("Player Statistics", True, f"Stats retrieved: Money={data.get('currentMoney')}, Rep={data.get('currentReputation')}, Earnings={data.get('totalEarnings')}", data)
                else:
                    missing_fields = [field for field in required_fields if field not in data]
                    self.log_test("Player Statistics", False, f"Missing required fields: {missing_fields}", data)
            else:
                self.log_test("Player Statistics", False, f"HTTP {response.status_code}: {response.text}")
                
        except Exception as e:
            self.log_test("Player Statistics", False, f"Error: {str(e)}")
    
    def run_all_tests(self):
        """Run all API tests in sequence"""
        print(f"🚀 Starting Offshore Tycoon API Tests")
        print(f"📍 Base URL: {self.base_url}")
        print(f"👤 Player ID: {self.player_id}")
        print("=" * 60)
        
        # Run tests in logical order
        self.test_health_check()
        self.test_game_state_creation()
        self.test_game_state_retrieval()
        self.test_contract_creation()
        self.test_get_player_contracts()
        self.test_start_contract()
        self.test_update_contract_progress()
        self.test_complete_contract()
        self.test_get_completed_contracts()
        self.test_player_statistics()
        
        # Summary
        print("\n" + "=" * 60)
        print("📊 TEST SUMMARY")
        print("=" * 60)
        
        passed = sum(1 for result in self.test_results if result["success"])
        total = len(self.test_results)
        
        print(f"✅ Passed: {passed}/{total}")
        print(f"❌ Failed: {total - passed}/{total}")
        
        if total - passed > 0:
            print("\n🔍 FAILED TESTS:")
            for result in self.test_results:
                if not result["success"]:
                    print(f"  • {result['test']}: {result['details']}")
        
        return passed == total

if __name__ == "__main__":
    tester = OffshoreTycoonAPITester()
    success = tester.run_all_tests()
    
    if success:
        print("\n🎉 All tests passed! Backend API is working correctly.")
    else:
        print("\n⚠️  Some tests failed. Check the details above.")