"""Density calculation and status determination."""

def calculate_density_status(count: int, area_m2: float, adjustment_factor: float = 1.0):
    """Calculate density and determine status."""
    density = count / area_m2 if area_m2 > 0 else 0
    
    # Base thresholds (people per m²)
    safe_density = 0.5 * adjustment_factor
    warning_density = 1.0 * adjustment_factor  
    critical_density = 2.0 * adjustment_factor
    
    safe_count = int(safe_density * area_m2)
    warning_count = int(warning_density * area_m2)
    critical_count = int(critical_density * area_m2)
    
    if count <= safe_count:
        status = 'SAFE'
        color = (0, 200, 0)
    elif count <= warning_count:
        status = 'WARNING'
        color = (0, 220, 220)
    elif count <= critical_count:
        status = 'CRITICAL'
        color = (0, 60, 255)
    else:
        status = 'DANGER'
        color = (0, 0, 130)
    
    return {
        'count': count,
        'density': density,
        'status': status,
        'color': color,
        'safe_count': safe_count,
        'warning_count': warning_count,
        'critical_count': critical_count
    }
