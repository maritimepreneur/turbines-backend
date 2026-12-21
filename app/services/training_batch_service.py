from sqlalchemy import desc
from sqlalchemy.exc import IntegrityError
from flask_jwt_extended import get_jwt_identity

from app.models.formdata import FormData
from app.models.registration import Registration
from app.models.training_batch import TrainingBatch
from app.utils import response


class TrainingBatchService:
    def __init__(self, db_session):
        self.db = db_session

    def get_all(self):
        batches = (
            self.db.query(TrainingBatch)
            .order_by(TrainingBatch.batch_number.asc())
            .all()
        )
        return response(200, "Success", [batch.to_dict() for batch in batches])

    def create_next(self):
        latest_batch = (
            self.db.query(TrainingBatch)
            .order_by(desc(TrainingBatch.batch_number))
            .with_for_update()
            .first()
        )
        next_number = latest_batch.batch_number + 1 if latest_batch else 1
        current_user_id = get_jwt_identity()

        self.db.query(TrainingBatch).filter(
            TrainingBatch.is_active.is_(True)
        ).update({"is_active": False}, synchronize_session=False)

        batch = TrainingBatch(
            batch_number=next_number,
            is_active=True,
            created_by=current_user_id,
            updated_by=current_user_id,
        )
        self.db.add(batch)

        try:
            self.db.commit()
        except IntegrityError:
            self.db.rollback()
            return response(409, "Batch number already exists. Refresh and try again.")

        self.db.refresh(batch)
        return response(201, "Batch created successfully", batch.to_dict())

    def delete(self, batch_id):
        batch = (
            self.db.query(TrainingBatch)
            .filter(TrainingBatch.id == batch_id)
            .with_for_update()
            .first()
        )
        if not batch:
            return response(404, "Training batch not found.")

        linked_registration = (
            self.db.query(Registration.id)
            .join(FormData, Registration.formdata_id == FormData.id)
            .filter(FormData.batch_number == batch.batch_number)
            .first()
        )
        if linked_registration:
            return response(
                409,
                "Batch cannot be deleted because it has linked registration records.",
            )

        batch_number = batch.batch_number
        was_active = batch.is_active
        try:
            deleted_applicants = (
                self.db.query(FormData)
                .filter(FormData.batch_number == batch_number)
                .delete(synchronize_session=False)
            )
            self.db.delete(batch)
            self.db.flush()

            if was_active:
                self.db.query(TrainingBatch).filter(
                    TrainingBatch.is_active.is_(True)
                ).update({"is_active": False}, synchronize_session=False)
                next_active = (
                    self.db.query(TrainingBatch)
                    .order_by(desc(TrainingBatch.batch_number))
                    .with_for_update()
                    .first()
                )
                if next_active:
                    next_active.is_active = True
                    next_active.updated_by = get_jwt_identity()

            self.db.commit()
        except IntegrityError:
            self.db.rollback()
            return response(
                409,
                "Batch has linked records and could not be deleted.",
            )

        return response(
            200,
            "Training batch deleted successfully.",
            {
                "batch_number": batch_number,
                "deleted_applicants": deleted_applicants,
            },
        )
