import sys
import json
from passporteye import read_mrz
from datetime import datetime

def parse_date(date_str, type='dob'):
    """
    Parse MRZ date string (YYMMDD) to YYYY-MM-DD.
    Handles century ambiguity:
    - Expiration: assumed to be 20YY
    - DOB: if YY > current_year_short + 1, assumed 19YY, else 20YY
    """
    if not date_str or len(date_str) != 6 or not date_str.isdigit():
        return None
    
    yy = int(date_str[:2])
    mm = date_str[2:4]
    dd = date_str[4:6]
    
    current_year = datetime.now().year
    current_year_short = current_year % 100
    
    full_year = 0
    if type == 'expiration':
        # Expiration is almost always 2000+
        full_year = 2000 + yy
    else:
        # DOB logic
        # If YY is surprisingly high relative to current year, it's 1900s
        # e.g., if current is 26, and YY is 90 -> 1990
        # if YY is 10 -> 2010
        # Buffer of 1 year into future for DOB (just in case)
        if yy > current_year_short + 1:
            full_year = 1900 + yy
        else:
            full_year = 2000 + yy
            
    # Validate date components
    try:
        dt = datetime(full_year, int(mm), int(dd))
        return dt.strftime("%Y-%m-%d")
    except ValueError:
        return None

def process_passport(image_path):
    try:
        # read_mrz will attempt to find MRZ in the image
        mrz = read_mrz(image_path)
    except Exception as e:
        # Catch errors like TesseractNotFoundError which might occur
        return {"valid": False, "error": f"Error processing image: {str(e)}. Ensure Tesseract is installed."}

    if mrz is None:
        return {"valid": False, "error": "MRZ not found in image"}

    mrz_data = mrz.to_dict()
    
    # Calculate validity based on check digits if available
    # PassportEye provides 'valid_score' which is % of correct check digits
    is_valid = mrz_data.get('valid_score', 0) == 100
    
    result = {
        "passport_number": mrz_data.get('number', '').replace('<', '').strip(),
        "nationality": mrz_data.get('country', '').replace('<', '').strip(),
        "surname": mrz_data.get('surname', '').replace('<', '').strip(),
        "given_names": mrz_data.get('names', '').replace('<', '').strip(),
        "date_of_birth": parse_date(mrz_data.get('date_of_birth'), 'dob'),
        "sex": mrz_data.get('sex', '').replace('<', '').strip(),
        "expiration_date": parse_date(mrz_data.get('expiration_date'), 'expiration'),
        "valid": is_valid
    }
    
    return result

if __name__ == "__main__":
    if len(sys.argv) < 2:
        print(json.dumps({"error": "Please provide an image path as an argument"}))
        sys.exit(1)
        
    image_path = sys.argv[1]
    info = process_passport(image_path)
    print(json.dumps(info, indent=2))
