import json
from typing import List
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.core.security import get_current_user, require_roles
from app.database.session import get_db
from app.models.models import User, ValidationRule
from app.schemas.schemas import ValidationRuleCreate, ValidationRuleOut
from app.utils.audit import log_audit

router = APIRouter(prefix="/api/rules", tags=["Validation Rules"])


def _to_rule_out(r: ValidationRule) -> ValidationRuleOut:
    return ValidationRuleOut(
        id=r.id,
        name=r.name,
        description=r.description,
        domain=r.domain,
        column_name=r.column_name,
        rule_type=r.rule_type,
        parameters=json.loads(r.parameters_json or "{}"),
        severity=r.severity,
        is_active=r.is_active,
        created_at=r.created_at,
    )


@router.get("", response_model=List[ValidationRuleOut])
def list_rules(
    db: Session = Depends(get_db),
    _: User = Depends(get_current_user),
):
    rules = db.query(ValidationRule).order_by(ValidationRule.id.desc()).all()
    return [_to_rule_out(r) for r in rules]


@router.post("", response_model=ValidationRuleOut, status_code=status.HTTP_201_CREATED)
def create_rule(
    payload: ValidationRuleCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles("ADMIN")),
):
    rule = ValidationRule(
        name=payload.name,
        description=payload.description,
        domain=payload.domain,
        column_name=payload.column_name,
        rule_type=payload.rule_type,
        parameters_json=json.dumps(payload.parameters),
        severity=payload.severity,
        is_active=payload.is_active,
        created_by=current_user.id,
    )
    db.add(rule)
    db.commit()
    db.refresh(rule)
    log_audit(db, current_user.id, "RULE_CREATED", "ValidationRule", str(rule.id), rule.name)
    return _to_rule_out(rule)


@router.put("/{rule_id}", response_model=ValidationRuleOut)
def update_rule(
    rule_id: int,
    payload: ValidationRuleCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles("ADMIN")),
):
    rule = db.query(ValidationRule).filter(ValidationRule.id == rule_id).first()
    if not rule:
        raise HTTPException(status_code=404, detail="Validation rule not found.")

    rule.name = payload.name
    rule.description = payload.description
    rule.domain = payload.domain
    rule.column_name = payload.column_name
    rule.rule_type = payload.rule_type
    rule.parameters_json = json.dumps(payload.parameters)
    rule.severity = payload.severity
    rule.is_active = payload.is_active
    db.commit()
    db.refresh(rule)
    log_audit(db, current_user.id, "RULE_UPDATED", "ValidationRule", str(rule.id), rule.name)
    return _to_rule_out(rule)


@router.delete("/{rule_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_rule(
    rule_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles("ADMIN")),
):
    rule = db.query(ValidationRule).filter(ValidationRule.id == rule_id).first()
    if not rule:
        raise HTTPException(status_code=404, detail="Validation rule not found.")
    db.delete(rule)
    db.commit()
    log_audit(db, current_user.id, "RULE_DELETED", "ValidationRule", str(rule_id), rule.name)
    return None
