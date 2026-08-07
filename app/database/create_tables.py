from app.database.connection import Base, engine

# Import all models here
from app.models.user import User
from app.models.employee import Employee

print("Creating database tables...")

Base.metadata.create_all(bind=engine)

print("Done! Tables created successfully.")
