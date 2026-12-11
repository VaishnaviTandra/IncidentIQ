
from sqlalchemy import text
from app.database import get_engine

def test_database_connection():
    engine = None

    try:
        engine = get_engine()
        with engine.connect() as connection:
            result = connection.execute(text("SELECT 1"))
            value = result.scalar()

            if value == 1:
                print("Database connection successful!")
            else:
                print("Database connection failed: Unexpected result.")

    except Exception as error:
        print("Database connection failed!")
        print(f"Error: {error}")

    finally:
        if engine is not None:
            engine.dispose()


if __name__ == "__main__":
    test_database_connection()
