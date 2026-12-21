import { useEffect } from "react";
import {
  MapContainer,
  TileLayer,
  Marker,
  Popup,
  useMap,
} from "react-leaflet";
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

interface MapViewportProps {
  places: MapPlace[];
}

function MapViewport({ places }: MapViewportProps) {
  const map = useMap();

  useEffect(() => {
    if (places.length === 0) {
      map.setView([7.8731, 80.7718], 7);
      return;
    }

    const validPlaces = places.filter(
      (place) =>
        Number.isFinite(place.latitude) &&
        Number.isFinite(place.longitude) &&
        Math.abs(place.latitude) <= 90 &&
        Math.abs(place.longitude) <= 180,
    );

    if (validPlaces.length === 0) {
      map.setView([7.8731, 80.7718], 7);
      return;
    }

    if (validPlaces.length === 1) {
      const place = validPlaces[0];

      map.flyTo(
        [place.latitude, place.longitude],
        15,
        { duration: 1 },
      );

      return;
    }

    const bounds = L.latLngBounds(
      validPlaces.map((place) => [
        place.latitude,
        place.longitude,
      ] as L.LatLngTuple),
    );

    map.flyToBounds(bounds, {
      padding: [55, 55],
      maxZoom: 15,
      duration: 1,
    });
  }, [map, places]);

  return null;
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
        minZoom={6}
        maxZoom={18}
        zoomSnap={0.5}
        scrollWheelZoom
        className="travel-map"
      >
        <TileLayer
          attribution='&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a> contributors'
          url="https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png"
        />

        <MapViewport places={places} />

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