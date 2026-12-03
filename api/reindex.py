from advisor import reindex_course
from db import SessionLocal
from models import Course
from sqlalchemy import select

if __name__ == "__main__":
    with SessionLocal() as db:
        for course in db.scalars(select(Course)).all():
            reindex_course(db, course)
