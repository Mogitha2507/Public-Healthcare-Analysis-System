import pandas as pd
from django.shortcuts import render, redirect
from django.http import HttpResponse
from .db import hospitals_collection

def process_csv(file):
    try:
        df = pd.read_csv(file)
    except Exception as e:
        return False, f"Error reading CSV: {str(e)}"
    
    # Required columns dynamically based on user request ('Beds', 'Patients')
    required_cols = {'Hospital Name', 'Location Type', 'Beds', 'Patients'}
    if not required_cols.issubset(df.columns):
        return False, f"CSV is missing required columns. Expected: {', '.join(required_cols)}"

    # Clean data
    df.dropna(subset=list(required_cols), inplace=True)
    df['Beds'] = pd.to_numeric(df['Beds'], errors='coerce')
    df['Patients'] = pd.to_numeric(df['Patients'], errors='coerce')
    df.dropna(subset=['Beds', 'Patients'], inplace=True)

    # Calculate Utilization Rate
    df['Utilization Rate'] = (df['Patients'] / df['Beds']) * 100
    df['Utilization Rate'] = df['Utilization Rate'].round(2)

    # Categorize
    def get_status(rate):
        if rate > 85:
            return 'Overcrowded'
        elif rate < 50:
            return 'Underutilized'
        return 'Normal'
    
    df['Status'] = df['Utilization Rate'].apply(get_status)

    # Save to MongoDB
    records = df.to_dict('records')
    
    if records:
        hospitals_collection.delete_many({}) # Clear existing for fresh import
        hospitals_collection.insert_many(records)

    return True, "Data processed successfully."

def upload_view(request):
    if request.method == 'POST' and request.FILES.get('csv_file'):
        csv_file = request.FILES['csv_file']
        if not csv_file.name.endswith('.csv'):
            return render(request, 'dashboard/upload.html', {'error': 'Please upload a valid CSV file.'})
            
        success, msg = process_csv(csv_file)
        if success:
            return redirect('dashboard')
        else:
            return render(request, 'dashboard/upload.html', {'error': msg})

    return render(request, 'dashboard/upload.html')

def dashboard_view(request):
    data = list(hospitals_collection.find({}, {'_id': 0}))
    if not data:
        return render(request, 'dashboard/dashboard.html', {'empty': True})
    
    # Calculate metrics for the frontend
    total_hospitals = len(data)
    avg_utilization = sum(d['Utilization Rate'] for d in data) / total_hospitals if total_hospitals else 0
    overcrowded = sum(1 for d in data if d['Status'] == 'Overcrowded')
    underutilized = sum(1 for d in data if d['Status'] == 'Underutilized')
    
    # Send all data to frontend to be rendered via Chart.js
    context = {
        'total_hospitals': total_hospitals,
        'avg_utilization': round(avg_utilization, 2),
        'overcrowded': overcrowded,
        'underutilized': underutilized,
        'hospitals_data': data,
    }
    
    return render(request, 'dashboard/dashboard.html', context)
