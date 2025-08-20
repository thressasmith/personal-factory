from pathlib import Path
from typing import List, Dict, Any
import os
from datetime import datetime
import pandas as pd

try:
    from openpyxl import Workbook
    from openpyxl.styles import Font, PatternFill, Alignment
    from openpyxl.utils.dataframe import dataframe_to_rows
    OPENPYXL_AVAILABLE = True
except ImportError:
    OPENPYXL_AVAILABLE = False

from artifacts.artifacts import make_artifact

def make_pricing_sheet(tiers: List[Dict], output_dir: str = None) -> Path:
    """
    Create a pricing sheet with formulas for totals
    
    Args:
        tiers: List of pricing tier dicts with keys like name, price, features
        output_dir: Optional output directory
    
    Returns:
        Path to the created Excel file
    """
    if not OPENPYXL_AVAILABLE:
        raise ImportError("openpyxl is required for Excel file creation")
    
    wb = Workbook()
    ws = wb.active
    ws.title = "Pricing Tiers"
    
    # Headers
    headers = ["Tier", "Monthly Price", "Annual Price", "Annual Savings", "Features"]
    for col, header in enumerate(headers, 1):
        cell = ws.cell(row=1, column=col, value=header)
        cell.font = Font(bold=True)
        cell.fill = PatternFill(start_color="366092", end_color="366092", fill_type="solid")
        cell.alignment = Alignment(horizontal="center")
    
    # Data rows
    for row, tier in enumerate(tiers, 2):
        ws.cell(row=row, column=1, value=tier.get('name', f'Tier {row-1}'))
        
        monthly_price = tier.get('monthly_price', 0)
        ws.cell(row=row, column=2, value=monthly_price)
        
        # Annual price with formula (10% discount)
        annual_formula = f"=B{row}*12*0.9"
        ws.cell(row=row, column=3, value=annual_formula)
        
        # Annual savings formula
        savings_formula = f"=B{row}*12-C{row}"
        ws.cell(row=row, column=4, value=savings_formula)
        
        # Features (concatenated list)
        features = tier.get('features', [])
        features_text = "; ".join(features) if features else "Standard features"
        ws.cell(row=row, column=5, value=features_text)
    
    # Summary row
    summary_row = len(tiers) + 3
    ws.cell(row=summary_row, column=1, value="TOTALS")
    ws.cell(row=summary_row, column=1).font = Font(bold=True)
    
    # Total monthly revenue (sum of all monthly prices)
    total_monthly_formula = f"=SUM(B2:B{len(tiers)+1})"
    ws.cell(row=summary_row, column=2, value=total_monthly_formula)
    
    # Total annual revenue
    total_annual_formula = f"=SUM(C2:C{len(tiers)+1})"
    ws.cell(row=summary_row, column=3, value=total_annual_formula)
    
    # Total savings
    total_savings_formula = f"=SUM(D2:D{len(tiers)+1})"
    ws.cell(row=summary_row, column=4, value=total_savings_formula)
    
    # Auto-adjust column widths
    for column in ws.columns:
        max_length = 0
        column_letter = column[0].column_letter
        for cell in column:
            try:
                if len(str(cell.value)) > max_length:
                    max_length = len(str(cell.value))
            except:
                pass
        adjusted_width = min(max_length + 2, 50)
        ws.column_dimensions[column_letter].width = adjusted_width
    
    # Save file
    if output_dir is None:
        output_dir = "out"
    
    os.makedirs(output_dir, exist_ok=True)
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    filename = f"pricing_{timestamp}.xlsx"
    filepath = Path(output_dir) / filename
    
    wb.save(str(filepath))
    
    # Register artifact
    artifact = make_artifact(
        path=filepath,
        title="Pricing Sheet",
        type="spreadsheet",
        inputs_json={"tiers": tiers}
    )
    
    return filepath

def write_table_to_xlsx(df: pd.DataFrame, path: Path) -> Path:
    """
    Write a pandas DataFrame to an Excel file
    
    Args:
        df: DataFrame to write
        path: Output file path
    
    Returns:
        Path to the created file
    """
    if not OPENPYXL_AVAILABLE:
        raise ImportError("openpyxl is required for Excel file creation")
    
    # Ensure directory exists
    path.parent.mkdir(parents=True, exist_ok=True)
    
    # Write DataFrame to Excel
    with pd.ExcelWriter(path, engine='openpyxl') as writer:
        df.to_excel(writer, index=False, sheet_name='Data')
        
        # Get the workbook and worksheet
        workbook = writer.book
        worksheet = writer.sheets['Data']
        
        # Style the header row
        for cell in worksheet[1]:
            cell.font = Font(bold=True)
            cell.fill = PatternFill(start_color="366092", end_color="366092", fill_type="solid")
            cell.alignment = Alignment(horizontal="center")
        
        # Auto-adjust column widths
        for column in worksheet.columns:
            max_length = 0
            column_letter = column[0].column_letter
            for cell in column:
                try:
                    if len(str(cell.value)) > max_length:
                        max_length = len(str(cell.value))
                except:
                    pass
            adjusted_width = min(max_length + 2, 50)
            worksheet.column_dimensions[column_letter].width = adjusted_width
    
    # Register artifact
    artifact = make_artifact(
        path=path,
        title="Data Table",
        type="spreadsheet",
        inputs_json={"rows": len(df), "columns": len(df.columns)}
    )
    
    return path

def create_sample_data_sheet(output_dir: str = None) -> Path:
    """Create a sample data sheet for demonstration"""
    
    # Sample data
    data = {
        'Product': ['Basic Plan', 'Pro Plan', 'Enterprise Plan'],
        'Monthly Price': [29, 99, 299],
        'Users': [5, 25, 'Unlimited'],
        'Storage (GB)': [10, 100, 1000],
        'Support': ['Email', 'Email + Chat', 'Priority Phone']
    }
    
    df = pd.DataFrame(data)
    
    if output_dir is None:
        output_dir = "out"
    
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    filename = f"sample_data_{timestamp}.xlsx"
    filepath = Path(output_dir) / filename
    
    return write_table_to_xlsx(df, filepath)
