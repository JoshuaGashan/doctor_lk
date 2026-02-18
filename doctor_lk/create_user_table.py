from app import create_app, db
from app.auth import User

app = create_app()
app.app_context().push()

# Create the user table if it doesn't exist
db.create_all()
print("✅ User table created successfully!")
