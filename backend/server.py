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
        
        return {
            "playerId": player_id,
            "currentMoney": game_state["money"] if game_state else 50000,
            "currentReputation": game_state["reputation"] if game_state else 10,
            "totalEarnings": total_earnings,
            "completedContracts": len(completed_contracts),
            "activeContracts": active_contracts_count,
            "earningsByType": earnings_by_type,
            "lastPlayed": game_state["lastPlayed"] if game_state else None
        }
        
    except Exception as e:
        logging.error(f"Error retrieving player stats: {e}")
        raise HTTPException(status_code=500, detail="Failed to retrieve player stats")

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