"""
Dataset generation script for HOUSEPREDICT 2.0.
Explicitly generates a synthetic demonstration dataset for Ahmedabad micro-markets
strictly labeled as demonstration data for college project purposes.
"""
import os
import random
import pandas as pd
from pathlib import Path

def generate_ahmedabad_demo_dataset(num_samples=1200, output_path=None):
    if output_path is None:
        base_dir = Path(__file__).resolve().parent
        output_path = base_dir / 'ahmedabad_house_prices_demo.csv'

    random.seed(42)

    # Base rate per sq.ft by micro-location in Ahmedabad (approximate real-world rates in INR)
    location_base_rates = {
        'bodakdev': 5600,
        'prahlad-nagar': 6200,
        'vastrapur': 5400,
        'satellite': 5800,
        'sg-highway': 6800,
        'thaltej': 5900,
        'navrangpura': 5100,
        'chandkheda': 3800
    }

    type_multipliers = {
        'apartment': 1.0,
        'villa': 1.25,
        'penthouse': 1.35,
        'premium-home': 1.15
    }

    condition_factors = {
        'new': 1.08,
        'excellent': 1.04,
        'good': 1.00,
        'average': 0.94,
        'renovation': 0.86
    }

    age_factors = {
        'under-1': 1.05,
        '1-5': 1.00,
        '5-10': 0.95,
        '10-plus': 0.88,
        'under-construction': 0.92
    }

    records = []
    locations = list(location_base_rates.keys())
    property_types = list(type_multipliers.keys())
    conditions = list(condition_factors.keys())
    ages = list(age_factors.keys())

    for i in range(num_samples):
        loc = random.choice(locations)
        ptype = random.choice(property_types)
        
        # Typical configurations
        if ptype == 'apartment':
            bhk = random.choices([1, 2, 3, 4], weights=[0.15, 0.45, 0.35, 0.05])[0]
            area = random.randint(550, 950) if bhk == 1 else (
                random.randint(900, 1400) if bhk == 2 else (
                    random.randint(1350, 2200) if bhk == 3 else random.randint(2100, 3200)
                )
            )
            bathrooms = max(1, bhk - random.choice([0, 1]))
        elif ptype == 'villa':
            bhk = random.choice([3, 4, 5])
            area = random.randint(2200, 4800)
            bathrooms = bhk
        elif ptype == 'penthouse':
            bhk = random.choice([3, 4, 5])
            area = random.randint(2600, 5200)
            bathrooms = bhk + 1
        else: # premium-home
            bhk = random.choice([3, 4])
            area = random.randint(1800, 3600)
            bathrooms = bhk

        age = random.choice(ages)
        condition = random.choice(conditions)

        # Amenities
        has_parking = 1 if random.random() > 0.1 else 0
        has_security = 1 if random.random() > 0.1 else 0
        has_lift = 1 if (ptype != 'villa' or random.random() > 0.5) else 0
        has_power_backup = 1 if random.random() > 0.3 else 0
        has_balcony = 1 if random.random() > 0.15 else 0
        has_gym = 1 if random.random() > 0.5 else 0
        has_garden = 1 if random.random() > 0.4 else 0
        has_pool = 1 if random.random() > 0.6 else 0

        # Calculate base price with realistic compounding factors
        base_rate = location_base_rates[loc]
        rate = base_rate * type_multipliers[ptype] * condition_factors[condition] * age_factors[age]
        
        amenity_bonus = (
            (has_parking * 0.02) + (has_security * 0.01) + (has_lift * 0.02) +
            (has_power_backup * 0.015) + (has_balcony * 0.01) + (has_gym * 0.02) +
            (has_garden * 0.025) + (has_pool * 0.03)
        )
        rate *= (1.0 + amenity_bonus)

        # Add 3% realistic market noise
        noise = random.uniform(0.97, 1.03)
        final_price = round(area * rate * noise, -3)

        records.append({
            'location': loc,
            'property_type': ptype,
            'area_sqft': area,
            'bedrooms': bhk,
            'bathrooms': bathrooms,
            'property_age': age,
            'property_condition': condition,
            'has_parking': has_parking,
            'has_security': has_security,
            'has_lift': has_lift,
            'has_power_backup': has_power_backup,
            'has_balcony': has_balcony,
            'has_gym': has_gym,
            'has_garden': has_garden,
            'has_pool': has_pool,
            'price_inr': final_price,
            'is_demo_record': 1
        })

    df = pd.DataFrame(records)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    df.to_csv(output_path, index=False)
    print(f"Generated {len(df)} demonstration property records -> {output_path}")
    return output_path

if __name__ == '__main__':
    generate_ahmedabad_demo_dataset()
