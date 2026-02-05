import pandas as pd
import folium
from folium.plugins import MarkerCluster
import math
import json

# Read CSV file
df = pd.read_csv("hk_school.csv")
print(f"Loaded {len(df)} schools")
print(df.head())

# Create map centered on Hong Kong
# Start at a higher zoom level (13) so individual markers are more visible
m = folium.Map(location=[22.337567347118544, 114.14804687361946], zoom_start=17, tiles='CartoDB Positron')

# Create clustered layer (default view - groups markers when zoomed out)
marker_cluster = MarkerCluster(name="Clustered Schools").add_to(m)

# Create individual layers (alternative view - shows all markers individually)
primary_individual = folium.FeatureGroup(name="Primary (Individual)", show=False).add_to(m)
secondary_individual = folium.FeatureGroup(name="Secondary (Individual)", show=False).add_to(m)

# Counters for debugging
primary_count = 0
secondary_count = 0
skipped_count = 0

# Store school data for JavaScript counting
schools_data = []

for i, row in df.iterrows():
    try:
        # Get coordinates
        lat = row["LATITUDE"]
        lng = row["LONGITUDE"]
        
        # Skip if coordinates are invalid
        if pd.isna(lat) or pd.isna(lng) or math.isnan(lat) or math.isnan(lng):
            skipped_count += 1
            continue
        
        # Get other fields
        telephone = row["TELEPHONE"] if pd.notna(row["TELEPHONE"]) else "N/A"
        english_name = row["ENGLISH NAME"] if pd.notna(row["ENGLISH NAME"]) else "Unknown"
        website = row["WEBSITE"] if pd.notna(row["WEBSITE"]) else ""
        category = str(row["ENGLISH CATEGORY"]).lower()

        # Only add markers for primary or secondary schools
        if "primary" not in category and "secondary" not in category:
            skipped_count += 1
            continue

        # Set color based on category
        if "primary" in category:
            marker_color = "green"
            school_type = "primary"
            primary_count += 1
        else:  # secondary
            marker_color = "blue"
            school_type = "secondary"
            secondary_count += 1
        
        # Store school data for JavaScript counting with full category
        category_full = str(row["ENGLISH CATEGORY"]).strip()
        schools_data.append({
            "lat": float(lat),
            "lng": float(lng),
            "type": school_type,
            "category": category_full,
            "name": english_name
        })

        # Make website hyperlink clickable in popup
        if website and website != "N/A":
            website_link = f'<a href="{website}" target="_blank">🌐 Website</a>'
        else:
            website_link = "No website available"
        
        popup_html = f"""
        <b>Telephone:</b> {telephone}<br>
        <b>English Name:</b> {english_name}<br>
        {website_link}
        """

        tooltip_text = f"Telephone: {telephone}<br>English Name: {english_name}"

        # Create marker with popup (click) and tooltip (hover)
        marker = folium.Marker(
            location=[lat, lng],
            popup=folium.Popup(popup_html, max_width=300),
            tooltip=folium.Tooltip(tooltip_text, sticky=False),
            icon=folium.Icon(color=marker_color)
        )

        # Create a separate marker for the individual layers (to avoid conflicts)
        # Add to clustered layer (default - groups markers when zoomed out)
        marker.add_to(marker_cluster)
        
        # Create duplicate markers for individual layers (for unclustered view)
        marker_individual = folium.Marker(
            location=[lat, lng],
            popup=folium.Popup(popup_html, max_width=300),
            tooltip=folium.Tooltip(tooltip_text, sticky=False),
            icon=folium.Icon(color=marker_color)
        )
        
        if "primary" in category:
            marker_individual.add_to(primary_individual)
        else:  # secondary
            marker_individual.add_to(secondary_individual)
        
        # Debug: print first few markers
        if primary_count + secondary_count <= 5:
            print(f"Added marker {primary_count + secondary_count}: {english_name} at ({lat}, {lng})")
    
    except Exception as e:
        print(f"Error processing row {i}: {e}")
        skipped_count += 1
        continue

# Load MTR Station data from CSV file
# You can add more stations by editing mtr_stations.csv
try:
    mtr_df = pd.read_csv("mtr_stations.csv")
    mtr_stations = []
    for _, row in mtr_df.iterrows():
        # Skip empty rows
        if pd.notna(row["name"]) and pd.notna(row["lat"]) and pd.notna(row["lng"]):
            # Handle spaces in CSV values
            name = str(row["name"]).strip()
            lat_val = row["lat"]
            lng_val = row["lng"]
            id_val = row["id"] if "id" in row else None
            
            # Convert lat/lng to float (handles strings with spaces)
            try:
                lat_float = float(str(lat_val).strip().replace(" ", ""))
                lng_float = float(str(lng_val).strip().replace(" ", ""))
            except:
                continue
            
            mtr_stations.append({
                "name": name,
                "lat": lat_float,
                "lng": lng_float,
                "id": str(id_val).strip() if pd.notna(id_val) else name.lower().replace(" ", "_").replace("'", "").replace(",", "")
            })
    print(f"Loaded {len(mtr_stations)} MTR stations from mtr_stations.csv")
except FileNotFoundError:
    print("Warning: mtr_stations.csv not found. Creating default file...")
    # Create default CSV if it doesn't exist
    default_stations = pd.DataFrame([
        {"name": "Lai Chi Kok MTR Station", "lat": 22.337468109565886, "lng": 114.14791812759381, "id": "lck"},
        {"name": "Kwai Hing MTR Station", "lat": 22.36333461599432, "lng": 114.13119751057448, "id": "kh"},
        {"name": "Kwai Fong MTR Station", "lat": 22.35731930675252, "lng": 114.12803371326123, "id": "kf"},
        {"name": "Cheung Sha Wan MTR Station", "lat": 22.336369295058116, "lng": 114.15571037281128, "id": "csw"}
    ])
    default_stations.to_csv("mtr_stations.csv", index=False)
    mtr_stations = default_stations.to_dict('records')
    print(f"Created mtr_stations.csv with {len(mtr_stations)} default stations")
except Exception as e:
    print(f"Error loading mtr_stations.csv: {e}")
    print("Using default stations...")
    mtr_stations = [
        {"name": "Lai Chi Kok MTR Station", "lat": 22.337468109565886, "lng": 114.14791812759381, "id": "lck"},
        {"name": "Kwai Hing MTR Station", "lat": 22.36333461599432, "lng": 114.13119751057448, "id": "kh"},
        {"name": "Kwai Fong MTR Station", "lat": 22.35731930675252, "lng": 114.12803371326123, "id": "kf"},
        {"name": "Cheung Sha Wan MTR Station", "lat": 22.336369295058116, "lng": 114.15571037281128, "id": "csw"}
    ]

# Create a feature group for MTR stations
mtr_group = folium.FeatureGroup(name="MTR Stations").add_to(m)

# Store circles for dynamic updates
mtr_circles = {}

for station in mtr_stations:
    station_id = station["id"]
    initial_radius = 83  # 1 minute = 83 meters
    
    # Add train marker with custom icon
    train_icon = folium.DivIcon(
        html='<div style="font-size: 24px; color: red;">🚇</div>',
        icon_size=(24, 24),
        icon_anchor=(12, 12)
    )
    
    # Create interactive popup with number input and detailed school counts
    popup_html = f'''
    <div style="min-width: 280px; max-height: 500px; overflow-y: auto;">
        <b>{station["name"]}</b><br>
        <label style="font-size: 0.9em;">
            <input type="checkbox" id="select_{station_id}" 
                   onchange="toggleStationSelection('{station_id}', this.checked)"
                   style="margin-right: 5px;">
            Include in combined count
        </label>
        <hr style="margin: 5px 0;">
        <label for="radius_{station_id}">Walking Time (minutes):</label><br>
        <input type="number" id="radius_{station_id}" 
               value="1" min="1" max="30" step="0.5" 
               style="width: 80px; padding: 5px; margin: 5px 0;"
               onchange="updateCircleRadius('{station_id}', this.value)">
        <br>
        <small>Current radius: <span id="radius_display_{station_id}">83</span> meters</small>
        <hr style="margin: 8px 0;">
        <div style="margin-top: 8px;">
            <b>Schools within radius:</b><br>
            <div style="font-size: 0.9em; margin-top: 5px;">
                <span id="count_aided_primary_{station_id}">-</span> Aided Primary Schools<br>
                <span id="count_aided_secondary_{station_id}">-</span> Aided Secondary Schools<br>
                <span id="count_international_primary_{station_id}">-</span> International Schools (Primary)<br>
                <span id="count_international_secondary_{station_id}">-</span> International Schools (Secondary)<br>
                <span id="count_government_primary_{station_id}">-</span> Government Primary Schools<br>
                <span id="count_government_secondary_{station_id}">-</span> Government Secondary Schools<br>
                <span id="count_esf_primary_{station_id}">-</span> English Schools Foundation (Primary)<br>
                <span id="count_esf_secondary_{station_id}">-</span> English Schools Foundation (Secondary)<br>
                <span id="count_dss_secondary_{station_id}">-</span> Direct Subsidy Scheme Secondary Schools<br>
                <span id="count_private_primary_{station_id}">-</span> Private Primary Schools<br>
                <span id="count_private_secondary_{station_id}">-</span> Private Secondary Schools (Day/Evening)<br>
            </div>
            <hr style="margin: 8px 0;">
            <div style="font-weight: bold;">
                <span id="count_total_primary_{station_id}">-</span> Total Primary Schools<br>
                <span id="count_total_secondary_{station_id}">-</span> Total Secondary Schools<br>
                <span id="count_total_{station_id}">-</span> Total Schools
            </div>
        </div>
    </div>
    '''
    
    marker = folium.Marker(
        location=[station["lat"], station["lng"]],
        popup=folium.Popup(popup_html, max_width=250),
        tooltip=folium.Tooltip(station["name"], sticky=True),
        icon=train_icon
    )
    marker.add_to(mtr_group)
    
    # Add circle for walking distance (stored for dynamic updates)
    circle = folium.Circle(
        location=[station["lat"], station["lng"]],
        radius=initial_radius,
        popup=f'Walking distance from {station["name"]}',
        color='red',
        fill=True,
        fillColor='red',
        fillOpacity=0.2,
        weight=2
    )
    circle.add_to(mtr_group)
    
    # Store circle reference with station data
    mtr_circles[station_id] = {
        "circle": circle,
        "lat": station["lat"],
        "lng": station["lng"],
        "name": station["name"]
    }

print(f"Added {len(mtr_stations)} MTR stations with interactive walking distance circles")

# Add layer control
folium.LayerControl().add_to(m)

# Convert schools data to JSON for JavaScript
schools_json = json.dumps(schools_data)

# Convert station data to JSON for JavaScript (create a dict with id as key, including names)
station_data_dict = {station["id"]: {"lat": station["lat"], "lng": station["lng"], "name": station["name"]} for station in mtr_stations}
station_data_json = json.dumps(station_data_dict)

# Add custom JavaScript for dynamic circle radius updates
# Store station data for JavaScript access
station_data_js = f"""
<script>
// Station data (loaded from CSV)
var stationData = {station_data_json};

// School data for counting
var schoolsData = {schools_json};

// Store circle references
var mtrCircles = {{}};

// Store custom pins (user-added pins)
var customPins = {{}};
var customPinCounter = 0;

// Store selected stations for combined counting
var selectedStations = new Set();

// Store radius values for each station (in meters) to avoid DOM access issues
var stationRadii = {{}};

// Calculate distance between two lat/lng points using Haversine formula (returns meters)
function calculateDistance(lat1, lng1, lat2, lng2) {{
    var R = 6371000; // Earth's radius in meters
    var dLat = (lat2 - lat1) * Math.PI / 180;
    var dLng = (lng2 - lng1) * Math.PI / 180;
    var a = Math.sin(dLat / 2) * Math.sin(dLat / 2) +
            Math.cos(lat1 * Math.PI / 180) * Math.cos(lat2 * Math.PI / 180) *
            Math.sin(dLng / 2) * Math.sin(dLng / 2);
    var c = 2 * Math.atan2(Math.sqrt(a), Math.sqrt(1 - a));
    return R * c;
}}

// Count schools within radius for a station by detailed categories
function countSchoolsInRadius(stationId, radiusMeters) {{
    if (!stationData[stationId] || !schoolsData) {{
        return {{
            aided_primary: 0, aided_secondary: 0,
            international_primary: 0, international_secondary: 0,
            government_primary: 0, government_secondary: 0,
            esf_primary: 0, esf_secondary: 0,
            dss_secondary: 0,
            private_primary: 0, private_secondary: 0,
            total_primary: 0, total_secondary: 0,
            total: 0
        }};
    }}
    
    var station = stationData[stationId];
    // Validate station has coordinates
    if (!station || typeof station.lat !== 'number' || typeof station.lng !== 'number') {{
        return {{
            aided_primary: 0, aided_secondary: 0,
            international_primary: 0, international_secondary: 0,
            government_primary: 0, government_secondary: 0,
            esf_primary: 0, esf_secondary: 0,
            dss_secondary: 0,
            private_primary: 0, private_secondary: 0,
            total_primary: 0, total_secondary: 0,
            total: 0
        }};
    }}
    var counts = {{
        aided_primary: 0, aided_secondary: 0,
        international_primary: 0, international_secondary: 0,
        government_primary: 0, government_secondary: 0,
        esf_primary: 0, esf_secondary: 0,
        dss_secondary: 0,
        private_primary: 0, private_secondary: 0,
        total_primary: 0, total_secondary: 0,
        total: 0
    }};
    
    for (var i = 0; i < schoolsData.length; i++) {{
        var school = schoolsData[i];
        
        // Validate school data
        if (!school || typeof school.lat !== 'number' || typeof school.lng !== 'number') {{
            continue;
        }}
        
        var distance = calculateDistance(
            station.lat, station.lng,
            school.lat, school.lng
        );
        
        // Validate distance
        if (isNaN(distance) || !isFinite(distance)) {{
            continue;
        }}
        
        if (distance <= radiusMeters) {{
            counts.total++;
            var category = (school.category || '').toLowerCase();
            
            // Count by primary/secondary type
            if (school.type === 'primary') {{
                counts.total_primary++;
            }} else if (school.type === 'secondary') {{
                counts.total_secondary++;
            }}
            
            // Count by specific categories
            if (category.includes('aided') && category.includes('primary')) {{
                counts.aided_primary++;
            }} else if (category.includes('aided') && category.includes('secondary')) {{
                counts.aided_secondary++;
            }} else if (category.includes('international') && category.includes('primary')) {{
                counts.international_primary++;
            }} else if (category.includes('international') && category.includes('secondary')) {{
                counts.international_secondary++;
            }} else if (category.includes('government') && category.includes('primary')) {{
                counts.government_primary++;
            }} else if (category.includes('government') && category.includes('secondary')) {{
                counts.government_secondary++;
            }} else if (category.includes('english schools foundation') && category.includes('primary')) {{
                counts.esf_primary++;
            }} else if (category.includes('english schools foundation') && category.includes('secondary')) {{
                counts.esf_secondary++;
            }} else if (category.includes('direct subsidy scheme') && category.includes('secondary')) {{
                counts.dss_secondary++;
            }}
        }}
    }}
    
    return counts;
}}

// Update school counts display
function updateSchoolCounts(stationId, radiusMeters) {{
    var counts = countSchoolsInRadius(stationId, radiusMeters);
    
    // Update all count displays
    var elements = {{
        'aided_primary': document.getElementById('count_aided_primary_' + stationId),
        'aided_secondary': document.getElementById('count_aided_secondary_' + stationId),
        'international_primary': document.getElementById('count_international_primary_' + stationId),
        'international_secondary': document.getElementById('count_international_secondary_' + stationId),
        'government_primary': document.getElementById('count_government_primary_' + stationId),
        'government_secondary': document.getElementById('count_government_secondary_' + stationId),
        'esf_primary': document.getElementById('count_esf_primary_' + stationId),
        'esf_secondary': document.getElementById('count_esf_secondary_' + stationId),
        'dss_secondary': document.getElementById('count_dss_secondary_' + stationId),
        'private_primary': document.getElementById('count_private_primary_' + stationId),
        'private_secondary': document.getElementById('count_private_secondary_' + stationId),
        'total_primary': document.getElementById('count_total_primary_' + stationId),
        'total_secondary': document.getElementById('count_total_secondary_' + stationId),
        'total': document.getElementById('count_total_' + stationId)
    }};
    
    for (var key in elements) {{
        if (elements[key]) {{
            elements[key].textContent = counts[key] || 0;
        }}
    }}
    
    // Update combined counts if this station is selected
    if (selectedStations.has(stationId)) {{
        updateCombinedCounts();
    }}
}}

// Toggle station selection for combined counting
function toggleStationSelection(stationId, isSelected) {{
    if (isSelected) {{
        // Verify station exists before adding
        if (stationData[stationId]) {{
            selectedStations.add(stationId);
        }} else {{
            console.warn('Station ' + stationId + ' not found in stationData');
            // Uncheck the checkbox if station doesn't exist
            var checkbox = document.getElementById('select_' + stationId);
            if (checkbox) checkbox.checked = false;
            return;
        }}
    }} else {{
        selectedStations.delete(stationId);
    }}
    // Small delay to ensure DOM is updated
    setTimeout(function() {{
        updateCombinedCounts();
    }}, 50);
}}

// Count overlapping schools (double-counted) between pairs of stations
// Returns an array of overlap objects showing which station pairs overlap and by how much
function countOverlappingSchools() {{
    if (selectedStations.size < 2) {{
        return null; // Need at least 2 stations to find overlaps
    }}
    
    // Build array of station-radius pairs
    var stationPairs = [];
    var stationArray = Array.from(selectedStations);
    
    for (var i = 0; i < stationArray.length; i++) {{
        var stationId = stationArray[i];
        if (!stationData[stationId]) continue;
        
        // Get radius value - prefer stored value, then try input field, then default
        var radiusMeters = 83; // Default 1 minute
        
        // Method 1: Use stored radius value (most reliable)
        if (stationRadii[stationId] && typeof stationRadii[stationId] === 'number') {{
            radiusMeters = stationRadii[stationId];
        }} else {{
            // Method 2: Try to get from input field
            var radiusInput = document.getElementById('radius_' + stationId);
            if (radiusInput && radiusInput.value) {{
                var inputValue = radiusInput.value.trim();
                if (inputValue !== '') {{
                    var parsed = parseFloat(inputValue);
                    if (!isNaN(parsed) && parsed > 0 && isFinite(parsed)) {{
                        radiusMeters = parsed * 83;
                        // Store it for future use
                        stationRadii[stationId] = radiusMeters;
                    }}
                }}
            }} else {{
                // Method 3: Try to get from display element
                var radiusDisplay = document.getElementById('radius_display_' + stationId);
                if (radiusDisplay && radiusDisplay.textContent) {{
                    var radiusText = radiusDisplay.textContent.trim();
                    var radiusValue = parseFloat(radiusText);
                    if (!isNaN(radiusValue) && radiusValue > 0) {{
                        radiusMeters = radiusValue;
                        stationRadii[stationId] = radiusMeters;
                    }}
                }}
            }}
        }}
        
        // Get station name for display
        var stationName = stationId;
        // Try to get name from stationData first (MTR stations)
        if (stationData[stationId] && stationData[stationId].name) {{
            stationName = stationData[stationId].name;
        }} else if (customPins[stationId] && customPins[stationId].name) {{
            // Try custom pins
            stationName = customPins[stationId].name;
        }} else {{
            // Fallback: try to find name from popup
            var checkbox = document.getElementById('select_' + stationId);
            if (checkbox) {{
                var popupContent = checkbox.closest('.leaflet-popup-content');
                if (popupContent) {{
                    var nameEl = popupContent.querySelector('b');
                    if (nameEl) {{
                        stationName = nameEl.textContent.trim();
                    }}
                }}
            }}
            // Final fallback
            if (stationName === stationId) {{
                stationName = 'Station ' + stationId;
            }}
        }}
        
        // Store station data directly (not nested)
        var stationInfo = stationData[stationId];
        if (stationInfo && typeof stationInfo.lat === 'number' && typeof stationInfo.lng === 'number') {{
            stationPairs.push({{
                stationId: stationId,
                stationName: stationName,
                lat: stationInfo.lat,
                lng: stationInfo.lng,
                radius: radiusMeters
            }});
        }}
    }}
    
    if (stationPairs.length < 2) {{
        return null;
    }}
    
    // Find overlaps between all pairs of stations
    var overlaps = [];
    
    for (var i = 0; i < stationPairs.length; i++) {{
        for (var j = i + 1; j < stationPairs.length; j++) {{
            var pair1 = stationPairs[i];
            var pair2 = stationPairs[j];
            
            // Count schools that are within BOTH circles (intersection)
            var overlapCounts = {{
                aided_primary: 0, aided_secondary: 0,
                international_primary: 0, international_secondary: 0,
                government_primary: 0, government_secondary: 0,
                esf_primary: 0, esf_secondary: 0,
                dss_secondary: 0,
                private_primary: 0, private_secondary: 0,
                total_primary: 0, total_secondary: 0,
                total: 0
            }};
            
            for (var schoolIndex = 0; schoolIndex < schoolsData.length; schoolIndex++) {{
                var school = schoolsData[schoolIndex];
                
                // Validate school data
                if (!school || typeof school.lat !== 'number' || typeof school.lng !== 'number') {{
                    continue;
                }}
                
                // Validate station data
                if (typeof pair1.lat !== 'number' || typeof pair1.lng !== 'number' ||
                    typeof pair2.lat !== 'number' || typeof pair2.lng !== 'number') {{
                    continue;
                }}
                
                // Check if school is within BOTH circles
                var distance1 = calculateDistance(
                    pair1.lat, pair1.lng,
                    school.lat, school.lng
                );
                var distance2 = calculateDistance(
                    pair2.lat, pair2.lng,
                    school.lat, school.lng
                );
                
                // Validate distances are valid numbers
                if (isNaN(distance1) || isNaN(distance2) || !isFinite(distance1) || !isFinite(distance2)) {{
                    continue;
                }}
                
                // Check if school is within BOTH circles (intersection)
                // School must be within radius1 AND within radius2
                var withinPair1 = distance1 <= pair1.radius;
                var withinPair2 = distance2 <= pair2.radius;
                
                if (withinPair1 && withinPair2) {{
                    // School is in overlap area (within both circles)
                    overlapCounts.total++;
                    
                    var category = (school.category || '').toLowerCase();
                    
                    // Count by primary/secondary type
                    if (school.type === 'primary') {{
                        overlapCounts.total_primary++;
                    }} else if (school.type === 'secondary') {{
                        overlapCounts.total_secondary++;
                    }}
                    
                    // Count by specific categories
                    if (category.includes('aided') && category.includes('primary')) {{
                        overlapCounts.aided_primary++;
                    }} else if (category.includes('aided') && category.includes('secondary')) {{
                        overlapCounts.aided_secondary++;
                    }} else if (category.includes('international') && category.includes('primary')) {{
                        overlapCounts.international_primary++;
                    }} else if (category.includes('international') && category.includes('secondary')) {{
                        overlapCounts.international_secondary++;
                    }} else if (category.includes('government') && category.includes('primary')) {{
                        overlapCounts.government_primary++;
                    }} else if (category.includes('government') && category.includes('secondary')) {{
                        overlapCounts.government_secondary++;
                    }} else if (category.includes('english schools foundation') && category.includes('primary')) {{
                        overlapCounts.esf_primary++;
                    }} else if (category.includes('english schools foundation') && category.includes('secondary')) {{
                        overlapCounts.esf_secondary++;
                    }} else if (category.includes('direct subsidy scheme') && category.includes('secondary')) {{
                        overlapCounts.dss_secondary++;
                    }} else if (category.includes('private') && category.includes('primary')) {{
                        overlapCounts.private_primary++;
                    }} else if (category.includes('private') && category.includes('secondary')) {{
                        overlapCounts.private_secondary++;
                    }}
                }}
            }}
            
            // Debug: log overlap results
            console.log('Checking overlap: ' + pair1.stationName + ' (' + pair1.radius + 'm) ↔ ' + pair2.stationName + ' (' + pair2.radius + 'm)');
            console.log('  Found ' + overlapCounts.total + ' overlapping schools');
            
            // Only add overlap if there are overlapping schools
            if (overlapCounts.total > 0) {{
                overlaps.push({{
                    station1Id: pair1.stationId,
                    station1Name: pair1.stationName,
                    station2Id: pair2.stationId,
                    station2Name: pair2.stationName,
                    counts: overlapCounts
                }});
            }}
        }}
    }}
    
    console.log('Total overlaps found: ' + overlaps.length);
    return overlaps;
}}

// Update overlap counts display
function updateCombinedCounts() {{
    // Ensure we have valid selected stations
    if (selectedStations.size === 0) {{
        var summaryPanel = document.getElementById('combinedCountSummary');
        if (summaryPanel) {{
            summaryPanel.style.display = 'none';
        }}
        return;
    }}
    
    var overlaps = countOverlappingSchools();
    
    var summaryPanel = document.getElementById('combinedCountSummary');
    
    if (!summaryPanel) {{
        // Create summary panel if it doesn't exist
        var map = getMap();
        if (map) {{
            var controlDiv = document.createElement('div');
            controlDiv.id = 'combinedCountSummary';
            controlDiv.style.cssText = 'position: fixed; top: 10px; right: 10px; background: white; padding: 15px; border: 2px solid #ff6600; border-radius: 5px; box-shadow: 0 2px 10px rgba(0,0,0,0.3); z-index: 2000; max-width: 350px; max-height: 600px; overflow-y: auto; font-size: 0.9em;';
            controlDiv.innerHTML = '<div style="font-weight: bold; margin-bottom: 10px; color: #ff6600;">Overlapping Schools (Double-Counted)</div><div id="combinedCountContent">Select at least 2 stations to see overlaps</div>';
            document.body.appendChild(controlDiv);
            summaryPanel = document.getElementById('combinedCountSummary');
        }} else {{
            return;
        }}
    }}
    
    var contentDiv = document.getElementById('combinedCountContent');
    if (!contentDiv) return;
    
    if (selectedStations.size < 2) {{
        contentDiv.innerHTML = '<div style="color: #666;">Select at least 2 stations using checkboxes to see overlapping schools</div>';
        summaryPanel.style.display = 'block';
        return;
    }}
    
    if (!overlaps || overlaps.length === 0) {{
        contentDiv.innerHTML = '<div style="color: #666;">No overlapping schools found between selected stations</div>';
        summaryPanel.style.display = 'block';
        return;
    }}
    
    summaryPanel.style.display = 'block';
    var html = '<div style="margin-bottom: 10px;"><strong>Selected: ' + selectedStations.size + ' station(s)</strong></div>';
    
    // Display overlaps for each pair
    for (var i = 0; i < overlaps.length; i++) {{
        var overlap = overlaps[i];
        var c = overlap.counts;
        
        html += '<div style="border: 1px solid #ddd; padding: 10px; margin-bottom: 10px; border-radius: 4px; background: #f9f9f9;">';
        html += '<div style="font-weight: bold; color: #ff6600; margin-bottom: 8px;">';
        html += '🔗 ' + overlap.station1Name + ' ↔ ' + overlap.station2Name;
        html += '</div>';
        html += '<div style="font-size: 0.85em; margin-top: 5px;">';
        html += '<div>' + c.aided_primary + ' Aided Primary</div>';
        html += '<div>' + c.aided_secondary + ' Aided Secondary</div>';
        html += '<div>' + c.international_primary + ' International (Primary)</div>';
        html += '<div>' + c.international_secondary + ' International (Secondary)</div>';
        html += '<div>' + c.government_primary + ' Government Primary</div>';
        html += '<div>' + c.government_secondary + ' Government Secondary</div>';
        html += '<div>' + c.esf_primary + ' ESF (Primary)</div>';
        html += '<div>' + c.esf_secondary + ' ESF (Secondary)</div>';
        html += '<div>' + c.dss_secondary + ' DSS Secondary</div>';
        html += '<div>' + c.private_primary + ' Private Primary</div>';
        html += '<div>' + c.private_secondary + ' Private Secondary</div>';
        html += '</div>';
        html += '<hr style="margin: 5px 0;">';
        html += '<div style="font-weight: bold;">';
        html += '<div>' + c.total_primary + ' Total Primary</div>';
        html += '<div>' + c.total_secondary + ' Total Secondary</div>';
        html += '<div style="font-size: 1.1em; color: #ff6600;">' + c.total + ' Total Overlapping Schools</div>';
        html += '</div>';
        html += '</div>';
    }}
    
    html += '<button onclick="clearSelection()" style="margin-top: 10px; padding: 5px 10px; background: #ff3333; color: white; border: none; border-radius: 3px; cursor: pointer; width: 100%;">Clear Selection</button>';
    
    contentDiv.innerHTML = html;
}}

// Clear all selections
function clearSelection() {{
    selectedStations.clear();
    // Uncheck all checkboxes
    var checkboxes = document.querySelectorAll('input[type="checkbox"][id^="select_"]');
    checkboxes.forEach(function(cb) {{
        cb.checked = false;
    }});
    updateCombinedCounts();
}}

// Function to find and store circles
function initializeCircles() {{
    // Find the Leaflet map object
    var map = null;
    
    // Method 1: Check common folium map variable names
    if (typeof window.map !== 'undefined' && window.map.eachLayer) {{
        map = window.map;
    }}
    
    // Method 2: Find map by checking all div elements with folium-map class
    if (!map) {{
        var mapDivs = document.querySelectorAll('.folium-map');
        for (var i = 0; i < mapDivs.length; i++) {{
            var divId = mapDivs[i].id;
            if (divId && window[divId] && window[divId].eachLayer) {{
                map = window[divId];
                break;
            }}
        }}
    }}
    
    // Method 3: Search through window for Leaflet map objects
    if (!map) {{
        for (var key in window) {{
            try {{
                var obj = window[key];
                if (obj && typeof obj.eachLayer === 'function' && 
                    typeof obj.getZoom === 'function' && 
                    typeof obj.setView === 'function') {{
                    map = obj;
                    break;
                }}
            }} catch(e) {{
                continue;
            }}
        }}
    }}
    
    // Find and store circles
    if (map && map.eachLayer) {{
        map.eachLayer(function(layer) {{
            if (layer instanceof L.Circle) {{
                var lat = layer.getLatLng().lat;
                var lng = layer.getLatLng().lng;
                
                // Match circles to stations by location
                for (var id in stationData) {{
                    var s = stationData[id];
                    if (Math.abs(lat - s.lat) < 0.0001 && Math.abs(lng - s.lng) < 0.0001) {{
                        mtrCircles[id] = layer;
                        console.log('Found circle for station: ' + id);
                        break;
                    }}
                }}
            }}
        }});
    }}
}}

// Function to update circle radius (works for both stations and custom pins)
function updateCircleRadius(pinId, minutes) {{
    var meters = parseFloat(minutes) * 83; // Convert minutes to meters
    
    // Store radius value for this station
    stationRadii[pinId] = meters;
    
    // Update display
    var display = document.getElementById('radius_display_' + pinId);
    if (display) {{
        display.textContent = Math.round(meters);
    }}
    
    // Initialize circles if not done yet
    if (Object.keys(mtrCircles).length === 0) {{
        initializeCircles();
    }}
    
    // Update circle radius (check both mtrCircles and customPins)
    var circle = mtrCircles[pinId] || (customPins[pinId] && customPins[pinId].circle);
    if (circle) {{
        circle.setRadius(meters);
    }} else {{
        // Try to find the circle
        initializeCircles();
        circle = mtrCircles[pinId] || (customPins[pinId] && customPins[pinId].circle);
        if (circle) {{
            circle.setRadius(meters);
        }}
    }}
    
    // Update school counts
    updateSchoolCounts(pinId, meters);
    
    // Update combined counts if this station is selected
    if (selectedStations.has(pinId)) {{
        updateCombinedCounts();
    }}
}}

// Function to create a custom pin at a location
function createCustomPin(lat, lng, name) {{
    var map = getMap();
    if (!map) return;
    
    customPinCounter++;
    var pinId = 'custom_' + customPinCounter;
    var pinName = name || 'Custom Pin ' + customPinCounter;
    
    // Add to stationData for counting
    stationData[pinId] = {{lat: lat, lng: lng}};
    
    // Create marker icon (blue pin)
    var pinIcon = L.divIcon({{
        html: '<div style="font-size: 24px; color: blue;">📍</div>',
        iconSize: [24, 24],
        iconAnchor: [12, 12]
    }});
    
    // Create popup HTML (same as stations)
    var popupHtml = `
        <div style="min-width: 280px; max-height: 500px; overflow-y: auto;">
            <b>` + pinName + `</b><br>
            <button onclick="deleteCustomPin('` + pinId + `')" style="float: right; background: red; color: white; border: none; padding: 2px 8px; cursor: pointer; font-size: 0.8em;">Delete</button>
            <label style="font-size: 0.9em;">
                <input type="checkbox" id="select_` + pinId + `" 
                       onchange="toggleStationSelection('` + pinId + `', this.checked)"
                       style="margin-right: 5px;">
                Include in combined count
            </label>
            <hr style="margin: 5px 0;">
            <label for="radius_` + pinId + `">Walking Time (minutes):</label><br>
            <input type="number" id="radius_` + pinId + `" 
                   value="1" min="1" max="30" step="0.5" 
                   style="width: 80px; padding: 5px; margin: 5px 0;"
                   onchange="updateCircleRadius('` + pinId + `', this.value)">
            <br>
            <small>Current radius: <span id="radius_display_` + pinId + `">83</span> meters</small>
            <hr style="margin: 8px 0;">
            <div style="margin-top: 8px;">
                <b>Schools within radius:</b><br>
                <div style="font-size: 0.9em; margin-top: 5px;">
                    <span id="count_aided_primary_` + pinId + `">-</span> Aided Primary Schools<br>
                    <span id="count_aided_secondary_` + pinId + `">-</span> Aided Secondary Schools<br>
                    <span id="count_international_primary_` + pinId + `">-</span> International Schools (Primary)<br>
                    <span id="count_international_secondary_` + pinId + `">-</span> International Schools (Secondary)<br>
                    <span id="count_government_primary_` + pinId + `">-</span> Government Primary Schools<br>
                    <span id="count_government_secondary_` + pinId + `">-</span> Government Secondary Schools<br>
                    <span id="count_esf_primary_` + pinId + `">-</span> English Schools Foundation (Primary)<br>
                    <span id="count_esf_secondary_` + pinId + `">-</span> English Schools Foundation (Secondary)<br>
                    <span id="count_dss_secondary_` + pinId + `">-</span> Direct Subsidy Scheme Secondary Schools<br>
                    <span id="count_private_primary_` + pinId + `">-</span> Private Primary Schools<br>
                    <span id="count_private_secondary_` + pinId + `">-</span> Private Secondary Schools (Day/Evening)<br>
                </div>
                <hr style="margin: 8px 0;">
                <div style="font-weight: bold;">
                    <span id="count_total_primary_` + pinId + `">-</span> Total Primary Schools<br>
                    <span id="count_total_secondary_` + pinId + `">-</span> Total Secondary Schools<br>
                    <span id="count_total_` + pinId + `">-</span> Total Schools
                </div>
            </div>
        </div>
    `;
    
    // Create marker
    var marker = L.marker([lat, lng], {{icon: pinIcon}})
        .bindPopup(popupHtml, {{maxWidth: 300}})
        .addTo(map);
    
    // Create circle
    var circle = L.circle([lat, lng], {{
        radius: 83,
        color: 'blue',
        fill: true,
        fillColor: 'blue',
        fillOpacity: 0.2,
        weight: 2
    }}).addTo(map);
    
    // Store pin data
    customPins[pinId] = {{
        marker: marker,
        circle: circle,
        lat: lat,
        lng: lng,
        name: pinName
    }};
    
    // Store circle reference
    mtrCircles[pinId] = circle;
    
    // Store initial radius
    stationRadii[pinId] = 83;
    
    // Initialize counts
    updateSchoolCounts(pinId, 83);
    
    return pinId;
}}

// Function to delete a custom pin
function deleteCustomPin(pinId) {{
    if (customPins[pinId]) {{
        var map = getMap();
        if (map) {{
            map.removeLayer(customPins[pinId].marker);
            map.removeLayer(customPins[pinId].circle);
        }}
        delete customPins[pinId];
        delete mtrCircles[pinId];
        delete stationData[pinId];
        // Remove from selection if selected
        selectedStations.delete(pinId);
        updateCombinedCounts();
    }}
}}

// Helper function to get map object
function getMap() {{
    var map = null;
    if (typeof window.map !== 'undefined' && window.map.eachLayer) {{
        map = window.map;
    }}
    if (!map) {{
        var mapDivs = document.querySelectorAll('.folium-map');
        for (var i = 0; i < mapDivs.length; i++) {{
            var divId = mapDivs[i].id;
            if (divId && window[divId] && window[divId].eachLayer) {{
                map = window[divId];
                break;
            }}
        }}
    }}
    if (!map) {{
        for (var key in window) {{
            try {{
                var obj = window[key];
                if (obj && typeof obj.eachLayer === 'function' && 
                    typeof obj.getZoom === 'function' && 
                    typeof obj.setView === 'function') {{
                    map = obj;
                    break;
                }}
            }} catch(e) {{
                continue;
            }}
        }}
    }}
    return map;
}}

// Function to enable add pin mode
var addPinMode = false;
var addPinButtonAdded = false;

function toggleAddPinMode() {{
    addPinMode = !addPinMode;
    var map = getMap();
    if (!map) return;
    
    if (addPinMode) {{
        map.dragging.disable();
        map.doubleClickZoom.disable();
        map.getContainer().style.cursor = 'crosshair';
        alert('Click anywhere on the map to add a pin. Click the "Add Pin" button again to cancel.');
    }} else {{
        map.dragging.enable();
        map.doubleClickZoom.enable();
        map.getContainer().style.cursor = '';
    }}
}}

// Function to add the Add Pin button (only once)
function addPinButton() {{
    // Check if button already exists in DOM
    if (document.getElementById('addPinBtn')) {{
        addPinButtonAdded = true;
        return;
    }}
    
    if (addPinButtonAdded) return;
    
    var map = getMap();
    if (!map) {{
        setTimeout(addPinButton, 200);
        return;
    }}
    
    try {{
        var addPinControl = L.control({{position: 'topleft'}});
        addPinControl.onAdd = function(map) {{
            // Double-check button doesn't exist
            if (document.getElementById('addPinBtn')) {{
                addPinButtonAdded = true;
                return null;
            }}
            
            var div = L.DomUtil.create('div', 'leaflet-control-custom');
            div.style.cssText = 'margin: 10px; z-index: 1000;';
            div.innerHTML = '<button id="addPinBtn" style="background: #3388ff; color: white; border: none; padding: 8px 15px; cursor: pointer; font-size: 14px; border-radius: 4px; box-shadow: 0 1px 5px rgba(0,0,0,0.4); font-weight: bold;">📍 Add Pin</button>';
            L.DomEvent.disableClickPropagation(div);
            var btn = div.querySelector('#addPinBtn');
            if (btn) {{
                L.DomEvent.on(btn, 'click', function(e) {{
                    L.DomEvent.stopPropagation(e);
                    toggleAddPinMode();
                    var button = document.getElementById('addPinBtn');
                    if (button) {{
                        if (addPinMode) {{
                            button.style.background = '#ff3333';
                            button.textContent = '❌ Cancel';
                        }} else {{
                            button.style.background = '#3388ff';
                            button.textContent = '📍 Add Pin';
                        }}
                    }}
                }});
            }}
            return div;
        }};
        addPinControl.addTo(map);
        addPinButtonAdded = true;
        console.log('Add Pin button added successfully');
    }} catch(e) {{
        console.error('Error adding Add Pin button:', e);
        // Don't retry if we've already tried, to avoid duplicates
        if (!addPinButtonAdded) {{
            setTimeout(addPinButton, 500);
        }}
    }}
}}

// Initialize when page loads
window.addEventListener('load', function() {{
    setTimeout(function() {{
        initializeCircles();
        // Initialize school counts for all stations and store initial radii
        for (var stationId in stationData) {{
            stationRadii[stationId] = 83; // Initial 1 minute = 83 meters
            updateSchoolCounts(stationId, 83);
        }}
        
        var map = getMap();
        if (map) {{
            // Add right-click handler for custom pins
            map.on('contextmenu', function(e) {{
                var name = prompt('Enter a name for this pin:', 'Custom Pin');
                if (name) {{
                    createCustomPin(e.latlng.lat, e.latlng.lng, name);
                }}
            }});
            
            // Add click handler for add pin mode
            map.on('click', function(e) {{
                if (addPinMode) {{
                    var name = prompt('Enter a name for this pin:', 'Custom Pin');
                    if (name) {{
                        createCustomPin(e.latlng.lat, e.latlng.lng, name);
                        toggleAddPinMode(); // Exit add pin mode after adding
                        var btn = document.getElementById('addPinBtn');
                        if (btn) {{
                            btn.style.background = '#3388ff';
                            btn.textContent = '📍 Add Pin';
                        }}
                    }}
                }}
            }});
            
            // Add "Add Pin" button to map
            addPinButton();
            
            // Initialize combined counts summary panel
            updateCombinedCounts();
        }}
    }}, 500);
}});

// Also try when map is ready (but don't duplicate event handlers)
if (document.readyState === 'loading') {{
    document.addEventListener('DOMContentLoaded', function() {{
        setTimeout(function() {{
            if (!addPinButtonAdded) {{
                initializeCircles();
                // Initialize school counts for all stations
                for (var stationId in stationData) {{
                    updateSchoolCounts(stationId, 83);
                }}
                
                var map = getMap();
                if (map) {{
                    // Add "Add Pin" button to map (only if not already added)
                    addPinButton();
                }}
            }}
        }}, 1000);
    }});
}} else {{
    setTimeout(function() {{
        if (!addPinButtonAdded) {{
            initializeCircles();
            // Initialize school counts for all stations
            for (var stationId in stationData) {{
                updateSchoolCounts(stationId, 83);
            }}
            
            var map = getMap();
            if (map) {{
                // Add "Add Pin" button to map (only if not already added)
                addPinButton();
            }}
        }}
    }}, 1000);
}}
</script>
"""

# Inject JavaScript into the map
m.get_root().html.add_child(folium.Element(station_data_js))

# Save the map
output_file = "hk_schools_map.html"
m.save(output_file)
print(f"\n{'='*60}")
print(f"Map saved to {output_file}")
print(f"{'='*60}")
print(f"Primary schools: {primary_count}")
print(f"Secondary schools: {secondary_count}")
print(f"Skipped: {skipped_count}")
print(f"\nTotal markers on map: {primary_count + secondary_count}")
print(f"\nHOW TO VIEW MARKERS:")
print(f"1. Open {output_file} in your web browser")
print(f"2. You'll see cluster icons (circles with numbers) when zoomed out")
print(f"3. ZOOM IN to see individual markers, or click cluster icons to expand")
print(f"4. Use the layer control (top-right) to switch to 'Primary (Individual)'")
print(f"   or 'Secondary (Individual)' for unclustered view")
print(f"{'='*60}")