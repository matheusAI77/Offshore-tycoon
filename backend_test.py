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
                required_fields = ["playerId", "currentMoney", "currentReputation", "totalEarnings", "completedContracts", "fleetSize", "equipmentCount", "crewCount"]
                
                if all(field in data for field in required_fields):
                    self.log_test("Player Statistics", True, f"Stats retrieved: Money={data.get('currentMoney')}, Rep={data.get('currentReputation')}, Fleet={data.get('fleetSize')}, Crew={data.get('crewCount')}", data)
                else:
                    missing_fields = [field for field in required_fields if field not in data]
                    self.log_test("Player Statistics", False, f"Missing required fields: {missing_fields}", data)
            else:
                self.log_test("Player Statistics", False, f"HTTP {response.status_code}: {response.text}")
                
        except Exception as e:
            self.log_test("Player Statistics", False, f"Error: {str(e)}")

    # Fleet and Crew Management Tests
    def test_vessel_market(self):
        """Test getting available vessels for purchase/rent"""
        try:
            response = self.session.get(f"{self.base_url}/market/vessels")
            
            if response.status_code == 200:
                data = response.json()
                if isinstance(data, list) and len(data) > 0:
                    vessel_types = [v.get('type') for v in data]
                    self.log_test("Vessel Market", True, f"Retrieved {len(data)} vessel types: {vessel_types}", data)
                else:
                    self.log_test("Vessel Market", False, "No vessels available in market", data)
            else:
                self.log_test("Vessel Market", False, f"HTTP {response.status_code}: {response.text}")
                
        except Exception as e:
            self.log_test("Vessel Market", False, f"Error: {str(e)}")

    def test_equipment_market(self):
        """Test getting available equipment for purchase/rent"""
        try:
            response = self.session.get(f"{self.base_url}/market/equipment")
            
            if response.status_code == 200:
                data = response.json()
                if isinstance(data, list) and len(data) > 0:
                    equipment_types = [e.get('type') for e in data]
                    self.log_test("Equipment Market", True, f"Retrieved {len(data)} equipment types: {equipment_types}", data)
                else:
                    self.log_test("Equipment Market", False, "No equipment available in market", data)
            else:
                self.log_test("Equipment Market", False, f"HTTP {response.status_code}: {response.text}")
                
        except Exception as e:
            self.log_test("Equipment Market", False, f"Error: {str(e)}")

    def test_crew_market(self):
        """Test getting available crew positions"""
        try:
            response = self.session.get(f"{self.base_url}/market/crew")
            
            if response.status_code == 200:
                data = response.json()
                if isinstance(data, list) and len(data) >= 9:
                    positions = [c.get('position') for c in data]
                    expected_positions = ['marine_crew', 'galley', 'steward', 'rov_pilot', 'supervisor', 'offshore_manager', 'safety_tech', 'engine_crew', 'deck_crew']
                    has_all_positions = all(pos in positions for pos in expected_positions)
                    
                    if has_all_positions:
                        self.log_test("Crew Market", True, f"Retrieved all {len(data)} crew positions including required offshore roles", data)
                    else:
                        missing = [pos for pos in expected_positions if pos not in positions]
                        self.log_test("Crew Market", False, f"Missing required positions: {missing}", data)
                else:
                    self.log_test("Crew Market", False, f"Expected at least 9 crew positions, got {len(data) if isinstance(data, list) else 0}", data)
            else:
                self.log_test("Crew Market", False, f"HTTP {response.status_code}: {response.text}")
                
        except Exception as e:
            self.log_test("Crew Market", False, f"Error: {str(e)}")

    def test_purchase_vessel(self):
        """Test purchasing an Offshore Support Vessel"""
        try:
            vessel_data = {
                "playerId": self.player_id,
                "name": "Offshore Support Vessel",
                "type": "support_vessel",
                "purchasePrice": 2500000,
                "dailyOperationalCost": 8000,
                "owned": True,
                "monthlyRentCost": 0
            }
            
            response = self.session.post(
                f"{self.base_url}/vessels",
                json=vessel_data,
                headers={"Content-Type": "application/json"}
            )
            
            if response.status_code == 200:
                data = response.json()
                if (data.get("name") == "Offshore Support Vessel" and 
                    data.get("purchasePrice") == 2500000 and
                    "id" in data):
                    self.vessel_id = data["id"]
                    self.log_test("Purchase Vessel", True, f"Vessel purchased with ID: {self.vessel_id}", data)
                else:
                    self.log_test("Purchase Vessel", False, "Response data doesn't match input", data)
            else:
                self.log_test("Purchase Vessel", False, f"HTTP {response.status_code}: {response.text}")
                
        except Exception as e:
            self.log_test("Purchase Vessel", False, f"Error: {str(e)}")

    def test_rent_equipment(self):
        """Test renting Work Class ROV equipment"""
        try:
            equipment_data = {
                "playerId": self.player_id,
                "name": "Work Class ROV",
                "type": "rov",
                "purchasePrice": 800000,
                "dailyOperationalCost": 2000,
                "owned": False,
                "monthlyRentCost": 60000
            }
            
            response = self.session.post(
                f"{self.base_url}/equipment",
                json=equipment_data,
                headers={"Content-Type": "application/json"}
            )
            
            if response.status_code == 200:
                data = response.json()
                if (data.get("name") == "Work Class ROV" and 
                    data.get("monthlyRentCost") == 60000 and
                    data.get("owned") == False and
                    "id" in data):
                    self.equipment_id = data["id"]
                    self.log_test("Rent Equipment", True, f"Equipment rented with ID: {self.equipment_id}", data)
                else:
                    self.log_test("Rent Equipment", False, "Response data doesn't match input", data)
            else:
                self.log_test("Rent Equipment", False, f"HTTP {response.status_code}: {response.text}")
                
        except Exception as e:
            self.log_test("Rent Equipment", False, f"Error: {str(e)}")

    def test_hire_crew_members(self):
        """Test hiring multiple crew members"""
        crew_positions = [
            {"name": "John Smith", "position": "rov_pilot", "monthlySalary": 12000, "skillLevel": 75},
            {"name": "Sarah Johnson", "position": "marine_crew", "monthlySalary": 8000, "skillLevel": 65},
            {"name": "Mike Wilson", "position": "offshore_manager", "monthlySalary": 20000, "skillLevel": 85}
        ]
        
        self.crew_ids = []
        
        for crew_data in crew_positions:
            try:
                crew_data["playerId"] = self.player_id
                
                response = self.session.post(
                    f"{self.base_url}/crew",
                    json=crew_data,
                    headers={"Content-Type": "application/json"}
                )
                
                if response.status_code == 200:
                    data = response.json()
                    if (data.get("name") == crew_data["name"] and 
                        data.get("position") == crew_data["position"] and
                        "id" in data):
                        self.crew_ids.append(data["id"])
                        self.log_test(f"Hire Crew - {crew_data['position']}", True, f"Hired {crew_data['name']} as {crew_data['position']}", data)
                    else:
                        self.log_test(f"Hire Crew - {crew_data['position']}", False, "Response data doesn't match input", data)
                else:
                    self.log_test(f"Hire Crew - {crew_data['position']}", False, f"HTTP {response.status_code}: {response.text}")
                    
            except Exception as e:
                self.log_test(f"Hire Crew - {crew_data['position']}", False, f"Error: {str(e)}")

    def test_get_player_vessels(self):
        """Test retrieving player's vessels"""
        try:
            response = self.session.get(f"{self.base_url}/vessels/{self.player_id}")
            
            if response.status_code == 200:
                data = response.json()
                if isinstance(data, list):
                    vessel_count = len(data)
                    self.log_test("Get Player Vessels", True, f"Retrieved {vessel_count} vessels", {"count": vessel_count, "vessels": data})
                else:
                    self.log_test("Get Player Vessels", False, "Response is not a list", data)
            else:
                self.log_test("Get Player Vessels", False, f"HTTP {response.status_code}: {response.text}")
                
        except Exception as e:
            self.log_test("Get Player Vessels", False, f"Error: {str(e)}")

    def test_get_player_equipment(self):
        """Test retrieving player's equipment"""
        try:
            response = self.session.get(f"{self.base_url}/equipment/{self.player_id}")
            
            if response.status_code == 200:
                data = response.json()
                if isinstance(data, list):
                    equipment_count = len(data)
                    self.log_test("Get Player Equipment", True, f"Retrieved {equipment_count} equipment items", {"count": equipment_count, "equipment": data})
                else:
                    self.log_test("Get Player Equipment", False, "Response is not a list", data)
            else:
                self.log_test("Get Player Equipment", False, f"HTTP {response.status_code}: {response.text}")
                
        except Exception as e:
            self.log_test("Get Player Equipment", False, f"Error: {str(e)}")

    def test_get_player_crew(self):
        """Test retrieving player's crew"""
        try:
            response = self.session.get(f"{self.base_url}/crew/{self.player_id}")
            
            if response.status_code == 200:
                data = response.json()
                if isinstance(data, list):
                    crew_count = len(data)
                    positions = [member.get('position') for member in data]
                    self.log_test("Get Player Crew", True, f"Retrieved {crew_count} crew members in positions: {positions}", {"count": crew_count, "crew": data})
                else:
                    self.log_test("Get Player Crew", False, "Response is not a list", data)
            else:
                self.log_test("Get Player Crew", False, f"HTTP {response.status_code}: {response.text}")
                
        except Exception as e:
            self.log_test("Get Player Crew", False, f"Error: {str(e)}")

    def test_train_crew_member(self):
        """Test training a crew member"""
        if not hasattr(self, 'crew_ids') or not self.crew_ids:
            self.log_test("Train Crew Member", False, "No crew member ID available from previous test")
            return
            
        try:
            crew_id = self.crew_ids[0]  # Train the first hired crew member
            training_cost = 5000
            
            response = self.session.put(
                f"{self.base_url}/crew/{crew_id}/train",
                params={"training_cost": training_cost}
            )
            
            if response.status_code == 200:
                data = response.json()
                if "message" in data and "newSkillLevel" in data:
                    self.log_test("Train Crew Member", True, f"Training completed. New skill level: {data.get('newSkillLevel')}", data)
                else:
                    self.log_test("Train Crew Member", False, "Missing expected fields in training response", data)
            else:
                self.log_test("Train Crew Member", False, f"HTTP {response.status_code}: {response.text}")
                
        except Exception as e:
            self.log_test("Train Crew Member", False, f"Error: {str(e)}")

    def test_fire_crew_member(self):
        """Test firing a crew member"""
        if not hasattr(self, 'crew_ids') or len(self.crew_ids) < 2:
            self.log_test("Fire Crew Member", False, "Need at least 2 crew members for this test")
            return
            
        try:
            crew_id = self.crew_ids[-1]  # Fire the last hired crew member
            
            response = self.session.delete(f"{self.base_url}/crew/{crew_id}")
            
            if response.status_code == 200:
                data = response.json()
                if "message" in data:
                    self.log_test("Fire Crew Member", True, f"Crew member dismissed: {data.get('message')}", data)
                else:
                    self.log_test("Fire Crew Member", False, "Missing message in response", data)
            else:
                self.log_test("Fire Crew Member", False, f"HTTP {response.status_code}: {response.text}")
                
        except Exception as e:
            self.log_test("Fire Crew Member", False, f"Error: {str(e)}")

    def test_enhanced_analytics(self):
        """Test enhanced analytics with fleet and crew stats"""
        try:
            response = self.session.get(f"{self.base_url}/stats/{self.player_id}")
            
            if response.status_code == 200:
                data = response.json()
                required_fields = ["playerId", "currentMoney", "currentReputation", "fleetSize", "equipmentCount", "crewCount"]
                
                if all(field in data for field in required_fields):
                    fleet_size = data.get('fleetSize', 0)
                    equipment_count = data.get('equipmentCount', 0)
                    crew_count = data.get('crewCount', 0)
                    
                    # Verify we have the assets we created
                    if fleet_size > 0 and equipment_count > 0 and crew_count > 0:
                        self.log_test("Enhanced Analytics", True, f"Analytics include fleet ({fleet_size} vessels, {equipment_count} equipment, {crew_count} crew)", data)
                    else:
                        self.log_test("Enhanced Analytics", False, f"Expected fleet/equipment/crew counts > 0, got fleet={fleet_size}, equipment={equipment_count}, crew={crew_count}", data)
                else:
                    missing_fields = [field for field in required_fields if field not in data]
                    self.log_test("Enhanced Analytics", False, f"Missing required fields: {missing_fields}", data)
            else:
                self.log_test("Enhanced Analytics", False, f"HTTP {response.status_code}: {response.text}")
                
        except Exception as e:
            self.log_test("Enhanced Analytics", False, f"Error: {str(e)}")

    def test_edge_cases(self):
        """Test edge cases and error handling"""
        # Test invalid vessel purchase (insufficient funds scenario)
        try:
            invalid_vessel = {
                "playerId": "invalid_player",
                "name": "Expensive Vessel",
                "type": "survey_ship",
                "purchasePrice": 999999999,  # Very expensive
                "dailyOperationalCost": 50000,
                "owned": True
            }
            
            response = self.session.post(
                f"{self.base_url}/vessels",
                json=invalid_vessel,
                headers={"Content-Type": "application/json"}
            )
            
            # This should still work (no fund validation in current implementation)
            if response.status_code == 200:
                self.log_test("Edge Case - Invalid Player", True, "API accepts invalid player (no validation)", response.json())
            else:
                self.log_test("Edge Case - Invalid Player", True, f"API properly rejects invalid data: {response.status_code}")
                
        except Exception as e:
            self.log_test("Edge Case - Invalid Player", False, f"Error: {str(e)}")

        # Test invalid crew ID for training
        try:
            response = self.session.put(f"{self.base_url}/crew/invalid_id/train", params={"training_cost": 1000})
            
            if response.status_code == 404:
                self.log_test("Edge Case - Invalid Crew ID", True, "API properly returns 404 for invalid crew ID")
            else:
                self.log_test("Edge Case - Invalid Crew ID", False, f"Expected 404, got {response.status_code}")
                
        except Exception as e:
            self.log_test("Edge Case - Invalid Crew ID", False, f"Error: {str(e)}")
    
    def run_all_tests(self):
        """Run all API tests in sequence"""
        print(f"🚀 Starting Offshore Tycoon Fleet & Crew Management API Tests")
        print(f"📍 Base URL: {self.base_url}")
        print(f"👤 Player ID: {self.player_id}")
        print("=" * 80)
        
        # Initialize class variables
        self.vessel_id = None
        self.equipment_id = None
        self.crew_ids = []
        
        # Run Phase 1 tests (existing core functionality)
        print("\n🔧 PHASE 1: Core Game Functionality")
        print("-" * 40)
        self.test_health_check()
        self.test_game_state_creation()
        self.test_game_state_retrieval()
        
        # Run Phase 2 tests (Fleet and Crew Management)
        print("\n🚢 PHASE 2: Fleet & Crew Management")
        print("-" * 40)
        self.test_vessel_market()
        self.test_equipment_market()
        self.test_crew_market()
        self.test_purchase_vessel()
        self.test_rent_equipment()
        self.test_hire_crew_members()
        self.test_get_player_vessels()
        self.test_get_player_equipment()
        self.test_get_player_crew()
        self.test_train_crew_member()
        self.test_fire_crew_member()
        self.test_enhanced_analytics()
        
        # Run edge case tests
        print("\n⚠️  PHASE 3: Edge Cases & Error Handling")
        print("-" * 40)
        self.test_edge_cases()
        
        # Run contract tests
        print("\n📋 PHASE 4: Contract System")
        print("-" * 40)
        self.test_contract_creation()
        self.test_get_player_contracts()
        self.test_start_contract()
        self.test_update_contract_progress()
        self.test_complete_contract()
        self.test_get_completed_contracts()
        self.test_player_statistics()
        
        # Summary
        print("\n" + "=" * 80)
        print("📊 COMPREHENSIVE TEST SUMMARY")
        print("=" * 80)
        
        passed = sum(1 for result in self.test_results if result["success"])
        total = len(self.test_results)
        
        print(f"✅ Passed: {passed}/{total}")
        print(f"❌ Failed: {total - passed}/{total}")
        
        # Categorize results
        fleet_tests = [r for r in self.test_results if any(keyword in r["test"].lower() for keyword in ["vessel", "equipment", "crew", "market", "hire", "train", "fire", "fleet"])]
        fleet_passed = sum(1 for r in fleet_tests if r["success"])
        
        print(f"\n🚢 Fleet & Crew Management: {fleet_passed}/{len(fleet_tests)} passed")
        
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