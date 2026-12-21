// frontend/src/components/maps/TravelMap.tsx

import { MapContainer, TileLayer, Marker, Popup } from "react-leaflet";
import L from "leaflet";
import "leaflet/dist/leaflet.css";

export interface MapPlace {
  name: string;
  latitude: number;
  longitude: number;
  description?: string;
}

const markerIcon = new L.Icon({
  iconUrl: "https://cdnjs.cloudflare.com/ajax/libs/leaflet/1.9.4/images/marker-icon.png",
  iconRetinaUrl: "https://cdnjs.cloudflare.com/ajax/libs/leaflet/1.9.4/images/marker-icon-2x.png",
  shadowUrl: "https://cdnjs.cloudflare.com/ajax/libs/leaflet/1.9.4/images/marker-shadow.png",
  iconSize: [25, 41],
  iconAnchor: [12, 41],
  popupAnchor: [1, -34],
});

interface TravelMapProps {
  places?: MapPlace[];
  className?: string;
}

export default function TravelMap({
  places = [],
  className = "",
}: TravelMapProps) {
  return (
    <div className={`map-frame ${className}`}>
      <MapContainer
        center={[7.8731, 80.7718]}
        zoom={7}
        scrollWheelZoom
        className="travel-map"
      >
        <TileLayer
          attribution='&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a> contributors'
          url="https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png"
        />
        {places.map((place, index) => (
          <Marker
            key={`${place.name}-${index}`}
            position={[place.latitude, place.longitude]}
            icon={markerIcon}
          >
            <Popup>
              <strong>{place.name}</strong>
              {place.description && <p>{place.description}</p>}
            </Popup>
          </Marker>
        ))}
      </MapContainer>
    </div>
  );
}