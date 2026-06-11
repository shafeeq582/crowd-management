"""Zone mapping and analysis."""
from typing import List, Tuple, Dict

class ZoneMapper:
    """Maps people to zones."""
    
    @staticmethod
    def point_in_polygon(point: Tuple[int, int], polygon: List[Tuple[int, int]]) -> bool:
        x, y = point
        n = len(polygon)
        inside = False
        
        p1x, p1y = polygon[0]
        for i in range(1, n + 1):
            p2x, p2y = polygon[i % n]
            if y > min(p1y, p2y):
                if y <= max(p1y, p2y):
                    if x <= max(p1x, p2x):
                        if p1y != p2y:
                            xinters = (y - p1y) * (p2x - p1x) / (p2y - p1y) + p1x
                        if p1x == p2x or x <= xinters:
                            inside = not inside
            p1x, p1y = p2x, p2y
        
        return inside
    
    def map_people_to_zones(self, person_centers: List, zones: List) -> Dict:
        zone_counts = {}
        
        for zone in zones:
            zone_id = zone['zone_id']
            count = sum(1 for center in person_centers 
                       if self.point_in_polygon(center, zone['points']))
            
            zone_counts[zone_id] = {
                'zone_id': zone_id,
                'zone_name': zone['zone_name'],
                'count': count,
                'area_m2': zone['area_m2']
            }
        
        return zone_counts
