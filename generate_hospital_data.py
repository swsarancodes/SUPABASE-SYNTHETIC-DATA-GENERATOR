"""
Hospital Synthetic Data Generator
Generates realistic hospital data using Faker and populates Supabase database
"""

import os
import psycopg2
from psycopg2.extras import execute_batch
from faker import Faker
from datetime import datetime, timedelta
import random
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

# Initialize Faker
fake = Faker()

# Database connection
DATABASE_URL = os.getenv('DATABASE_URL')
NUM_PATIENTS = int(os.getenv('NUM_PATIENTS', 1000))
NUM_DEPARTMENTS = int(os.getenv('NUM_DEPARTMENTS', 15))
NUM_DOCTORS = int(os.getenv('NUM_DOCTORS', 100))
NUM_INSURANCE_PROVIDERS = int(os.getenv('NUM_INSURANCE_PROVIDERS', 20))


def get_db_connection():
    """Create database connection"""
    return psycopg2.connect(DATABASE_URL)


def generate_departments(conn, num_departments=15):
    """Generate hospital departments"""
    print(f"🏥 Generating {num_departments} departments...")
    
    department_names = [
        "Emergency Medicine", "Cardiology", "Neurology", "Pediatrics",
        "Obstetrics and Gynecology", "Orthopedics", "General Surgery",
        "Internal Medicine", "Radiology", "Oncology", "Psychiatry",
        "Dermatology", "Ophthalmology", "ENT (Otolaryngology)", "Urology"
    ]
    
    departments = []
    for i, name in enumerate(department_names[:num_departments]):
        departments.append((
            name,
            fake.sentence(nb_words=10),
            fake.numerify('###-###-####'),
            f"Floor {random.randint(1, 10)}, Wing {random.choice(['A', 'B', 'C'])}"
        ))
    
    cursor = conn.cursor()
    execute_batch(cursor, """
        INSERT INTO departments (name, description, phone, location)
        VALUES (%s, %s, %s, %s)
    """, departments)
    conn.commit()
    cursor.close()
    print(f"✅ Created {num_departments} departments")


def generate_doctors(conn, num_doctors=100):
    """Generate doctor records"""
    print(f"👨‍⚕️ Generating {num_doctors} doctors...")
    
    specializations = [
        "Cardiologist", "Neurologist", "Pediatrician", "Surgeon",
        "Gynecologist", "Orthopedist", "Radiologist", "Oncologist",
        "Psychiatrist", "Dermatologist", "General Practitioner", "Anesthesiologist"
    ]
    
    # Get department IDs
    cursor = conn.cursor()
    cursor.execute("SELECT id FROM departments")
    department_ids = [row[0] for row in cursor.fetchall()]
    
    doctors = []
    for i in range(num_doctors):
        doctors.append((
            fake.first_name(),
            fake.last_name(),
            fake.unique.email(),
            fake.numerify('###-###-####'),
            random.choice(specializations),
            f"LIC-{fake.unique.random_number(digits=8)}",
            random.choice(department_ids),
            fake.date_between(start_date='-20y', end_date='-1y'),
            round(random.uniform(80000, 350000), 2),
            random.choice(['active', 'active', 'active', 'on_leave'])
        ))
    
    execute_batch(cursor, """
        INSERT INTO doctors (first_name, last_name, email, phone, specialization, 
                           license_number, department_id, hire_date, salary, status)
        VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
    """, doctors)
    conn.commit()
    cursor.close()
    print(f"✅ Created {num_doctors} doctors")


def generate_patients(conn, num_patients=1000):
    """Generate patient records with sequential patient numbers"""
    print(f"🏥 Generating {num_patients} patients...")
    
    blood_types = ['A+', 'A-', 'B+', 'B-', 'AB+', 'AB-', 'O+', 'O-']
    genders = ['Male', 'Female', 'Other']
    
    # First, add a patient_number column if it doesn't exist
    cursor = conn.cursor()
    try:
        cursor.execute("""
            ALTER TABLE patients ADD COLUMN IF NOT EXISTS patient_number INTEGER UNIQUE;
        """)
        conn.commit()
    except:
        pass
    
    patients = []
    for patient_num in range(1, num_patients + 1):
        patients.append((
            fake.first_name(),
            fake.last_name(),
            fake.date_of_birth(minimum_age=0, maximum_age=100),
            random.choice(genders),
            random.choice(blood_types),
            fake.email(),
            fake.numerify('###-###-####'),
            fake.street_address(),
            fake.city(),
            fake.state(),
            fake.zipcode(),
            fake.name(),
            fake.numerify('###-###-####'),
            fake.sentence(nb_words=8) if random.random() > 0.7 else None,
            patient_num  # Sequential patient number
        ))
    
    execute_batch(cursor, """
        INSERT INTO patients (first_name, last_name, date_of_birth, gender, blood_type,
                            email, phone, address, city, state, zip_code,
                            emergency_contact_name, emergency_contact_phone, allergies, patient_number)
        VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
    """, patients)
    conn.commit()
    cursor.close()
    print(f"✅ Created {num_patients} patients (Patient Numbers: 1-{num_patients})")


def generate_insurance_providers(conn, num_providers=20):
    """Generate insurance provider records"""
    print(f"🏢 Generating {num_providers} insurance providers...")
    
    insurance_names = [
        "Blue Cross Blue Shield", "Aetna", "UnitedHealthcare", "Cigna",
        "Humana", "Kaiser Permanente", "Anthem", "Medicare", "Medicaid",
        "Tricare", "Oscar Health", "Molina Healthcare", "Centene",
        "WellCare", "Highmark", "Independence Blue Cross", "CareFirst",
        "Mutual of Omaha", "State Farm Health", "Aflac"
    ]
    
    providers = []
    for name in insurance_names[:num_providers]:
        providers.append((
            name,
            fake.numerify('###-###-####'),
            fake.company_email(),
            fake.address(),
            fake.url()
        ))
    
    cursor = conn.cursor()
    execute_batch(cursor, """
        INSERT INTO insurance_providers (name, phone, email, address, website)
        VALUES (%s, %s, %s, %s, %s)
    """, providers)
    conn.commit()
    cursor.close()
    print(f"✅ Created {num_providers} insurance providers")


def generate_patient_insurance(conn):
    """Generate patient insurance records"""
    print("📋 Generating patient insurance records...")
    
    cursor = conn.cursor()
    cursor.execute("SELECT id FROM patients")
    patient_ids = [row[0] for row in cursor.fetchall()]
    
    cursor.execute("SELECT id FROM insurance_providers")
    provider_ids = [row[0] for row in cursor.fetchall()]
    
    # 80% of patients have insurance
    insured_patients = random.sample(patient_ids, int(len(patient_ids) * 0.8))
    
    insurance_records = []
    for patient_id in insured_patients:
        insurance_records.append((
            patient_id,
            random.choice(provider_ids),
            f"POL-{fake.unique.random_number(digits=10)}",
            f"GRP-{fake.random_number(digits=8)}",
            random.choice(['Full', 'Partial', 'Basic']),
            fake.date_between(start_date='-5y', end_date='today'),
            fake.date_between(start_date='today', end_date='+2y'),
            True
        ))
    
    execute_batch(cursor, """
        INSERT INTO patient_insurance (patient_id, insurance_provider_id, policy_number,
                                      group_number, coverage_type, start_date, end_date, is_active)
        VALUES (%s, %s, %s, %s, %s, %s, %s, %s)
    """, insurance_records)
    conn.commit()
    cursor.close()
    print(f"✅ Created {len(insurance_records)} patient insurance records")


def generate_rooms(conn, num_rooms=200):
    """Generate hospital room records"""
    print(f"🛏️ Generating {num_rooms} rooms...")
    
    cursor = conn.cursor()
    cursor.execute("SELECT id FROM departments")
    department_ids = [row[0] for row in cursor.fetchall()]
    
    room_types = ['ICU', 'Private', 'Semi-Private', 'Ward', 'Emergency', 'Operating Room']
    
    rooms = []
    for i in range(1, num_rooms + 1):
        room_type = random.choice(room_types)
        bed_count = 1 if room_type in ['ICU', 'Private'] else random.randint(2, 6)
        
        rooms.append((
            f"R-{i:04d}",
            room_type,
            random.randint(1, 15),
            random.choice(department_ids),
            bed_count,
            random.choice([True, False]),
            round(random.uniform(150, 2500), 2)
        ))
    
    execute_batch(cursor, """
        INSERT INTO rooms (room_number, room_type, floor, department_id, bed_count, 
                          is_occupied, daily_rate)
        VALUES (%s, %s, %s, %s, %s, %s, %s)
    """, rooms)
    conn.commit()
    cursor.close()
    print(f"✅ Created {num_rooms} rooms")


def generate_appointments(conn, num_appointments=2000):
    """Generate appointment records"""
    print(f"📅 Generating {num_appointments} appointments...")
    
    cursor = conn.cursor()
    cursor.execute("SELECT id FROM patients")
    patient_ids = [row[0] for row in cursor.fetchall()]
    
    cursor.execute("SELECT id FROM doctors")
    doctor_ids = [row[0] for row in cursor.fetchall()]
    
    statuses = ['scheduled', 'completed', 'cancelled', 'no_show', 'completed', 'completed']
    
    appointments = []
    for _ in range(num_appointments):
        appointment_date = fake.date_between(start_date='-1y', end_date='+6M')
        appointments.append((
            random.choice(patient_ids),
            random.choice(doctor_ids),
            appointment_date,
            fake.time(),
            random.choice([15, 30, 45, 60]),
            fake.sentence(nb_words=10),
            random.choice(statuses),
            fake.text(max_nb_chars=200) if random.random() > 0.5 else None
        ))
    
    execute_batch(cursor, """
        INSERT INTO appointments (patient_id, doctor_id, appointment_date, appointment_time,
                                 duration_minutes, reason, status, notes)
        VALUES (%s, %s, %s, %s, %s, %s, %s, %s)
    """, appointments)
    conn.commit()
    cursor.close()
    print(f"✅ Created {num_appointments} appointments")


def generate_admissions(conn, num_admissions=500):
    """Generate admission records"""
    print(f"🏥 Generating {num_admissions} admissions...")
    
    cursor = conn.cursor()
    cursor.execute("SELECT id FROM patients")
    patient_ids = [row[0] for row in cursor.fetchall()]
    
    cursor.execute("SELECT id FROM doctors")
    doctor_ids = [row[0] for row in cursor.fetchall()]
    
    cursor.execute("SELECT id FROM rooms")
    room_ids = [row[0] for row in cursor.fetchall()]
    
    admissions = []
    for _ in range(num_admissions):
        admission_date = fake.date_time_between(start_date='-2y', end_date='now')
        
        # 70% have been discharged
        if random.random() > 0.3:
            discharge_date = admission_date + timedelta(days=random.randint(1, 30))
            status = 'discharged'
        else:
            discharge_date = None
            status = 'admitted'
        
        admissions.append((
            random.choice(patient_ids),
            random.choice(doctor_ids),
            random.choice(room_ids),
            admission_date,
            discharge_date,
            fake.sentence(nb_words=12),
            fake.sentence(nb_words=15),
            fake.text(max_nb_chars=300),
            status
        ))
    
    execute_batch(cursor, """
        INSERT INTO admissions (patient_id, doctor_id, room_id, admission_date, discharge_date,
                               reason, diagnosis, treatment_plan, status)
        VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s)
    """, admissions)
    conn.commit()
    cursor.close()
    print(f"✅ Created {num_admissions} admissions")


def generate_medical_records(conn, num_records=3000):
    """Generate medical record entries"""
    print(f"📋 Generating {num_records} medical records...")
    
    cursor = conn.cursor()
    cursor.execute("SELECT id FROM patients")
    patient_ids = [row[0] for row in cursor.fetchall()]
    
    cursor.execute("SELECT id FROM doctors")
    doctor_ids = [row[0] for row in cursor.fetchall()]
    
    visit_types = ['routine', 'emergency', 'follow_up', 'consultation']
    
    records = []
    for _ in range(num_records):
        records.append((
            random.choice(patient_ids),
            random.choice(doctor_ids),
            fake.date_between(start_date='-2y', end_date='today'),
            random.choice(visit_types),
            fake.sentence(nb_words=15),
            fake.sentence(nb_words=20),
            fake.text(max_nb_chars=200),
            fake.text(max_nb_chars=150),
            f"{random.randint(90, 180)}/{random.randint(60, 120)}",
            round(random.uniform(36.0, 39.5), 1),
            random.randint(60, 120),
            round(random.uniform(45, 120), 1)
        ))
    
    execute_batch(cursor, """
        INSERT INTO medical_records (patient_id, doctor_id, visit_date, visit_type, symptoms,
                                    diagnosis, treatment, notes, vital_signs_bp, vital_signs_temp,
                                    vital_signs_pulse, vital_signs_weight)
        VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
    """, records)
    conn.commit()
    cursor.close()
    print(f"✅ Created {num_records} medical records")


def generate_medications(conn, num_medications=200):
    """Generate medication master list"""
    print(f"💊 Generating {num_medications} medications...")
    
    medication_types = ['Tablet', 'Capsule', 'Injection', 'Syrup', 'Topical', 'Inhaler']
    categories = ['Antibiotic', 'Painkiller', 'Antiviral', 'Antifungal', 'Antihistamine',
                 'Antidepressant', 'Blood Pressure', 'Diabetes', 'Heart Disease']
    
    medications = []
    for i in range(num_medications):
        medications.append((
            fake.word().capitalize() + random.choice(['cillin', 'mycin', 'pril', 'olol', 'statin']),
            fake.word().lower() + 'acetate',
            fake.company() + ' ' + random.choice(['RX', 'Plus', 'Max']),
            random.choice(medication_types),
            random.choice(categories),
            fake.company(),
            round(random.uniform(5, 500), 2),
            f"{random.choice([10, 25, 50, 100, 250, 500])}mg",
            random.choice([True, False]),
            fake.sentence(nb_words=10),
            fake.sentence(nb_words=8),
            random.randint(0, 10000),
            fake.date_between(start_date='today', end_date='+3y')
        ))
    
    cursor = conn.cursor()
    execute_batch(cursor, """
        INSERT INTO medications (medication_name, generic_name, brand_name, medication_type,
                                category, manufacturer, unit_price, dosage_forms,
                                requires_prescription, side_effects, contraindications,
                                stock_quantity, expiry_date)
        VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
    """, medications)
    conn.commit()
    cursor.close()
    print(f"✅ Created {num_medications} medications")


def generate_prescriptions(conn, num_prescriptions=4000):
    """Generate prescription records"""
    print(f"💊 Generating {num_prescriptions} prescriptions...")
    
    cursor = conn.cursor()
    cursor.execute("SELECT id FROM medical_records LIMIT 2000")
    medical_record_ids = [row[0] for row in cursor.fetchall()]
    
    cursor.execute("SELECT id FROM patients")
    patient_ids = [row[0] for row in cursor.fetchall()]
    
    cursor.execute("SELECT id FROM doctors")
    doctor_ids = [row[0] for row in cursor.fetchall()]
    
    cursor.execute("SELECT medication_name FROM medications")
    medications = [row[0] for row in cursor.fetchall()]
    
    frequencies = ['Once daily', 'Twice daily', 'Three times daily', 'Every 6 hours', 'As needed']
    
    prescriptions = []
    for _ in range(num_prescriptions):
        prescriptions.append((
            random.choice(medical_record_ids) if random.random() > 0.3 else None,
            random.choice(patient_ids),
            random.choice(doctor_ids),
            random.choice(medications),
            f"{random.choice([10, 25, 50, 100])}mg",
            random.choice(frequencies),
            random.randint(7, 90),
            fake.sentence(nb_words=12),
            random.randint(0, 3),
            fake.date_between(start_date='-1y', end_date='today'),
            random.choice(['active', 'completed', 'cancelled'])
        ))
    
    execute_batch(cursor, """
        INSERT INTO prescriptions (medical_record_id, patient_id, doctor_id, medication_name,
                                  dosage, frequency, duration_days, instructions, refills_allowed,
                                  prescribed_date, status)
        VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
    """, prescriptions)
    conn.commit()
    cursor.close()
    print(f"✅ Created {num_prescriptions} prescriptions")


def generate_lab_tests(conn, num_tests=2500):
    """Generate lab test records"""
    print(f"🔬 Generating {num_tests} lab tests...")
    
    cursor = conn.cursor()
    cursor.execute("SELECT id FROM patients")
    patient_ids = [row[0] for row in cursor.fetchall()]
    
    cursor.execute("SELECT id FROM doctors")
    doctor_ids = [row[0] for row in cursor.fetchall()]
    
    cursor.execute("SELECT id FROM medical_records LIMIT 1500")
    medical_record_ids = [row[0] for row in cursor.fetchall()]
    
    test_names = ['Complete Blood Count', 'Blood Glucose', 'Lipid Panel', 'Liver Function',
                 'Kidney Function', 'Thyroid Panel', 'Urinalysis', 'Chest X-Ray',
                 'CT Scan', 'MRI', 'Ultrasound', 'ECG', 'Echocardiogram']
    test_types = ['Blood', 'Imaging', 'Urine', 'Cardiac', 'Scan']
    
    lab_tests = []
    for _ in range(num_tests):
        lab_tests.append((
            random.choice(patient_ids),
            random.choice(doctor_ids),
            random.choice(medical_record_ids) if random.random() > 0.4 else None,
            random.choice(test_names),
            random.choice(test_types),
            fake.date_between(start_date='-1y', end_date='today'),
            fake.text(max_nb_chars=200),
            str(round(random.uniform(1, 200), 2)),
            f"{round(random.uniform(1, 150), 1)}-{round(random.uniform(151, 300), 1)}",
            random.choice(['pending', 'completed', 'abnormal', 'completed']),
            fake.name(),
            fake.sentence(nb_words=10) if random.random() > 0.6 else None
        ))
    
    execute_batch(cursor, """
        INSERT INTO lab_tests (patient_id, doctor_id, medical_record_id, test_name, test_type,
                              test_date, results, results_value, normal_range, status,
                              lab_technician, notes)
        VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
    """, lab_tests)
    conn.commit()
    cursor.close()
    print(f"✅ Created {num_tests} lab tests")


def generate_billing(conn, num_bills=1500):
    """Generate billing records"""
    print(f"💰 Generating {num_bills} billing records...")
    
    cursor = conn.cursor()
    cursor.execute("SELECT id FROM patients")
    patient_ids = [row[0] for row in cursor.fetchall()]
    
    cursor.execute("SELECT id FROM admissions LIMIT 400")
    admission_ids = [row[0] for row in cursor.fetchall()]
    
    cursor.execute("SELECT id FROM appointments LIMIT 1000")
    appointment_ids = [row[0] for row in cursor.fetchall()]
    
    payment_statuses = ['pending', 'partial', 'paid', 'overdue', 'paid', 'paid']
    payment_methods = ['Cash', 'Card', 'Insurance', 'Check', 'Online']
    
    bills = []
    for i in range(num_bills):
        total_amount = round(random.uniform(100, 50000), 2)
        insurance_covered = round(total_amount * random.uniform(0, 0.8), 2)
        patient_responsibility = round(total_amount - insurance_covered, 2)
        status = random.choice(payment_statuses)
        
        bills.append((
            random.choice(patient_ids),
            random.choice(admission_ids) if random.random() > 0.6 else None,
            random.choice(appointment_ids) if random.random() > 0.5 else None,
            f"INV-{fake.unique.random_number(digits=10)}",
            fake.date_between(start_date='-1y', end_date='today'),
            total_amount,
            insurance_covered,
            patient_responsibility,
            status,
            fake.date_between(start_date='-6M', end_date='today') if status == 'paid' else None,
            random.choice(payment_methods) if status == 'paid' else None
        ))
    
    execute_batch(cursor, """
        INSERT INTO billing (patient_id, admission_id, appointment_id, invoice_number, invoice_date,
                            total_amount, insurance_covered, patient_responsibility, payment_status,
                            payment_date, payment_method)
        VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
    """, bills)
    conn.commit()
    cursor.close()
    print(f"✅ Created {num_bills} billing records")


def generate_observations(conn, num_observations=2000):
    """Generate observation records"""
    print(f"📝 Generating {num_observations} observations...")
    
    cursor = conn.cursor()
    cursor.execute("SELECT id FROM patients")
    patient_ids = [row[0] for row in cursor.fetchall()]
    
    cursor.execute("SELECT id FROM doctors")
    doctor_ids = [row[0] for row in cursor.fetchall()]
    
    cursor.execute("SELECT id FROM medical_records LIMIT 1000")
    medical_record_ids = [row[0] for row in cursor.fetchall()]
    
    cursor.execute("SELECT id FROM admissions LIMIT 300")
    admission_ids = [row[0] for row in cursor.fetchall()]
    
    observation_types = ['Clinical', 'Nursing', 'Progress Note', 'Assessment']
    severities = ['Normal', 'Concerning', 'Critical', 'Normal', 'Normal']
    
    observations = []
    for _ in range(num_observations):
        observations.append((
            random.choice(patient_ids),
            random.choice(doctor_ids),
            random.choice(medical_record_ids) if random.random() > 0.5 else None,
            random.choice(admission_ids) if random.random() > 0.7 else None,
            fake.date_time_between(start_date='-1y', end_date='now'),
            random.choice(observation_types),
            fake.sentence(nb_words=8),
            fake.text(max_nb_chars=300),
            random.choice(severities),
            fake.name()
        ))
    
    execute_batch(cursor, """
        INSERT INTO observations (patient_id, doctor_id, medical_record_id, admission_id,
                                 observation_date, observation_type, title, description,
                                 severity, recorded_by)
        VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
    """, observations)
    conn.commit()
    cursor.close()
    print(f"✅ Created {num_observations} observations")


def generate_follow_ups(conn, num_follow_ups=1500):
    """Generate follow-up records"""
    print(f"📆 Generating {num_follow_ups} follow-ups...")
    
    cursor = conn.cursor()
    cursor.execute("SELECT id FROM patients")
    patient_ids = [row[0] for row in cursor.fetchall()]
    
    cursor.execute("SELECT id FROM doctors")
    doctor_ids = [row[0] for row in cursor.fetchall()]
    
    cursor.execute("SELECT id FROM appointments LIMIT 800")
    appointment_ids = [row[0] for row in cursor.fetchall()]
    
    cursor.execute("SELECT id FROM admissions LIMIT 400")
    admission_ids = [row[0] for row in cursor.fetchall()]
    
    priorities = ['Routine', 'Important', 'Urgent', 'Routine', 'Routine']
    statuses = ['scheduled', 'completed', 'rescheduled', 'cancelled']
    
    follow_ups = []
    for _ in range(num_follow_ups):
        follow_up_date = fake.date_between(start_date='-6M', end_date='+6M')
        status = random.choice(statuses)
        
        follow_ups.append((
            random.choice(patient_ids),
            random.choice(doctor_ids),
            random.choice(appointment_ids) if random.random() > 0.5 else None,
            random.choice(admission_ids) if random.random() > 0.7 else None,
            follow_up_date,
            fake.time(),
            fake.sentence(nb_words=12),
            fake.text(max_nb_chars=200),
            status,
            fake.text(max_nb_chars=150) if status == 'completed' else None,
            fake.date_between(start_date=follow_up_date, end_date='+6M') if status == 'completed' and random.random() > 0.6 else None,
            random.choice(priorities)
        ))
    
    execute_batch(cursor, """
        INSERT INTO follow_ups (patient_id, doctor_id, original_appointment_id, original_admission_id,
                               follow_up_date, follow_up_time, reason, instructions, status,
                               outcome, next_follow_up_date, priority)
        VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
    """, follow_ups)
    conn.commit()
    cursor.close()
    print(f"✅ Created {num_follow_ups} follow-ups")


def generate_procedures(conn, num_procedures=800):
    """Generate procedure records"""
    print(f"⚕️ Generating {num_procedures} procedures...")
    
    cursor = conn.cursor()
    cursor.execute("SELECT id FROM patients")
    patient_ids = [row[0] for row in cursor.fetchall()]
    
    cursor.execute("SELECT id FROM doctors")
    doctor_ids = [row[0] for row in cursor.fetchall()]
    
    cursor.execute("SELECT id FROM admissions LIMIT 500")
    admission_ids = [row[0] for row in cursor.fetchall()]
    
    cursor.execute("SELECT id FROM rooms LIMIT 100")
    room_ids = [row[0] for row in cursor.fetchall()]
    
    procedure_names = [
        'Appendectomy', 'Coronary Bypass', 'Hip Replacement', 'Knee Arthroscopy',
        'Cataract Surgery', 'Cesarean Section', 'Hernia Repair', 'Gallbladder Removal',
        'Tonsillectomy', 'Endoscopy', 'Colonoscopy', 'Biopsy'
    ]
    procedure_types = ['Surgery', 'Diagnostic', 'Therapeutic']
    anesthesia_types = ['General', 'Local', 'Spinal', 'None']
    statuses = ['scheduled', 'in_progress', 'completed', 'completed', 'completed']
    
    procedures = []
    for _ in range(num_procedures):
        procedures.append((
            random.choice(patient_ids),
            random.choice(doctor_ids),
            random.choice(admission_ids) if random.random() > 0.4 else None,
            random.choice(procedure_names),
            random.choice(procedure_types),
            fake.date_between(start_date='-1y', end_date='+3M'),
            fake.time(),
            random.randint(30, 480),
            random.choice(room_ids),
            fake.text(max_nb_chars=200),
            fake.sentence(nb_words=15),
            fake.sentence(nb_words=10) if random.random() > 0.8 else None,
            random.choice(anesthesia_types),
            f"['{fake.name()}', '{fake.name()}', '{fake.name()}']",
            round(random.uniform(1000, 100000), 2),
            random.choice(statuses),
            fake.text(max_nb_chars=150)
        ))
    
    execute_batch(cursor, """
        INSERT INTO procedures (patient_id, doctor_id, admission_id, procedure_name, procedure_type,
                               procedure_date, procedure_time, duration_minutes, room_id, description,
                               outcome, complications, anesthesia_type, staff_involved, cost, status, notes)
        VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
    """, procedures)
    conn.commit()
    cursor.close()
    print(f"✅ Created {num_procedures} procedures")


def generate_allergies(conn, num_allergies=1200):
    """Generate allergy records"""
    print(f"🤧 Generating {num_allergies} allergies...")
    
    cursor = conn.cursor()
    cursor.execute("SELECT id FROM patients")
    patient_ids = [row[0] for row in cursor.fetchall()]
    
    cursor.execute("SELECT id FROM doctors LIMIT 50")
    doctor_ids = [row[0] for row in cursor.fetchall()]
    
    allergens = [
        'Penicillin', 'Amoxicillin', 'Aspirin', 'Ibuprofen', 'Latex', 'Peanuts',
        'Shellfish', 'Eggs', 'Milk', 'Soy', 'Wheat', 'Tree Nuts', 'Dust Mites',
        'Pollen', 'Pet Dander', 'Bee Stings', 'Contrast Dye', 'Sulfa Drugs'
    ]
    allergy_types = ['Medication', 'Food', 'Environmental', 'Other']
    severities = ['Mild', 'Moderate', 'Severe', 'Life-threatening']
    
    allergies = []
    selected_patients = random.sample(patient_ids, min(num_allergies, len(patient_ids)))
    
    for patient_id in selected_patients:
        allergies.append((
            patient_id,
            random.choice(allergens),
            random.choice(allergy_types),
            random.choice(severities),
            fake.sentence(nb_words=15),
            fake.date_between(start_date='-10y', end_date='today'),
            random.choice(doctor_ids) if random.random() > 0.3 else None,
            fake.sentence(nb_words=8) if random.random() > 0.6 else None,
            True
        ))
    
    execute_batch(cursor, """
        INSERT INTO allergies (patient_id, allergen, allergy_type, severity, reaction,
                              diagnosed_date, diagnosed_by_doctor_id, notes, is_active)
        VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s)
    """, allergies)
    conn.commit()
    cursor.close()
    print(f"✅ Created {len(allergies)} allergy records")


def main():
    """Main execution function"""
    print("\n" + "="*70)
    print("🏥 HOSPITAL SYNTHETIC DATA GENERATOR".center(70))
    print("="*70 + "\n")
    
    try:
        # Connect to database
        print("🔌 Connecting to Supabase database...")
        conn = get_db_connection()
        print("✅ Connected successfully!\n")
        
        # Generate data in order (respecting foreign key constraints)
        generate_departments(conn, NUM_DEPARTMENTS)
        generate_doctors(conn, NUM_DOCTORS)
        generate_patients(conn, NUM_PATIENTS)
        generate_insurance_providers(conn, NUM_INSURANCE_PROVIDERS)
        generate_patient_insurance(conn)
        generate_rooms(conn, 200)
        generate_appointments(conn, 2000)
        generate_admissions(conn, 500)
        generate_medical_records(conn, 3000)
        generate_medications(conn, 200)
        generate_prescriptions(conn, 4000)
        generate_lab_tests(conn, 2500)
        generate_billing(conn, 1500)
        generate_observations(conn, 2000)
        generate_follow_ups(conn, 1500)
        generate_procedures(conn, 800)
        generate_allergies(conn, 1200)
        
        # Close connection
        conn.close()
        
        print("\n" + "="*70)
        print("✅ ALL DATA GENERATED SUCCESSFULLY!".center(70))
        print("="*70)
        print(f"\n📊 Summary:")
        print(f"   • {NUM_PATIENTS:,} Patients (Patient Numbers: 1-{NUM_PATIENTS})")
        print(f"   • {NUM_DOCTORS:,} Doctors")
        print(f"   • {NUM_DEPARTMENTS:,} Departments")
        print(f"   • 200 Rooms")
        print(f"   • 2,000 Appointments")
        print(f"   • 500 Admissions")
        print(f"   • 3,000 Medical Records")
        print(f"   • 200 Medications")
        print(f"   • 4,000 Prescriptions")
        print(f"   • 2,500 Lab Tests")
        print(f"   • 1,500 Billing Records")
        print(f"   • 2,000 Observations")
        print(f"   • 1,500 Follow-ups")
        print(f"   • 800 Procedures")
        print(f"   • 1,200 Allergies")
        print("\n🎉 Your hospital database is ready to use!")
        
    except Exception as e:
        print(f"\n❌ Error: {str(e)}")
        import traceback
        traceback.print_exc()


if __name__ == "__main__":
    main()
