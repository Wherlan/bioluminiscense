from flask import Flask, jsonify, request
import numpy as np
import uuid
from datetime import datetime
import math

app = Flask(__name__)

# Storage for organisms
organisms = {}

# Species characteristics
SPECIES_TRAITS = {
    "firefly": {
        "base_frequency": 0.5,
        "intensity_range": (0.7, 1.0),
        "color_wavelength": 560,
        "pattern": "rhythmic"
    },
    "jellyfish": {
        "base_frequency": 0.2,
        "intensity_range": (0.3, 0.8),
        "color_wavelength": 480,
        "pattern": "pulsing"
    },
    "dinoflagellate": {
        "base_frequency": 2.0,
        "intensity_range": (0.5, 1.0),
        "color_wavelength": 475,
        "pattern": "responsive"
    },
    "anglerfish": {
        "base_frequency": 0.1,
        "intensity_range": (0.8, 1.0),
        "color_wavelength": 490,
        "pattern": "constant"
    }
}

@app.route('/')
def home():
    return jsonify({
        "message": "Bio-Light API - Flash Patterns Active!",
        "version": "2.1",
        "available_species": list(SPECIES_TRAITS.keys()),
        "endpoints": [
            "POST /organism/create",
            "GET /organisms/list",
            "GET /organism/<id>",
            "GET /organism/<id>/flash-pattern",
            "DELETE /organism/<id>"
        ]
    })

@app.route('/health')
def health():
    return jsonify({
        "status": "healthy",
        "organisms_count": len(organisms)
    })

@app.route('/organism/create', methods=['POST'])
def create_organism():
    data = request.get_json()
    
    if not data:
        return jsonify({"error": "No data provided"}), 400
    
    species = data.get('species', '').lower()
    if species not in SPECIES_TRAITS:
        return jsonify({
            "error": f"Invalid species. Choose from: {list(SPECIES_TRAITS.keys())}"
        }), 400
    
    organism_id = str(uuid.uuid4())[:8]
    traits = SPECIES_TRAITS[species]
    
    organism = {
        "id": organism_id,
        "species": species,
        "name": data.get('name', f"{species.capitalize()}-{organism_id}"),
        "created_at": datetime.now().isoformat(),
        "traits": {
            "frequency": traits["base_frequency"] * np.random.uniform(0.8, 1.2),
            "intensity_base": np.random.uniform(*traits["intensity_range"]),
            "color_wavelength": traits["color_wavelength"],
            "pattern": traits["pattern"]
        }
    }
    
    organisms[organism_id] = organism
    
    return jsonify({
        "message": "Organism created!",
        "organism": organism
    }), 201

@app.route('/organisms/list')
def list_organisms():
    return jsonify({
        "count": len(organisms),
        "organisms": list(organisms.values())
    })

@app.route('/organism/<organism_id>')
def get_organism(organism_id):
    organism = organisms.get(organism_id)
    
    if not organism:
        return jsonify({"error": "Organism not found"}), 404
    
    return jsonify(organism)

@app.route('/organism/<organism_id>/flash-pattern')
def get_flash_pattern(organism_id):
    organism = organisms.get(organism_id)
    
    if not organism:
        return jsonify({"error": "Organism not found"}), 404
    
    # Get duration from query parameter (default 5 seconds)
    duration = float(request.args.get('duration', 5))
    samples = int(request.args.get('samples', 100))
    
    # Generate time points
    time_points = np.linspace(0, duration, samples)
    
    traits = organism['traits']
    pattern_type = traits['pattern']
    frequency = traits['frequency']
    base_intensity = traits['intensity_base']
    
    # Generate pattern based on organism type
    if pattern_type == 'rhythmic':
        # Firefly: Regular pulses with brief flashes
        intensities = base_intensity * np.exp(-((time_points * frequency) % 1 - 0.5)**2 / 0.01)
    
    elif pattern_type == 'pulsing':
        # Jellyfish: Smooth sine wave pulsing
        intensities = base_intensity * (0.5 + 0.5 * np.sin(2 * np.pi * frequency * time_points))
    
    elif pattern_type == 'responsive':
        # Dinoflagellate: Random bursts (like when disturbed)
        np.random.seed(hash(organism_id) % 2**32)  # Consistent randomness per organism
        bursts = np.random.random(samples) > 0.9
        intensities = base_intensity * bursts * np.random.uniform(0.7, 1.0, samples)
    
    elif pattern_type == 'constant':
        # Anglerfish: Steady glow with slight variation
        noise = np.random.normal(0, 0.05, samples)
        intensities = np.clip(base_intensity + noise, 0, 1)
    
    else:
        intensities = np.zeros(samples)
    
    # Create response data
    pattern_data = [
        {
            "time": float(t),
            "intensity": float(i),
            "wavelength": traits['color_wavelength']
        }
        for t, i in zip(time_points, intensities)
    ]
    
    return jsonify({
        "organism_id": organism_id,
        "organism_name": organism['name'],
        "species": organism['species'],
        "duration": duration,
        "pattern": pattern_data,
        "stats": {
            "max_intensity": float(np.max(intensities)),
            "avg_intensity": float(np.mean(intensities)),
            "flash_count": int(np.sum(np.diff(intensities > 0.5) > 0))
        }
    })

@app.route('/organism/<organism_id>/stimulate', methods=['PUT'])
def stimulate_organism(organism_id):
    organism = organisms.get(organism_id)
    
    if not organism:
        return jsonify({"error": "Organism not found"}), 404
    
    data = request.get_json() or {}
    stimulus_type = data.get('stimulus_type', 'touch')
    stimulus_intensity = float(data.get('intensity', 0.5))
    
    # Increase the organism's intensity temporarily
    old_intensity = organism['traits']['intensity_base']
    boost = stimulus_intensity * 0.3  # 30% max boost
    organism['traits']['intensity_base'] = min(1.0, old_intensity + boost)
    
    # Increase frequency for responsive organisms
    if organism['traits']['pattern'] == 'responsive':
        organism['traits']['frequency'] *= 1.5
    
    organism['state'] = {
        "stimulated": True,
        "stimulus_type": stimulus_type,
        "boosted_from": old_intensity,
        "stimulated_at": datetime.now().isoformat()
    }
    
    return jsonify({
        "message": f"Organism stimulated with {stimulus_type}!",
        "organism": organism,
        "effect": {
            "intensity_boost": boost,
            "new_intensity": organism['traits']['intensity_base'],
            "duration": "temporary (lasts until reset)"
        }
    })

@app.route('/organism/<organism_id>/reset', methods=['PUT'])
def reset_organism(organism_id):
    organism = organisms.get(organism_id)
    
    if not organism:
        return jsonify({"error": "Organism not found"}), 404
    
    # Reset to original traits
    species = organism['species']
    traits = SPECIES_TRAITS[species]
    
    organism['traits']['intensity_base'] = np.random.uniform(*traits['intensity_range'])
    organism['traits']['frequency'] = traits["base_frequency"] * np.random.uniform(0.8, 1.2)
    organism['state'] = {"stimulated": False}
    
    return jsonify({
        "message": "Organism reset to natural state",
        "organism": organism
    })

@app.route('/organism/<organism_id>', methods=['DELETE'])
def delete_organism(organism_id):
    if organism_id not in organisms:
        return jsonify({"error": "Organism not found"}), 404
    
    deleted = organisms.pop(organism_id)
    return jsonify({
        "message": "Organism removed",
        "organism": deleted
    })

if __name__ == '__main__':
    app.run(debug=True, host='0.0.0.0', port=5000)