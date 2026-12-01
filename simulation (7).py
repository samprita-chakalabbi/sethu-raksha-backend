from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from ..database import get_db
from ..services import simulation as sim
from .deps import current_user, require_admin

router = APIRouter(prefix="/api/simulation", tags=["simulation"])


@router.post("/sim-swap")
def sim_swap(db: Session = Depends(get_db), user=Depends(current_user)):
    return sim.run_sim_swap(db, user.email)


@router.post("/mule-network")
def mule_network(db: Session = Depends(get_db), user=Depends(current_user)):
    return sim.run_mule_network(db, user.email)


@router.post("/reset")
def reset(db: Session = Depends(get_db), user=Depends(require_admin)):
    return sim.reset_simulation(db, user.email)
