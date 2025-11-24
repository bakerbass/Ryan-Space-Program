"""
Debug script to understand the actual exception from Horizons/astroquery
"""

import sys
from astroquery.jplhorizons import Horizons
from astropy.time import Time

print("Testing actual Horizons API call to reproduce the error...")
print("="*70)

# Simulate what the app does
body_id = 399  # Earth
now = Time.now()
start_time = now.jd
stop_time = start_time + 365 * 2

print(f"Body ID: {body_id}")
print(f"Start time (JD): {start_time}")
print(f"Stop time (JD): {stop_time}")
print()

try:
    print("Creating Horizons object...")
    obj = Horizons(id=body_id, location='@sun', epochs={'start': start_time, 'stop': stop_time, 'step': '3d'})
    
    print("Fetching vectors...")
    vectors = obj.vectors()
    
    print(f"✅ Success! Got {len(vectors)} data points")
    print(f"Columns: {vectors.colnames}")
    print(f"First row: {vectors[0]}")
    
except Exception as e:
    print(f"\n❌ Exception occurred!")
    print(f"Exception type: {type(e)}")
    print(f"Exception class name: {type(e).__name__}")
    print()
    
    # Try different string conversion methods
    print("Testing string conversions:")
    print("-" * 70)
    
    # Test 1: str()
    print("\n1. Testing str(e):")
    try:
        result = str(e)
        print(f"   SUCCESS: {result[:100]}...")
    except Exception as str_err:
        print(f"   FAILED: {type(str_err).__name__}: {str_err}")
    
    # Test 2: repr()
    print("\n2. Testing repr(e):")
    try:
        result = repr(e)
        print(f"   SUCCESS: {result[:100]}...")
    except Exception as repr_err:
        print(f"   FAILED: {type(repr_err).__name__}: {repr_err}")
    
    # Test 3: Direct access to args
    print("\n3. Testing e.args:")
    try:
        print(f"   e.args = {e.args}")
        if e.args:
            print(f"   e.args[0] type = {type(e.args[0])}")
            print(f"   e.args[0] = {e.args[0]}")
    except Exception as args_err:
        print(f"   FAILED: {type(args_err).__name__}: {args_err}")
    
    # Test 4: Check if exception has __str__ method
    print("\n4. Checking __str__ method:")
    try:
        print(f"   Has __str__: {hasattr(e, '__str__')}")
        if hasattr(e, '__str__'):
            str_method = e.__str__
            print(f"   __str__ method: {str_method}")
            result = str_method()
            print(f"   Result: {result[:100]}...")
    except Exception as method_err:
        print(f"   FAILED: {type(method_err).__name__}: {method_err}")
    
    # Test 5: Check exception attributes
    print("\n5. Exception attributes:")
    try:
        attrs = dir(e)
        print(f"   Total attributes: {len(attrs)}")
        relevant_attrs = [a for a in attrs if not a.startswith('_')]
        print(f"   Public attributes: {relevant_attrs}")
        
        for attr in relevant_attrs[:5]:  # Show first 5
            try:
                value = getattr(e, attr)
                print(f"     {attr} = {value} (type: {type(value).__name__})")
            except:
                print(f"     {attr} = <access failed>")
    except Exception as attr_err:
        print(f"   FAILED: {type(attr_err).__name__}: {attr_err}")
    
    print("\n" + "="*70)
    print("RECOMMENDATION:")
    print("Based on the test results above, we can determine the best")
    print("way to safely convert this exception to a string.")
