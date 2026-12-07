from fastapi import UploadFile
from sqlalchemy.orm import Session

from src.model.entities import EmpresaParceira, Vantagem
from src.repository.repositories import advantage_has_redemptions, find_advantage
from src.service import fotos
from src.service.errors import ServiceError


def _clean_description(value: str) -> str:
    value = value.strip()
    if not value:
        raise ServiceError(422, "A descrição é obrigatória.")
    return value


def _own_advantage(db: Session, advantage_id: int, company: EmpresaParceira, detail: str) -> Vantagem:
    advantage = find_advantage(db, advantage_id)
    if advantage is None:
        raise ServiceError(404, "Vantagem não encontrada.")
    if advantage.empresa_id != company.id:
        raise ServiceError(403, detail)
    return advantage


def create_advantage(
    db: Session, company: EmpresaParceira, description: str, cost: int, photo: UploadFile
) -> Vantagem:
    advantage = Vantagem(
        descricao=_clean_description(description),
        custo_em_moedas=cost,
        foto=fotos.save_photo(photo),
        empresa_id=company.id,
    )
    db.add(advantage)
    db.commit()
    db.refresh(advantage)
    return advantage


def update_advantage(
    db: Session,
    company: EmpresaParceira,
    advantage_id: int,
    description: str,
    cost: int,
    photo: UploadFile | None,
) -> Vantagem:
    advantage = _own_advantage(db, advantage_id, company, "Você só pode alterar suas vantagens.")
    advantage.descricao = _clean_description(description)
    advantage.custo_em_moedas = cost
    old_photo = advantage.foto
    if photo is not None and photo.filename:
        advantage.foto = fotos.save_photo(photo)
    db.commit()
    if advantage.foto != old_photo:
        fotos.delete_photo(old_photo)
    db.refresh(advantage)
    return advantage


def delete_advantage(db: Session, company: EmpresaParceira, advantage_id: int) -> None:
    advantage = _own_advantage(db, advantage_id, company, "Você só pode remover suas vantagens.")
    if advantage_has_redemptions(db, advantage_id):
        raise ServiceError(409, "Vantagem já possui resgates.")
    photo = advantage.foto
    db.delete(advantage)
    db.commit()
    fotos.delete_photo(photo)
