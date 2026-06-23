from fastapi import FastAPI, HTTPException, Header
from pydantic import BaseModel
from sqlalchemy import create_engine, Column, String, Integer
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker

# --- 1. Configuration ---
# The password that only you and your brother know
SECRET_ADMIN_KEY = "brother_cab_2026"  

# --- 2. Database Setup (Same as before) ---
import os
SQLALCHEMY_DATABASE_URL = os.getenv("DATABASE_URL", "postgresql://postgres:postgres@localhost/driver_db")
engine = create_engine(SQLALCHEMY_DATABASE_URL)
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base = declarative_base()

class DriverDB(Base):
    __tablename__ = "drivers"
    id = Column(Integer, primary_key=True, index=True)
    name = Column(String, unique=True, index=True)

Base.metadata.create_all(bind=engine)

app = FastAPI()

# --- 3. Pydantic Schema (Data shape) ---
class DriverCreate(BaseModel):
    name: str

# --- 4. GET - View drivers (No password required - public) ---
@app.get("/drivers")
def get_drivers():
    db = SessionLocal()
    drivers = db.query(DriverDB).all()
    db.close()
    return {"drivers": [d.name for d in drivers]}

# --- 5. POST - Add driver (Requires password!) ---
@app.post("/drivers")
def add_driver(
    driver: DriverCreate, 
    admin_key: str = Header(...)  # <-- This forces the user to provide a header
):
    # Check if the provided password matches our secret
    if admin_key != SECRET_ADMIN_KEY:
        raise HTTPException(status_code=403, detail="Unauthorized: Wrong admin key")
    
    # If password is correct, save to database
    db = SessionLocal()
    new_driver = DriverDB(name=driver.name)
    db.add(new_driver)
    db.commit()
    db.refresh(new_driver)
    db.close()
    return {"message": f"Driver {driver.name} added successfully!"}

from fastapi.responses import HTMLResponse

@app.get("/", response_class=HTMLResponse)
def home():
    return """
    <!DOCTYPE html>
    <html>
    <head><title>Brother's Cab Admin</title></head>
    <body style="font-family: Arial; max-width: 500px; margin: 50px auto; padding: 20px; border: 1px solid #ccc; border-radius: 10px;">
        <h1>🚕 Add New Driver</h1>
        <form id="driverForm">
            <input type="text" id="driverName" placeholder="Enter driver name" required style="width: 70%; padding: 10px;">
            <button type="submit" style="padding: 10px 20px; background: #28a745; color: white; border: none; border-radius: 5px;">Add Driver</button>
        </form>
        <div id="response" style="margin-top: 20px; padding: 10px; border-radius: 5px;"></div>
        <hr>
        <h2>📋 Current Drivers</h2>
        <ul id="driverList"></ul>

        <script>
            // When the form is submitted
            document.getElementById('driverForm').onsubmit = async function(e) {
                e.preventDefault();
                const name = document.getElementById('driverName').value;
                const responseDiv = document.getElementById('response');
                
                try {
                    const res = await fetch('/drivers', {
                        method: 'POST',
                        headers: {
                            'Content-Type': 'application/json',
                            'admin-key': 'brother_cab_2026'   // <-- The secret key is pre-filled in the code
                        },
                        body: JSON.stringify({ name: name })
                    });
                    const data = await res.json();
                    if (res.ok) {
                        responseDiv.style.background = '#d4edda';
                        responseDiv.style.color = '#155724';
                        responseDiv.textContent = data.message || 'Success!';
                        loadDrivers(); // Refresh the list
                    } else {
                        responseDiv.style.background = '#f8d7da';
                        responseDiv.style.color = '#721c24';
                        responseDiv.textContent = data.detail || 'Error adding driver';
                    }
                } catch(err) {
                    responseDiv.textContent = 'Network error';
                }
                document.getElementById('driverName').value = '';
            };

            // Function to load the driver list on page load
            async function loadDrivers() {
                const res = await fetch('/drivers');
                const data = await res.json();
                const list = document.getElementById('driverList');
                list.innerHTML = '';
                if (data.drivers) {
                    data.drivers.forEach(name => {
                        const li = document.createElement('li');
                        li.textContent = name;
                        list.appendChild(li);
                    });
                }
            }
            loadDrivers();
        </script>
    </body>
    </html>
    """
