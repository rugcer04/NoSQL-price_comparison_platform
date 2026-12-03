# Padaro vartotoją administratoriumi.
# Paleisti: python make_admin.py el@pastas.lt

import sys
from db import mongo_db

email = sys.argv[1].strip().lower()
result = mongo_db.users.update_one({"email": email}, {"$set": {"role": "admin"}})

if result.matched_count:
    print(f"{email} dabar administratorius")
else:
    print(f"Vartotojas {email} nerastas")