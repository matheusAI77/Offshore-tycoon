from fastapi import FastAPI, APIRouter, HTTPException
from dotenv import load_dotenv
from starlette.middleware.cors import CORSMiddleware
from motor.motor_asyncio import AsyncIOMotorClient
import os
import logging
from pathlib import Path
from pydantic import BaseModel, Field
from typing import List, Optional
import uuid
from datetime import datetime, timedelta

ROOT_DIR = Path(__file__).parent
load_dotenv(ROOT_DIR / '.env')

# MongoDB connection
mongo_url = os.environ['MONGO_URL']
client = AsyncIOMotorClient(mongo_url)
db = client[os.environ['DB_NAME']]

# Create the main app without a prefix
app = FastAPI(title="Offshore Tycoon API", description="Backend API for Offshore Tycoon game")

# Create a router with the /api prefix
api_router = APIRouter(prefix="/api")

# Game Models
class GameState(BaseModel):
    playerId: str
    money: int = 50000
    reputation: int = 10
    totalContracts: int = 0
    completedContracts: int = 0
    totalFleetValue: int = 0
    monthlyOperationalCosts: int = 0
    lastPlayed: datetime = Field(default_factory=datetime.utcnow)

class GameStateUpdate(BaseModel):
    playerId: str
    money: int
    reputation: int
    totalContracts: int
    completedContracts: int
    totalFleetValue: int = 0
    monthlyOperationalCosts: int = 0

# Fleet & Equipment Models
class Vessel(BaseModel):
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    playerId: str
    name: str
    type: str  # 'support_vessel', 'dive_support', 'survey_ship', 'rov_vessel'
    purchasePrice: int
    currentValue: int
    dailyOperationalCost: int
    efficiency: float = 1.0  # 1.0 = 100% efficiency
    condition: float = 100.0  # 0-100, affects efficiency
    owned: bool = True  # True = owned, False = rented
    monthlyRentCost: int = 0  # Only if rented
    purchaseDate: datetime = Field(default_factory=datetime.utcnow)
    lastMaintenance: datetime = Field(default_factory=datetime.utcnow)

class Equipment(BaseModel):
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    playerId: str
    name: str
    type: str  # 'rov', 'diving_system', 'crane', 'pipeline_equipment', 'dp_system'
    purchasePrice: int
    currentValue: int
    dailyOperationalCost: int
    efficiency: float = 1.0
    condition: float = 100.0
    owned: bool = True
    monthlyRentCost: int = 0
    purchaseDate: datetime = Field(default_factory=datetime.utcnow)
    lastMaintenance: datetime = Field(default_factory=datetime.utcnow)

class CrewMember(BaseModel):
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    playerId: str
    name: str
    position: str  # 'marine_crew', 'galley', 'steward', 'rov_pilot', 'supervisor', 'offshore_manager', 'safety_tech', 'engine_crew', 'deck_crew'
    skillLevel: int = 50  # 0-100
    monthlySalary: int
    efficiency: float = 1.0
    experience: int = 0  # months of experience
    hired: bool = True
    hireDate: datetime = Field(default_factory=datetime.utcnow)
    lastTraining: Optional[datetime] = None

# Create requests
class VesselCreate(BaseModel):
    playerId: str
    name: str
    type: str
    purchasePrice: int
    dailyOperationalCost: int
    owned: bool = True
    monthlyRentCost: int = 0

class EquipmentCreate(BaseModel):
    playerId: str
    name: str
    type: str
    purchasePrice: int
    dailyOperationalCost: int
    owned: bool = True
    monthlyRentCost: int = 0

class CrewMemberCreate(BaseModel):
    playerId: str
    name: str
    position: str
    monthlySalary: int
    skillLevel: int = 50

class Contract(BaseModel):
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    playerId: str
    title: str
    type: str  # 'diving', 'pipeline', 'rov', 'survey', 'logistics'
    description: str
    reward: int
    duration: float  # in hours
    riskLevel: str  # 'low', 'medium', 'high'
    reputationGain: int
    isActive: bool = False
    startTime: Optional[datetime] = None
    progress: float = 0.0
    createdAt: datetime = Field(default_factory=datetime.utcnow)

class ContractCreate(BaseModel):
    playerId: str
    title: str
    type: str
    description: str
    reward: int
    duration: float
    riskLevel: str
    reputationGain: int

class CompletedContract(BaseModel):
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    playerId: str
    originalContractId: str
    title: str
    type: str
    reward: int
    reputationGain: int
    completedAt: datetime = Field(default_factory=datetime.utcnow)

# Basic routes
@api_router.get("/")
async def root():
    return {"message": "Offshore Tycoon API is running", "version": "1.0.0"}

# Game State Management
@api_router.post("/game-state", response_model=GameState)
async def save_game_state(game_state: GameStateUpdate):
    """Save or update player's game state"""
    try:
        game_dict = game_state.dict()
        game_dict['lastPlayed'] = datetime.utcnow()
        
        # Upsert the game state
        result = await db.game_states.update_one(
            {"playerId": game_state.playerId},
            {"$set": game_dict},
            upsert=True
        )
        
        # Return the updated game state
        saved_state = await db.game_states.find_one({"playerId": game_state.playerId})
        return GameState(**saved_state)
        
    except Exception as e:
        logging.error(f"Error saving game state: {e}")
        raise HTTPException(status_code=500, detail="Failed to save game state")

@api_router.get("/game-state/{player_id}", response_model=GameState)
async def get_game_state(player_id: str):
    """Get player's current game state"""
    try:
        game_state = await db.game_states.find_one({"playerId": player_id})
        
        if not game_state:
            # Create new player
            new_state = GameState(playerId=player_id)
            await db.game_states.insert_one(new_state.dict())
            return new_state
            
        return GameState(**game_state)
        
    except Exception as e:
        logging.error(f"Error retrieving game state: {e}")
        raise HTTPException(status_code=500, detail="Failed to retrieve game state")

# Contract Management
@api_router.post("/contracts", response_model=Contract)
async def create_contract(contract: ContractCreate):
    """Create a new contract"""
    try:
        contract_dict = contract.dict()
        contract_obj = Contract(**contract_dict)
        
        await db.contracts.insert_one(contract_obj.dict())
        return contract_obj
        
    except Exception as e:
        logging.error(f"Error creating contract: {e}")
        raise HTTPException(status_code=500, detail="Failed to create contract")

@api_router.get("/contracts/{player_id}", response_model=List[Contract])
async def get_player_contracts(player_id: str, active_only: bool = False):
    """Get all contracts for a player"""
    try:
        query = {"playerId": player_id}
        if active_only:
            query["isActive"] = True
            
        contracts = await db.contracts.find(query).to_list(100)
        return [Contract(**contract) for contract in contracts]
        
    except Exception as e:
        logging.error(f"Error retrieving contracts: {e}")
        raise HTTPException(status_code=500, detail="Failed to retrieve contracts")

@api_router.put("/contracts/{contract_id}/start")
async def start_contract(contract_id: str):
    """Start a contract (make it active)"""
    try:
        result = await db.contracts.update_one(
            {"id": contract_id},
            {
                "$set": {
                    "isActive": True,
                    "startTime": datetime.utcnow()
                }
            }
        )
        
        if result.modified_count == 0:
            raise HTTPException(status_code=404, detail="Contract not found")
            
        # Get updated contract
        contract = await db.contracts.find_one({"id": contract_id})
        return Contract(**contract)
        
    except HTTPException:
        raise
    except Exception as e:
        logging.error(f"Error starting contract: {e}")
        raise HTTPException(status_code=500, detail="Failed to start contract")

@api_router.put("/contracts/{contract_id}/progress")
async def update_contract_progress(contract_id: str, progress: float):
    """Update contract progress"""
    try:
        # Clamp progress between 0 and 100
        progress = max(0, min(100, progress))
        
        result = await db.contracts.update_one(
            {"id": contract_id},
            {"$set": {"progress": progress}}
        )
        
        if result.modified_count == 0:
            raise HTTPException(status_code=404, detail="Contract not found")
            
        # Get updated contract
        contract = await db.contracts.find_one({"id": contract_id})
        return Contract(**contract)
        
    except HTTPException:
        raise
    except Exception as e:
        logging.error(f"Error updating contract progress: {e}")
        raise HTTPException(status_code=500, detail="Failed to update contract progress")

@api_router.post("/contracts/{contract_id}/complete")
async def complete_contract(contract_id: str):
    """Complete a contract and move it to completed contracts"""
    try:
        # Get the contract
        contract = await db.contracts.find_one({"id": contract_id})
        
        if not contract:
            raise HTTPException(status_code=404, detail="Contract not found")
            
        if not contract.get("isActive"):
            raise HTTPException(status_code=400, detail="Contract is not active")
        
        # Create completed contract record
        completed_contract = CompletedContract(
            originalContractId=contract_id,
            playerId=contract["playerId"],
            title=contract["title"],
            type=contract["type"],
            reward=contract["reward"],
            reputationGain=contract["reputationGain"]
        )
        
        # Save to completed contracts
        await db.completed_contracts.insert_one(completed_contract.dict())
        
        # Remove from active contracts
        await db.contracts.delete_one({"id": contract_id})
        
        return {"message": "Contract completed successfully", "reward": contract["reward"]}
        
    except HTTPException:
        raise
    except Exception as e:
        logging.error(f"Error completing contract: {e}")
        raise HTTPException(status_code=500, detail="Failed to complete contract")

@api_router.get("/completed-contracts/{player_id}", response_model=List[CompletedContract])
async def get_completed_contracts(player_id: str, limit: int = 50):
    """Get player's completed contracts history"""
    try:
        contracts = await db.completed_contracts.find(
            {"playerId": player_id}
        ).sort("completedAt", -1).limit(limit).to_list(limit)
        
        return [CompletedContract(**contract) for contract in contracts]
        
    except Exception as e:
        logging.error(f"Error retrieving completed contracts: {e}")
        raise HTTPException(status_code=500, detail="Failed to retrieve completed contracts")

# Analytics and Statistics
@api_router.get("/stats/{player_id}")
async def get_player_stats(player_id: str):
    """Get comprehensive player statistics"""
    try:
        # Get game state
        game_state = await db.game_states.find_one({"playerId": player_id})
        
        # Get completed contracts stats
        completed_contracts = await db.completed_contracts.find({"playerId": player_id}).to_list(1000)
        
        # Calculate earnings by contract type
        earnings_by_type = {}
        total_earnings = 0
        
        for contract in completed_contracts:
            contract_type = contract["type"]
            reward = contract["reward"]
            
            if contract_type not in earnings_by_type:
                earnings_by_type[contract_type] = {"count": 0, "earnings": 0}
                
            earnings_by_type[contract_type]["count"] += 1
            earnings_by_type[contract_type]["earnings"] += reward
            total_earnings += reward
        
        # Get active contracts count
        active_contracts_count = await db.contracts.count_documents({
            "playerId": player_id,
            "isActive": True
        })
        
        # Get fleet stats
        vessels_count = await db.vessels.count_documents({"playerId": player_id})
        equipment_count = await db.equipment.count_documents({"playerId": player_id})
        crew_count = await db.crew_members.count_documents({"playerId": player_id, "hired": True})
        
        return {
            "playerId": player_id,
            "currentMoney": game_state["money"] if game_state else 50000,
            "currentReputation": game_state["reputation"] if game_state else 10,
            "totalEarnings": total_earnings,
            "completedContracts": len(completed_contracts),
            "activeContracts": active_contracts_count,
            "fleetSize": vessels_count,
            "equipmentCount": equipment_count,
            "crewCount": crew_count,
            "earningsByType": earnings_by_type,
            "lastPlayed": game_state["lastPlayed"] if game_state else None
        }
        
    except Exception as e:
        logging.error(f"Error retrieving player stats: {e}")
        raise HTTPException(status_code=500, detail="Failed to retrieve player stats")

# Fleet Management Endpoints
@api_router.post("/vessels", response_model=Vessel)
async def purchase_vessel(vessel: VesselCreate):
    """Purchase or rent a vessel"""
    try:
        vessel_dict = vessel.dict()
        vessel_dict['currentValue'] = vessel_dict['purchasePrice']
        vessel_obj = Vessel(**vessel_dict)
        
        await db.vessels.insert_one(vessel_obj.dict())
        return vessel_obj
        
    except Exception as e:
        logging.error(f"Error purchasing vessel: {e}")
        raise HTTPException(status_code=500, detail="Failed to purchase vessel")

@api_router.get("/vessels/{player_id}", response_model=List[Vessel])
async def get_player_vessels(player_id: str):
    """Get all vessels owned/rented by player"""
    try:
        vessels = await db.vessels.find({"playerId": player_id}).to_list(100)
        return [Vessel(**vessel) for vessel in vessels]
        
    except Exception as e:
        logging.error(f"Error retrieving vessels: {e}")
        raise HTTPException(status_code=500, detail="Failed to retrieve vessels")

@api_router.post("/equipment", response_model=Equipment)
async def purchase_equipment(equipment: EquipmentCreate):
    """Purchase or rent equipment"""
    try:
        equipment_dict = equipment.dict()
        equipment_dict['currentValue'] = equipment_dict['purchasePrice']
        equipment_obj = Equipment(**equipment_dict)
        
        await db.equipment.insert_one(equipment_obj.dict())
        return equipment_obj
        
    except Exception as e:
        logging.error(f"Error purchasing equipment: {e}")
        raise HTTPException(status_code=500, detail="Failed to purchase equipment")

@api_router.get("/equipment/{player_id}", response_model=List[Equipment])
async def get_player_equipment(player_id: str):
    """Get all equipment owned/rented by player"""
    try:
        equipment = await db.equipment.find({"playerId": player_id}).to_list(100)
        return [Equipment(**item) for item in equipment]
        
    except Exception as e:
        logging.error(f"Error retrieving equipment: {e}")
        raise HTTPException(status_code=500, detail="Failed to retrieve equipment")

# Crew Management Endpoints
@api_router.post("/crew", response_model=CrewMember)
async def hire_crew_member(crew: CrewMemberCreate):
    """Hire a new crew member"""
    try:
        crew_obj = CrewMember(**crew.dict())
        await db.crew_members.insert_one(crew_obj.dict())
        return crew_obj
        
    except Exception as e:
        logging.error(f"Error hiring crew member: {e}")
        raise HTTPException(status_code=500, detail="Failed to hire crew member")

@api_router.get("/crew/{player_id}", response_model=List[CrewMember])
async def get_player_crew(player_id: str, hired_only: bool = True):
    """Get all crew members for a player"""
    try:
        query = {"playerId": player_id}
        if hired_only:
            query["hired"] = True
            
        crew_members = await db.crew_members.find(query).to_list(100)
        return [CrewMember(**member) for member in crew_members]
        
    except Exception as e:
        logging.error(f"Error retrieving crew: {e}")
        raise HTTPException(status_code=500, detail="Failed to retrieve crew")

@api_router.put("/crew/{crew_id}/train")
async def train_crew_member(crew_id: str, training_cost: int):
    """Train a crew member to improve skill level"""
    try:
        # Get current crew member
        crew_member = await db.crew_members.find_one({"id": crew_id})
        if not crew_member:
            raise HTTPException(status_code=404, detail="Crew member not found")
        
        # Improve skill level by 5-15 points (random)
        import random
        skill_improvement = random.randint(5, 15)
        current_skill = crew_member.get("skillLevel", 50)
        new_skill_level = min(100, current_skill + skill_improvement)  # Cap at 100
        
        result = await db.crew_members.update_one(
            {"id": crew_id},
            {
                "$set": {
                    "skillLevel": new_skill_level,
                    "lastTraining": datetime.utcnow()
                },
                "$inc": {"experience": 1}
            }
        )
        
        if result.modified_count == 0:
            raise HTTPException(status_code=404, detail="Crew member not found")
            
        return {"message": f"Training completed. Skill improved by {skill_improvement} points", "newSkillLevel": new_skill_level}
        
    except HTTPException:
        raise
    except Exception as e:
        logging.error(f"Error training crew member: {e}")
        raise HTTPException(status_code=500, detail="Failed to train crew member")

@api_router.delete("/crew/{crew_id}")
async def fire_crew_member(crew_id: str):
    """Fire/dismiss a crew member"""
    try:
        result = await db.crew_members.update_one(
            {"id": crew_id},
            {"$set": {"hired": False}}
        )
        
        if result.modified_count == 0:
            raise HTTPException(status_code=404, detail="Crew member not found")
            
        return {"message": "Crew member dismissed"}
        
    except HTTPException:
        raise
    except Exception as e:
        logging.error(f"Error firing crew member: {e}")
        raise HTTPException(status_code=500, detail="Failed to fire crew member")

# Fleet Templates and Market
@api_router.get("/market/vessels")
async def get_vessel_market():
    """Get available vessels for purchase/rent"""
    try:
        vessel_templates = [
            {
                "name": "Offshore Support Vessel",
                "type": "support_vessel",
                "purchasePrice": 2500000,
                "monthlyRentCost": 200000,
                "dailyOperationalCost": 8000,
                "description": "Multi-purpose support vessel for offshore operations",
                "capacity": "50 crew, 500 tons cargo"
            },
            {
                "name": "Dive Support Vessel",
                "type": "dive_support",
                "purchasePrice": 3200000,
                "monthlyRentCost": 250000,
                "dailyOperationalCost": 10000,
                "description": "Specialized vessel for diving operations with diving bells",
                "capacity": "30 crew, diving system, ROV support"
            },
            {
                "name": "Survey Ship",
                "type": "survey_ship",
                "purchasePrice": 4500000,
                "monthlyRentCost": 350000,
                "dailyOperationalCost": 12000,
                "description": "Advanced geophysical survey vessel with mapping equipment",
                "capacity": "40 crew, survey equipment, laboratory"
            },
            {
                "name": "ROV Support Vessel",
                "type": "rov_vessel",
                "purchasePrice": 3800000,
                "monthlyRentCost": 300000,
                "dailyOperationalCost": 11000,
                "description": "Purpose-built ROV operations vessel",
                "capacity": "35 crew, multiple ROV systems, workshop"
            }
        ]
        return vessel_templates
        
    except Exception as e:
        logging.error(f"Error retrieving vessel market: {e}")
        raise HTTPException(status_code=500, detail="Failed to retrieve vessel market")

@api_router.get("/market/equipment")
async def get_equipment_market():
    """Get available equipment for purchase/rent"""
    try:
        equipment_templates = [
            {
                "name": "Work Class ROV",
                "type": "rov",
                "purchasePrice": 800000,
                "monthlyRentCost": 60000,
                "dailyOperationalCost": 2000,
                "description": "Heavy-duty ROV for complex subsea operations"
            },
            {
                "name": "Saturation Diving System",
                "type": "diving_system",
                "purchasePrice": 1200000,
                "monthlyRentCost": 90000,
                "dailyOperationalCost": 3000,
                "description": "Complete saturation diving system for deep water work"
            },
            {
                "name": "Offshore Crane (100T)",
                "type": "crane",
                "purchasePrice": 600000,
                "monthlyRentCost": 45000,
                "dailyOperationalCost": 1500,
                "description": "Heavy lift crane for offshore operations"
            },
            {
                "name": "Pipeline Laying Equipment",
                "type": "pipeline_equipment",
                "purchasePrice": 2000000,
                "monthlyRentCost": 150000,
                "dailyOperationalCost": 5000,
                "description": "Complete pipeline installation system"
            },
            {
                "name": "Dynamic Positioning System",
                "type": "dp_system",
                "purchasePrice": 500000,
                "monthlyRentCost": 40000,
                "dailyOperationalCost": 1000,
                "description": "Advanced DP system for precise vessel positioning"
            }
        ]
        return equipment_templates
        
    except Exception as e:
        logging.error(f"Error retrieving equipment market: {e}")
        raise HTTPException(status_code=500, detail="Failed to retrieve equipment market")

@api_router.get("/market/crew")
async def get_crew_market():
    """Get available crew positions and their typical salaries"""
    try:
        crew_positions = [
            {
                "position": "marine_crew",
                "title": "Marine Crew",
                "description": "Experienced maritime professionals for vessel operations",
                "baseSalary": 8000,
                "skillRange": [40, 80],
                "requirements": "Maritime certification, offshore experience"
            },
            {
                "position": "galley",
                "title": "Galley Staff",
                "description": "Catering and food service for offshore crew",
                "baseSalary": 6000,
                "skillRange": [30, 70],
                "requirements": "Food service certification, offshore catering experience"
            },
            {
                "position": "steward",
                "title": "Steward",
                "description": "Housekeeping and accommodation services",
                "baseSalary": 5500,
                "skillRange": [25, 65],
                "requirements": "Hospitality experience, attention to detail"
            },
            {
                "position": "rov_pilot",
                "title": "ROV Pilot",
                "description": "Remote operated vehicle pilot and technician",
                "baseSalary": 12000,
                "skillRange": [50, 95],
                "requirements": "ROV certification, subsea operations experience"
            },
            {
                "position": "supervisor",
                "title": "Operations Supervisor",
                "description": "Field operations supervisor and project coordination",
                "baseSalary": 15000,
                "skillRange": [60, 90],
                "requirements": "Supervisory experience, offshore operations background"
            },
            {
                "position": "offshore_manager",
                "title": "Offshore Manager",
                "description": "Senior offshore installation manager",
                "baseSalary": 20000,
                "skillRange": [70, 95],
                "requirements": "Management experience, offshore leadership background"
            },
            {
                "position": "safety_tech",
                "title": "Safety Technician",
                "description": "Health, safety, and environmental compliance",
                "baseSalary": 10000,
                "skillRange": [45, 85],
                "requirements": "Safety certifications, HSEC background"
            },
            {
                "position": "engine_crew",
                "title": "Engine Room Crew",
                "description": "Marine engineering and machinery maintenance",
                "baseSalary": 9000,
                "skillRange": [40, 80],
                "requirements": "Marine engineering certification, machinery experience"
            },
            {
                "position": "deck_crew",
                "title": "Deck Crew",
                "description": "Deck operations, rigging, and general seamanship",
                "baseSalary": 7000,
                "skillRange": [35, 75],
                "requirements": "Seamanship certification, deck operations experience"
            }
        ]
        return crew_positions
        
    except Exception as e:
        logging.error(f"Error retrieving crew market: {e}")
        raise HTTPException(status_code=500, detail="Failed to retrieve crew market")

# Include the router in the main app
app.include_router(api_router)

app.add_middleware(
    CORSMiddleware,
    allow_credentials=True,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

@app.on_event("shutdown")
async def shutdown_db_client():
    client.close()