"""
Sequence step PATCH / DELETE — accessed via /sequence-steps/{step_id}.
"""
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.models.sequence_step import SequenceStep
from app.schemas.sequence import SequenceStepRead, SequenceStepUpdate

router = APIRouter()


def _get_step_or_404(db: Session, step_id: str) -> SequenceStep:
    step = db.get(SequenceStep, step_id)
    if step is None:
        raise HTTPException(status_code=404, detail="Sequence step not found")
    return step


@router.patch("/{step_id}", response_model=SequenceStepRead)
def update_step(
    step_id: str,
    body: SequenceStepUpdate,
    db: Session = Depends(get_db),
) -> SequenceStep:
    step = _get_step_or_404(db, step_id)
    updates = body.model_dump(exclude_unset=True)

    # If step_order is being changed, check for uniqueness within same template
    if "step_order" in updates and updates["step_order"] != step.step_order:
        conflict = (
            db.query(SequenceStep)
            .filter(
                SequenceStep.template_id == step.template_id,
                SequenceStep.step_order == updates["step_order"],
            )
            .first()
        )
        if conflict:
            raise HTTPException(
                status_code=409,
                detail=f"Step order {updates['step_order']} already exists in this template.",
            )

    for key, value in updates.items():
        setattr(step, key, value)
    db.commit()
    db.refresh(step)
    return step


@router.delete("/{step_id}", status_code=204)
def delete_step(step_id: str, db: Session = Depends(get_db)) -> None:
    step = _get_step_or_404(db, step_id)
    db.delete(step)
    db.commit()
